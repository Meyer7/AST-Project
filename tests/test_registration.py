import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from amf import main


class RegistrationTests(unittest.TestCase):
    payload = {"imsi": "001010000000001", "key": "test&key"}

    def setUp(self):
        self.client = TestClient(main.app)
        self.addCleanup(self.client.close)
        self.addCleanup(main.REGISTERED_UES.clear)

    @patch.object(httpx.AsyncClient, "get")
    def test_repeat_registration(self, get):
        get.return_value = httpx.Response(200)
        for _ in range(2):
            response = self.client.post("/register", json=self.payload)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"status": "registered", "imsi": self.payload["imsi"]})
        get.assert_awaited_with(f"{main.AUSF_URL}/authenticate", params=self.payload)
        self.assertEqual(main.REGISTERED_UES, {self.payload["imsi"]})

    @patch.object(httpx.AsyncClient, "get")
    def test_failed_authentication_does_not_register(self, get):
        get.side_effect = [httpx.Response(403), httpx.Response(500), httpx.ConnectError("offline")]
        for expected in (403, 502, 503):
            with self.subTest(expected=expected):
                response = self.client.post("/register", json=self.payload)
                self.assertEqual(response.status_code, expected)
                self.assertFalse(main.REGISTERED_UES)

    @patch.object(httpx.AsyncClient, "get")
    def test_missing_fields(self, get):
        for field in self.payload:
            response = self.client.post("/register", json={field: self.payload[field]})
            self.assertEqual(response.status_code, 422)
        get.assert_not_awaited()
