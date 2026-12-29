import unittest
from collections import deque
from itertools import count
from unittest.mock import patch

import httpx

from smf import main


class SessionTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.enterContext(patch.multiple(
            main, IP_POOL=deque(["10.45.0.2", "10.45.0.3"]),
            ACTIVE_SESSIONS={}, SESSION_IDS=count(1),
        ))
        self.client = await self.enterAsyncContext(httpx.AsyncClient(
            transport=httpx.ASGITransport(app=main.app), base_url="http://smf"
        ))
        self.upf = self.enterContext(patch.object(main.httpx, "AsyncClient")).return_value
        self.post = self.upf.__aenter__.return_value.post
        self.post.return_value = httpx.Response(200, request=httpx.Request("POST", "http://upf"))

    async def setup_session(self, imsi):
        return await self.client.post("/setup-pdu-session", json={"imsi": imsi})

    async def test_routes_and_pool_limit(self):
        for session_id, imsi in enumerate(["001", "002"], start=1):
            ip = f"10.45.0.{session_id + 1}"
            response = await self.setup_session(imsi)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {
                "session_id": session_id, "ue_ip": ip, "status": "active"
            })
            route = {"imsi": imsi, "ue_ip": ip}
            self.post.assert_awaited_with(f"{main.UPF_URL}/configure-routing", json=route)
            self.assertEqual(main.ACTIVE_SESSIONS[session_id], route)
        self.assertEqual((await self.setup_session("003")).status_code, 503)
        self.assertEqual(self.post.await_count, 2)

    async def test_upf_failure_releases_address(self):
        self.post.side_effect = [
            httpx.ConnectError("offline"),
            httpx.Response(500, request=httpx.Request("POST", "http://upf")),
            self.post.return_value,
        ]
        for status in (503, 502):
            self.assertEqual((await self.setup_session("001")).status_code, status)
            self.assertFalse(main.ACTIVE_SESSIONS)
            self.assertEqual(len(main.IP_POOL), 2)
        self.assertEqual((await self.setup_session("001")).json()["ue_ip"], "10.45.0.2")

    async def test_invalid_imsi(self):
        for imsi in ("", " ", None, 123):
            self.assertEqual((await self.setup_session(imsi)).status_code, 422)
        self.post.assert_not_awaited()
