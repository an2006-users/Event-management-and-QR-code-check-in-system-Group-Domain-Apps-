import importlib.util
import json
import sys
import types
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
REGISTER_PATH = WORKSPACE_ROOT / "lambdas" / "register" / "lambda_function.py"
ISSUED_AT = int(datetime(
    2027, 1, 1, 8, 0, tzinfo=timezone(timedelta(hours=7))
).timestamp())


class FakeClientError(Exception):
    def __init__(self, response):
        super().__init__("DynamoDB transaction cancelled")
        self.response = response


class FakeSerializer:
    def serialize(self, value):
        if isinstance(value, str):
            return {"S": value}
        if isinstance(value, int):
            return {"N": str(value)}
        raise TypeError(f"Unsupported test value: {type(value).__name__}")


class FakeTransactionClient:
    def __init__(self, cancellation_reasons=None):
        self.cancellation_reasons = cancellation_reasons
        self.request = None

    def transact_write_items(self, **kwargs):
        self.request = kwargs
        if self.cancellation_reasons is not None:
            raise FakeClientError({
                "Error": {"Code": "TransactionCanceledException"},
                "CancellationReasons": self.cancellation_reasons,
            })


class FakeTable:
    def __init__(self, name, client=None, item=None):
        self.name = name
        self.meta = SimpleNamespace(client=client)
        self.item = item
        self.get_item_calls = []
        self.put_item_calls = []

    def get_item(self, **kwargs):
        self.get_item_calls.append(kwargs)
        return {"Item": self.item} if self.item else {}

    def put_item(self, **kwargs):
        self.put_item_calls.append(kwargs)


