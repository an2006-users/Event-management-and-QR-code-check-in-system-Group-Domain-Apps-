import hashlib
import hmac
import importlib.util
import os
import sys
import types
import unittest
from pathlib import Path


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
GENERATE_QR_PATH = WORKSPACE_ROOT / "lambdas" / "generate_qr" / "lambda_function.py"
HMAC_KEY = b"unit-test-key"


class GenerateQrExpiryTests(unittest.TestCase):
    def setUp(self):
        boto3_module = types.ModuleType("boto3")
        boto3_module.client = lambda name, **kwargs: object()
        qrcode_module = types.ModuleType("qrcode")
        qrcode_image_module = types.ModuleType("qrcode.image")
        qrcode_pure_module = types.ModuleType("qrcode.image.pure")
        qrcode_pure_module.PyPNGImage = object()
        qrcode_module.image = qrcode_image_module

        common_module = types.ModuleType("eventqr_common")
        common_module.current_key = lambda: ("v1", HMAC_KEY)
        common_module.resp = lambda *args, **kwargs: {}
        common_module.sign = lambda payload, key: hmac.new(
            key, payload.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        common_module.tickets_table = object()

        fake_modules = {
            "boto3": boto3_module,
            "qrcode": qrcode_module,
            "qrcode.image": qrcode_image_module,
            "qrcode.image.pure": qrcode_pure_module,
            "eventqr_common": common_module,
        }
        self.previous_modules = {
            name: sys.modules.get(name) for name in fake_modules
        }
        sys.modules.update(fake_modules)
        self.previous_environment = {
            name: os.environ.get(name) for name in ("QR_BUCKET", "TOPIC_ARN")
        }
        os.environ["QR_BUCKET"] = "unit-test-bucket"
        os.environ["TOPIC_ARN"] = "arn:aws:sns:us-east-1:000000000000:test"
        self.module_name = "_eventqr_generate_qr_under_test"
        spec = importlib.util.spec_from_file_location(self.module_name, GENERATE_QR_PATH)
        self.generate_module = importlib.util.module_from_spec(spec)
        sys.modules[self.module_name] = self.generate_module
        spec.loader.exec_module(self.generate_module)

    def tearDown(self):
        sys.modules.pop(self.module_name, None)
        for name, previous_module in self.previous_modules.items():
            if previous_module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = previous_module
        for name, value in self.previous_environment.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value

    def test_qr_hmac_payload_uses_ticket_end_epoch_exactly(self):
        ticket = {
            "ticketId": "tk-test",
            "eventId": "ev-test",
            "expiresAt": 1_798_815_600,
        }

        kid, qr_payload = self.generate_module.build_qr(ticket)
        payload, signature = qr_payload.rsplit(".", 1)

        self.assertEqual(kid, "v1")
        self.assertEqual(payload, "tk-test.ev-test.1798815600.v1")
        self.assertEqual(
            signature,
            self.generate_module.sign(payload, HMAC_KEY),
        )


if __name__ == "__main__":
    unittest.main()
