import importlib.util
import json
import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
REGISTER_PATH = WORKSPACE_ROOT / "lambdas" / "register" / "lambda_function.py"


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

    def get_item(self, **kwargs):
        self.get_item_calls.append(kwargs)
        return {"Item": self.item} if self.item else {}


class RegisterTransactionTests(unittest.TestCase):
    def setUp(self):
        self.event = {
            "eventId": "event-123",
            "name": "Test event",
            "startEpoch": 1_800_000_000,
            "capacity": 2,
            "registeredCount": 0,
        }
        self.transaction_client = FakeTransactionClient()
        self.events_table = FakeTable("events", item=self.event)
        self.tickets_table = FakeTable("tickets", client=self.transaction_client)
        self.invoke_calls = []

        boto3_module = types.ModuleType("boto3")
        boto3_module.client = lambda name: SimpleNamespace(
            invoke=lambda **kwargs: self.invoke_calls.append(kwargs)
        )
        boto3_dynamodb_module = types.ModuleType("boto3.dynamodb")
        boto3_types_module = types.ModuleType("boto3.dynamodb.types")
        boto3_types_module.TypeSerializer = FakeSerializer
        botocore_module = types.ModuleType("botocore")
        botocore_exceptions_module = types.ModuleType("botocore.exceptions")
        botocore_exceptions_module.ClientError = FakeClientError
        common_module = types.ModuleType("eventqr_common")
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

    def register_ticket(self):
        return self.register_module.register(
            {
                "eventId": self.event["eventId"],
                "email": " Person@Example.com ",
                "fullName": " Test Person ",
            },
            {"requestContext": {"domainName": "api.example"}},
        )

    def test_registration_succeeds_with_low_level_numeric_transaction_operand(self):
        response = self.register_ticket()

        self.assertEqual(response["statusCode"], 201)
        response_body = json.loads(response["body"])
        self.assertTrue(response_body["ticketId"].startswith("tk"))
        self.assertEqual(
            response_body["qrUrl"],
            f"https://api.example/tickets/{response_body['ticketId']}/qr",
        )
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
        self.assertEqual(len(self.invoke_calls), 1)
        self.assertEqual(self.invoke_calls[0]["InvocationType"], "Event")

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