class RegisterTransactionTests(unittest.TestCase):
    def setUp(self):
        self.event = {
            "eventId": "event-123",
            "name": "Test event",
            "startEpoch": 1_800_000_000,
            "endEpoch": 1_800_000_100,
            "capacity": 2,
            "registeredCount": 0,
        }
        self.transaction_client = FakeTransactionClient()
        self.resource_client = object()
        self.events_table = FakeTable("events", item=self.event)
        self.tickets_table = FakeTable("tickets", client=self.resource_client)
        self.invoke_calls = []
        self.dynamodb_client_options = None

        boto3_module = types.ModuleType("boto3")
        lambda_client = SimpleNamespace(
            invoke=lambda **kwargs: self.invoke_calls.append(kwargs)
        )

        def fake_boto3_client(name, **kwargs):
            if name == "lambda":
                return lambda_client
            if name == "dynamodb":
                self.dynamodb_client_options = kwargs
                return self.transaction_client
            raise AssertionError(f"Unexpected boto3 client: {name}")

        boto3_module.client = fake_boto3_client
        boto3_dynamodb_module = types.ModuleType("boto3.dynamodb")
        boto3_types_module = types.ModuleType("boto3.dynamodb.types")
        boto3_types_module.TypeSerializer = FakeSerializer
        botocore_module = types.ModuleType("botocore")
        botocore_exceptions_module = types.ModuleType("botocore.exceptions")
        botocore_exceptions_module.ClientError = FakeClientError
        common_module = types.ModuleType("eventqr_common")
        common_module.REGION = "us-east-1"
        common_module.api_base = lambda event: "https://api.example"
        common_module.events_table = self.events_table
        common_module.parse_body = lambda event: event.get("body")
        common_module.resp = lambda status, body, headers=None: {
            "statusCode": status,
            "headers": headers or {},
            "body": json.dumps(body),
        }
        common_module.tickets_table = self.tickets_table

        fake_modules = {
            "boto3": boto3_module,
            "boto3.dynamodb": boto3_dynamodb_module,
            "boto3.dynamodb.types": boto3_types_module,
            "botocore": botocore_module,
            "botocore.exceptions": botocore_exceptions_module,
            "eventqr_common": common_module,
        }
        self.module_name = "_eventqr_register_under_test"
        self.previous_modules = {
            name: sys.modules.get(name) for name in fake_modules
        }
        sys.modules.update(fake_modules)
        spec = importlib.util.spec_from_file_location(self.module_name, REGISTER_PATH)
        self.register_module = importlib.util.module_from_spec(spec)
        sys.modules[self.module_name] = self.register_module
        spec.loader.exec_module(self.register_module)

    def tearDown(self):
        sys.modules.pop(self.module_name, None)
        for name, previous_module in self.previous_modules.items():
            if previous_module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = previous_module

    def register_ticket(self, **extra_fields):
        body = {
            "eventId": self.event["eventId"],
            "email": " Person@Example.com ",
            "fullName": " Test Person ",
        }
        body.update(extra_fields)
        with patch.object(self.register_module.time, "time", return_value=ISSUED_AT):
            return self.register_module.register(
                body,
                {"requestContext": {"domainName": "api.example"}},
            )

    def create_event(self, **overrides):
        body = {
            "name": "Configured event",
            "startAt": "2027-01-01T09:00:00+07:00",
            "endAt": "2027-01-01T17:00:00+07:00",
            "venue": "Test venue",
            "capacity": 10,
        }
        body.update(overrides)
        with patch.object(self.register_module.time, "time", return_value=ISSUED_AT):
            return self.register_module.create_event(body)

    def test_registration_succeeds_with_low_level_numeric_transaction_operand(self):
        response = self.register_ticket()

        self.assertEqual(response["statusCode"], 201)
        response_body = json.loads(response["body"])
        self.assertTrue(response_body["ticketId"].startswith("tk"))
        self.assertEqual(
            response_body["qrUrl"],
            f"https://api.example/tickets/{response_body['ticketId']}/qr",
        )
        self.assertEqual(response_body["issuedAt"], ISSUED_AT)
        self.assertEqual(
            response_body["expiresAt"],
            self.event["endEpoch"],
        )
        self.assertEqual(response_body["serverTime"], ISSUED_AT)
        transaction = self.transaction_client.request["TransactItems"]
        self.assertEqual(len(transaction), 3)
        marker = transaction[0]["Put"]["Item"]
        self.assertNotIn("eventId", marker)
        self.assertTrue(marker["ticketId"]["S"].startswith("UNIQUE#event-123#"))
        self.assertEqual(
            transaction[0]["Put"]["ConditionExpression"],
            "attribute_not_exists(ticketId)",
        )
        ticket = transaction[1]["Put"]["Item"]
        self.assertEqual(ticket["email"]["S"], "person@example.com")
        self.assertEqual(
            transaction[1]["Put"]["ConditionExpression"],
            "attribute_not_exists(ticketId)",
        )
        update = transaction[2]["Update"]
        self.assertEqual(
            update["UpdateExpression"],
            "SET #registeredCount = #registeredCount + :one",
        )
        self.assertEqual(
            update["ConditionExpression"],
            "#registeredCount < #capacity",
        )
        self.assertEqual(update["ExpressionAttributeValues"][":one"], {"N": "1"})
        self.assertEqual(
            self.register_module._dynamodb_client,
            self.transaction_client,
        )
        self.assertEqual(
            self.dynamodb_client_options,
            {"region_name": "us-east-1"},
        )
        self.assertFalse(hasattr(self.resource_client, "transact_write_items"))
        self.assertEqual(len(self.invoke_calls), 1)
        self.assertEqual(self.invoke_calls[0]["InvocationType"], "Event")

    def test_client_cannot_override_event_end_as_ticket_expiry(self):
        requested_expiry = "1970-01-01T00:00:00+00:00"

        response = self.register_ticket(expiresAt=requested_expiry, issuedAt=1)

        self.assertEqual(response["statusCode"], 201)
        response_body = json.loads(response["body"])
        self.assertEqual(response_body["issuedAt"], ISSUED_AT)
        self.assertEqual(response_body["expiresAt"], self.event["endEpoch"])
        self.assertIsInstance(response_body["expiresAt"], int)
        self.assertEqual(
            self.transaction_client.request["TransactItems"][1]["Put"]["Item"]["expiresAt"],
            {"N": str(self.event["endEpoch"])},
        )

    def test_event_end_equal_to_server_issued_at_is_accepted(self):
        self.event["startEpoch"] = ISSUED_AT - 1
        self.event["endEpoch"] = ISSUED_AT

        response = self.register_ticket()

        self.assertEqual(response["statusCode"], 201)
        self.assertEqual(json.loads(response["body"])["expiresAt"], ISSUED_AT)

    def test_event_end_before_server_issued_at_is_rejected_without_writes(self):
        self.event["endEpoch"] = ISSUED_AT - 1

        response = self.register_ticket(expiresAt="2030-01-01T00:00:00+07:00")

        self.assertEqual(response["statusCode"], 410)
        self.assertEqual(
            json.loads(response["body"])["error"],
            "EVENT_TICKET_EXPIRY_PASSED",
        )
        self.assertIsNone(self.transaction_client.request)
        self.assertEqual(self.invoke_calls, [])

    def test_event_without_end_epoch_is_rejected_without_writes(self):
        self.event.pop("endEpoch")

        response = self.register_ticket()

        self.assertEqual(response["statusCode"], 409)
        self.assertEqual(
            json.loads(response["body"])["error"],
            "EVENT_END_TIME_NOT_CONFIGURED",
        )
        self.assertIsNone(self.transaction_client.request)
        self.assertEqual(self.invoke_calls, [])

    def test_create_event_persists_configured_dates_without_table_schema_changes(self):
        response = self.create_event()

        self.assertEqual(response["statusCode"], 201)
        item = self.events_table.put_item_calls[0]["Item"]
        self.assertEqual(item["startEpoch"], int(datetime.fromisoformat(
            "2027-01-01T09:00:00+07:00"
        ).timestamp()))
        self.assertEqual(item["endEpoch"], int(datetime.fromisoformat(
            "2027-01-01T17:00:00+07:00"
        ).timestamp()))
        self.assertEqual(item["startAt"], "2027-01-01T09:00:00+07:00")
        self.assertEqual(item["endAt"], "2027-01-01T17:00:00+07:00")
        self.assertNotIn("ticketExpiresAt", item)
        self.assertNotIn("ticketExpiresEpoch", item)

    def test_create_event_rejects_start_in_past(self):
        response = self.create_event(startAt="2027-01-01T07:59:00+07:00")

        self.assertEqual(response["statusCode"], 400)
        self.assertEqual(json.loads(response["body"])["error"], "START_AT_IN_PAST")
        self.assertEqual(self.events_table.put_item_calls, [])

    def test_create_event_rejects_end_not_after_start(self):
        bad_end = self.create_event(endAt="2027-01-01T08:59:00+07:00")
        equal_end = self.create_event(endAt="2027-01-01T09:00:00+07:00")

        self.assertEqual(bad_end["statusCode"], 400)
        self.assertEqual(
            json.loads(bad_end["body"])["error"],
            "EVENT_END_BEFORE_START",
        )
        self.assertEqual(equal_end["statusCode"], 400)
        self.assertEqual(
            json.loads(equal_end["body"])["error"],
            "EVENT_END_BEFORE_START",
        )
        self.assertEqual(self.events_table.put_item_calls, [])

    def test_duplicate_email_returns_http_409(self):
        self.transaction_client.cancellation_reasons = [
            {"Code": "ConditionalCheckFailed"},
            {"Code": "None"},
            {"Code": "None"},
        ]

        response = self.register_ticket()

        self.assertEqual(response["statusCode"], 409)
        self.assertEqual(json.loads(response["body"])["error"], "EMAIL_ALREADY_REGISTERED")
        self.assertEqual(self.invoke_calls, [])

    def test_full_event_returns_http_409(self):
        self.event["registeredCount"] = 2
        self.transaction_client.cancellation_reasons = [
            {"Code": "None"},
            {"Code": "None"},
            {"Code": "ConditionalCheckFailed"},
        ]

        response = self.register_ticket()

        self.assertEqual(response["statusCode"], 409)
        self.assertEqual(json.loads(response["body"])["error"], "EVENT_FULL")
        self.assertTrue(self.events_table.get_item_calls[-1]["ConsistentRead"])
        self.assertEqual(self.invoke_calls, [])


if __name__ == "__main__":
    unittest.main()
