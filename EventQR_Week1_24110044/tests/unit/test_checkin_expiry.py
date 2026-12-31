import hashlib
import hmac
import importlib.util
import json
import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
CHECKIN_PATH = WORKSPACE_ROOT / "lambdas" / "checkin" / "lambda_function.py"
NOW = 1_800_000_000
HMAC_KEY = b"unit-test-key"


class FakeTable:
    def __init__(self):
        self.get_item_calls = []
        self.update_item_calls = []
        self.item = None
        self.update_error = None

    def get_item(self, **kwargs):
        self.get_item_calls.append(kwargs)
        return {"Item": self.item} if self.item else {}

    def update_item(self, **kwargs):
        self.update_item_calls.append(kwargs)
        if self.update_error is not None:
            raise self.update_error
        if "ReturnValues" in kwargs:
            return {"Attributes": {"eventId": "event-1", "fullName": "Test Person"}}
        return {}


class CheckinExpiryTests(unittest.TestCase):
    def setUp(self):
        self.blocklist_table = FakeTable()
        self.events_table = FakeTable()
        self.tickets_table = FakeTable()

        class FakeClientError(Exception):
            def __init__(self, response):
                self.response = response

        botocore_module = types.ModuleType("botocore")
        botocore_exceptions_module = types.ModuleType("botocore.exceptions")
        botocore_exceptions_module.ClientError = FakeClientError
        common_module = types.ModuleType("eventqr_common")
        common_module.blocklist_table = self.blocklist_table
        common_module.events_table = self.events_table
        common_module.tickets_table = self.tickets_table
        common_module.key_for = lambda kid: HMAC_KEY if kid == "v1" else None
        common_module.parse_body = lambda event: json.loads(event["body"])
        common_module.resp = lambda status, body, headers=None: {
            "statusCode": status,
            "headers": headers or {},
            "body": json.dumps(body),
        }
        common_module.sign = lambda payload, key: hmac.new(
            key, payload.encode("utf-8"), hashlib.sha256
        ).hexdigest()

        fake_modules = {
            "botocore": botocore_module,
            "botocore.exceptions": botocore_exceptions_module,
            "eventqr_common": common_module,
        }
        self.previous_modules = {
            name: sys.modules.get(name) for name in fake_modules
        }
        sys.modules.update(fake_modules)
        self.module_name = "_eventqr_checkin_expiry_under_test"
        spec = importlib.util.spec_from_file_location(self.module_name, CHECKIN_PATH)
        self.checkin_module = importlib.util.module_from_spec(spec)
        sys.modules[self.module_name] = self.checkin_module
        spec.loader.exec_module(self.checkin_module)
        self.client_error_type = FakeClientError

    def tearDown(self):
        sys.modules.pop(self.module_name, None)
        for name, previous_module in self.previous_modules.items():
            if previous_module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = previous_module

    def signed_qr(self, expires_at):
        payload = f"tk-expiry.event-1.{expires_at}.v1"
        signature = self.checkin_module.sign(payload, HMAC_KEY)
        return f"{payload}.{signature}"

    def checkin(self, expires_at=None, qr_payload=None):
        return self.checkin_module.lambda_handler(
            {
                "body": json.dumps({
                    "qrPayload": qr_payload if qr_payload is not None else self.signed_qr(expires_at),
                })
            },
            None,
        )

    def test_invalid_qr_returns_401_without_database_access(self):
        response = self.checkin(qr_payload="not-a-valid-qr")

        self.assertEqual(response["statusCode"], 401)
        self.assertEqual(json.loads(response["body"])["result"], "INVALID")
        self.assertEqual(self.blocklist_table.get_item_calls, [])
        self.assertEqual(self.tickets_table.update_item_calls, [])
        self.assertEqual(self.events_table.update_item_calls, [])

    def test_expired_signed_ticket_returns_410_before_database_mutations(self):
        expiry = NOW - 1

        with patch.object(self.checkin_module.time, "time", return_value=NOW):
            response = self.checkin(expiry)

        self.assertEqual(response["statusCode"], 410)
        self.assertEqual(json.loads(response["body"])["result"], "EXPIRED")
        self.assertEqual(self.blocklist_table.get_item_calls, [])
        self.assertEqual(self.tickets_table.update_item_calls, [])
        self.assertEqual(self.events_table.update_item_calls, [])

    def test_unexpired_signed_ticket_continues_to_checkin(self):
        expiry = NOW + 60

        with patch.object(self.checkin_module.time, "time", return_value=NOW):
            response = self.checkin(expiry)

        self.assertEqual(response["statusCode"], 200)
        self.assertEqual(json.loads(response["body"])["result"], "OK")
        self.assertEqual(
            self.tickets_table.update_item_calls[0]["ExpressionAttributeValues"][":now"],
            NOW,
        )
        self.assertEqual(len(self.events_table.update_item_calls), 1)

    def test_unexpired_ticket_in_blocklist_returns_403_without_checkin_mutation(self):
        self.blocklist_table.item = {"ticketId": "tk-expiry"}

        with patch.object(self.checkin_module.time, "time", return_value=NOW):
            response = self.checkin(NOW + 60)

        self.assertEqual(response["statusCode"], 403)
        self.assertEqual(json.loads(response["body"])["result"], "REVOKED")
        self.assertEqual(len(self.blocklist_table.get_item_calls), 1)
        self.assertEqual(self.tickets_table.update_item_calls, [])
        self.assertEqual(self.events_table.update_item_calls, [])

    def test_ticket_with_revoked_status_returns_403_without_event_update(self):
        self.tickets_table.update_error = self.client_error_type({
            "Error": {"Code": "ConditionalCheckFailedException"},
            "Item": {"status": {"S": "REVOKED"}},
        })

        with patch.object(self.checkin_module.time, "time", return_value=NOW):
            response = self.checkin(NOW + 60)

        self.assertEqual(response["statusCode"], 403)
        self.assertEqual(json.loads(response["body"])["result"], "REVOKED")
        self.assertEqual(len(self.tickets_table.update_item_calls), 1)
        self.assertEqual(self.events_table.update_item_calls, [])

    def test_missing_ticket_returns_404_without_event_update(self):
        self.tickets_table.update_error = self.client_error_type({
            "Error": {"Code": "ConditionalCheckFailedException"},
        })

        with patch.object(self.checkin_module.time, "time", return_value=NOW):
            response = self.checkin(NOW + 60)

        self.assertEqual(response["statusCode"], 404)
        self.assertEqual(json.loads(response["body"])["result"], "NOT_FOUND")
        self.assertEqual(len(self.tickets_table.update_item_calls), 1)
        self.assertEqual(self.events_table.update_item_calls, [])


if __name__ == "__main__":
    unittest.main()
