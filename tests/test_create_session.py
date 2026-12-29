import unittest
from unittest.mock import patch

import httpx

from amf import main


class CreateSessionTests(unittest.IsolatedAsyncioTestCase):
    ue = {"imsi": "001010000000001"}

    async def asyncSetUp(self):
        self.enterContext(patch.object(main, "REGISTERED_UES", set()))
        self.client = await self.enterAsyncContext(httpx.AsyncClient(
            transport=httpx.ASGITransport(app=main.app), base_url="http://amf"
        ))
        smf = self.enterContext(patch.object(main.httpx, "AsyncClient"))
        self.post = smf.return_value.__aenter__.return_value.post

    async def test_unregistered_ue_cannot_reach_smf(self):
        main.REGISTERED_UES.add("another-imsi")
        response = await self.client.post("/create-session", json=self.ue)
        self.assertEqual(response.status_code, 401)
        self.post.assert_not_awaited()

    async def test_registered_ue_receives_smf_session(self):
        main.REGISTERED_UES.add(self.ue["imsi"])
        session = {"session_id": 42, "ue_ip": "10.45.0.43", "status": "active"}
        self.post.return_value = httpx.Response(200, json=session)
        response = await self.client.post("/create-session", json=self.ue)
        self.post.assert_awaited_once_with(
            f"{main.SMF_URL}/setup-pdu-session", json=self.ue
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), session)

    async def test_smf_errors(self):
        main.REGISTERED_UES.add(self.ue["imsi"])
        self.post.side_effect = [
            httpx.ConnectError("offline"),
            httpx.Response(503),
            httpx.Response(500),
            httpx.Response(200, json={"status": "active"}),
        ]
        for expected in (503, 503, 502, 502):
            with self.subTest(expected=expected):
                response = await self.client.post("/create-session", json=self.ue)
                self.assertEqual(response.status_code, expected)
