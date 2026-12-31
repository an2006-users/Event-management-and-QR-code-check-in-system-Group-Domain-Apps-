import importlib.util
import sys
import unittest
from datetime import datetime, timezone
from email.message import Message
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
SERVER_PATH = WORKSPACE_ROOT / "web" / "eventqr-local" / "server.py"
SERVER_DATE = "Thu, 31 Dec 2026 11:09:47 GMT"


class FakeResponse:
    def __init__(self, status, headers):
        self.status = status
        self.headers = headers

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return None


class EventQRLocalServerTimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("_eventqr_local_server", SERVER_PATH)
        cls.server_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.server_module)

    def invoke_handler(self, response):
        sent = []
        handler = SimpleNamespace(
            _send_json=lambda status, payload: sent.append((status, payload))
        )
        with patch.object(self.server_module, "urlopen", return_value=response):
            self.server_module.EventQRHandler._server_time(handler)
        return sent

    def test_server_time_uses_timezone_aware_api_gateway_date(self):
        headers = Message()
        headers["Date"] = SERVER_DATE
        response = FakeResponse(status=204, headers=headers)
        expected = int(datetime(
            2026, 12, 31, 11, 9, 47, tzinfo=timezone.utc
        ).timestamp())

        sent = self.invoke_handler(response)

        self.assertEqual(sent, [(200, {"serverTime": expected})])

    def test_missing_gateway_date_fails_closed(self):
        headers = Message()
        response = FakeResponse(status=204, headers=headers)

        sent = self.invoke_handler(response)

        self.assertEqual(sent[0][0], 502)
        self.assertIn("error", sent[0][1])


if __name__ == "__main__":
    unittest.main()
