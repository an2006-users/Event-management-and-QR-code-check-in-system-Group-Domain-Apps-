import importlib.util
import io
import json
import sys
import unittest
from email.message import Message
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError
from unittest.mock import patch


WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
SERVER_PATH = WORKSPACE_ROOT / "web" / "eventqr-local" / "server.py"


class FakeUpstreamResponse:
    def __init__(self, status=201, body=b'{"eventId":"ev123"}'):
        self.status = status
        self.headers = Message()
        self.headers["Content-Type"] = "application/json"
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return None

    def read(self, size):
        return self.body


class FakeRequestHandler:
    def __init__(self, body=b"", path="/api/events", authorization=None):
        self.path = path
        self.headers = Message()
        if body:
            self.headers["Content-Type"] = "application/json"
            self.headers["Content-Length"] = str(len(body))
        if authorization:
            self.headers["Authorization"] = authorization
        self.rfile = io.BytesIO(body)
        self.status = None
        self.response_headers = {}
        self.response_body = io.BytesIO()
        self.wfile = self.response_body

    def _proxy(self, method, upstream_path, query="", body=None):
        return SERVER_MODULE.EventQRHandler._proxy(
            self, method, upstream_path, query, body
        )

    def _send_json(self, status, payload):
        return SERVER_MODULE.EventQRHandler._send_json(self, status, payload)

    def send_response(self, status):
        self.status = status

    def send_header(self, name, value):
        self.response_headers[name] = value

    def end_headers(self):
        pass


spec = importlib.util.spec_from_file_location("_eventqr_local_proxy", SERVER_PATH)
SERVER_MODULE = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = SERVER_MODULE
spec.loader.exec_module(SERVER_MODULE)


class EventQRLocalProxyTests(unittest.TestCase):
    def test_events_post_forwards_iso_end_time_to_configured_api(self):
        payload = {
            "name": "Test event",
            "startAt": "2027-01-01T09:00:00+07:00",
            "endAt": "2027-01-01T17:00:00+07:00",
            "venue": "Test venue",
            "capacity": 10,
        }
        request_body = json.dumps(payload).encode("utf-8")
        handler = FakeRequestHandler(request_body)
        upstream_requests = []

        def fake_urlopen(request, timeout):
            upstream_requests.append((request, timeout))
            return FakeUpstreamResponse()

        with patch.object(SERVER_MODULE, "urlopen", side_effect=fake_urlopen):
            SERVER_MODULE.EventQRHandler.do_POST(handler)

        self.assertEqual(len(upstream_requests), 1)
        upstream_request, timeout = upstream_requests[0]
        self.assertEqual(
            upstream_request.full_url,
            f"{SERVER_MODULE.API_BASE}/events",
        )
        self.assertEqual(upstream_request.get_method(), "POST")
        self.assertEqual(upstream_request.data, request_body)
        self.assertEqual(json.loads(upstream_request.data)["endAt"], payload["endAt"])
        self.assertEqual(timeout, 25)
        self.assertEqual(handler.status, 201)
        self.assertEqual(handler.response_body.getvalue(), b'{"eventId":"ev123"}')

    def test_revoke_post_forwards_ticket_path_bearer_and_actual_response(self):
        handler = FakeRequestHandler(
            path="/api/tickets/tk123/revoke",
            authorization="Bearer test-only-token",
        )
        upstream_requests = []

        def fake_urlopen(request, timeout):
            upstream_requests.append((request, timeout))
            return FakeUpstreamResponse(200, b'{"result":"REVOKED"}')

        with patch.object(SERVER_MODULE, "urlopen", side_effect=fake_urlopen):
            SERVER_MODULE.EventQRHandler.do_POST(handler)

        self.assertEqual(len(upstream_requests), 1)
        upstream_request, timeout = upstream_requests[0]
        self.assertEqual(
            upstream_request.full_url,
            f"{SERVER_MODULE.API_BASE}/tickets/tk123/revoke",
        )
        self.assertEqual(upstream_request.get_method(), "POST")
        self.assertIsNone(upstream_request.data)
        self.assertEqual(
            dict(upstream_request.header_items())["Authorization"],
            "Bearer test-only-token",
        )
        self.assertEqual(timeout, 25)
        self.assertEqual(handler.status, 200)
        self.assertEqual(
            handler.response_body.getvalue(),
            b'{"result":"REVOKED"}',
        )

    def test_revoke_proxy_preserves_unauthorized_responses(self):
        for status in (401, 403):
            with self.subTest(status=status):
                handler = FakeRequestHandler(path="/api/tickets/tk123/revoke")
                error_body = b'{"error":"UNAUTHORIZED"}'

                def fake_urlopen(request, timeout):
                    raise HTTPError(
                        request.full_url,
                        status,
                        "Unauthorized",
                        Message(),
                        io.BytesIO(error_body),
                    )

                with patch.object(SERVER_MODULE, "urlopen", side_effect=fake_urlopen):
                    SERVER_MODULE.EventQRHandler.do_POST(handler)

                self.assertEqual(handler.status, status)
                self.assertEqual(handler.response_body.getvalue(), error_body)

    def test_revoke_post_preserves_api_http_404_and_body(self):
        handler = FakeRequestHandler(b"{}", path="/api/tickets/tk-missing/revoke")
        error_body = b'{"error":"NOT_FOUND"}'

        def fake_urlopen(request, timeout):
            raise HTTPError(
                request.full_url,
                404,
                "Not Found",
                Message(),
                io.BytesIO(error_body),
            )

        with patch.object(SERVER_MODULE, "urlopen", side_effect=fake_urlopen):
            SERVER_MODULE.EventQRHandler.do_POST(handler)

        self.assertEqual(handler.status, 404)
        self.assertEqual(handler.response_body.getvalue(), error_body)

    def test_revoke_proxy_rejects_invalid_ticket_id_without_upstream_call(self):
        handler = FakeRequestHandler(b"{}", path="/api/tickets/bad.id/revoke")

        with patch.object(SERVER_MODULE, "urlopen") as urlopen:
            SERVER_MODULE.EventQRHandler.do_POST(handler)

        self.assertEqual(handler.status, 404)
        urlopen.assert_not_called()

    def test_double_prefixed_revoke_path_is_rejected_without_upstream_call(self):
        handler = FakeRequestHandler(path="/api/api/tickets/tk123/revoke")

        with patch.object(SERVER_MODULE, "urlopen") as urlopen:
            SERVER_MODULE.EventQRHandler.do_POST(handler)

        self.assertEqual(handler.status, 404)
        urlopen.assert_not_called()

    def test_stats_get_forwards_query_and_not_found_status(self):
        handler = FakeRequestHandler(path="/api/stats?eventId=missing")
        request_path = []
        error_body = b'{"error":"Khong co su kien"}'

        def fake_urlopen(request, timeout):
            request_path.append((request.full_url, request.get_method(), timeout))
            raise HTTPError(
                request.full_url,
                404,
                "Not Found",
                Message(),
                io.BytesIO(error_body),
            )

        with patch.object(SERVER_MODULE, "urlopen", side_effect=fake_urlopen):
            SERVER_MODULE.EventQRHandler.do_GET(handler)

        self.assertEqual(
            request_path,
            [(f"{SERVER_MODULE.API_BASE}/stats?eventId=missing", "GET", 25)],
        )
        self.assertEqual(handler.status, 404)
        self.assertEqual(handler.response_body.getvalue(), error_body)

    def test_checkin_post_preserves_revoked_http_403_response(self):
        body = json.dumps({
            "qrPayload": "tk123.event123.1800000000.v1.test-signature",
            "gateId": "gate-test",
        }).encode("utf-8")
        handler = FakeRequestHandler(body, path="/api/checkin")
        response_body = b'{"result":"REVOKED"}'
        upstream_requests = []

        def fake_urlopen(request, timeout):
            upstream_requests.append((request, timeout))
            raise HTTPError(
                request.full_url,
                403,
                "Forbidden",
                Message(),
                io.BytesIO(response_body),
            )

        with patch.object(SERVER_MODULE, "urlopen", side_effect=fake_urlopen):
            SERVER_MODULE.EventQRHandler.do_POST(handler)

        request, timeout = upstream_requests[0]
        self.assertEqual(request.full_url, f"{SERVER_MODULE.API_BASE}/checkin")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.get_header("Content-type"), "application/json")
        self.assertEqual(
            json.loads(request.data),
            {
                "qrPayload": "tk123.event123.1800000000.v1.test-signature",
                "gateId": "gate-test",
            },
        )
        self.assertEqual(timeout, 25)
        self.assertEqual(handler.status, 403)
        self.assertEqual(handler.response_headers["X-EventQR-Response-Source"], "upstream")
        self.assertEqual(handler.response_body.getvalue(), response_body)

    def test_checkin_proxy_marks_upstream_400_with_empty_body(self):
        body = json.dumps({
            "qrPayload": "tk123.event123.1800000000.v1.test-signature",
            "gateId": "gate-test",
        }).encode("utf-8")
        handler = FakeRequestHandler(body, path="/api/checkin")
        upstream_headers = Message()
        upstream_headers["x-amzn-requestid"] = "unit-test-request-id"

        def fake_urlopen(request, timeout):
            raise HTTPError(
                request.full_url,
                400,
                "Bad Request",
                upstream_headers,
                io.BytesIO(b""),
            )

        with patch.object(SERVER_MODULE, "urlopen", side_effect=fake_urlopen):
            SERVER_MODULE.EventQRHandler.do_POST(handler)

        self.assertEqual(handler.status, 400)
        self.assertEqual(handler.response_body.getvalue(), b"")
        self.assertEqual(handler.response_headers["X-EventQR-Response-Source"], "upstream")
        self.assertEqual(
            handler.response_headers["X-EventQR-Upstream-Request-Id"],
            "unit-test-request-id",
        )

    def test_checkin_proxy_identifies_local_json_validation_error(self):
        handler = FakeRequestHandler(b"not-json", path="/api/checkin")

        with patch.object(SERVER_MODULE, "urlopen") as urlopen:
            SERVER_MODULE.EventQRHandler.do_POST(handler)

        self.assertEqual(handler.status, 400)
        self.assertEqual(
            handler.response_headers["X-EventQR-Response-Source"],
            "local-proxy",
        )
        self.assertEqual(json.loads(handler.response_body.getvalue())["error"], "Request body must be valid JSON")
        urlopen.assert_not_called()

    def test_server_binds_only_to_ipv4_loopback(self):
        created = {}

        class FakeServer:
            def __init__(self, address, handler):
                created["address"] = address

            def serve_forever(self):
                raise KeyboardInterrupt

            def server_close(self):
                created["closed"] = True

        with patch.object(SERVER_MODULE, "ThreadingHTTPServer", FakeServer), \
             patch.object(sys, "argv", ["server.py", "--port", "8767"]):
            SERVER_MODULE.main()

        self.assertEqual(created["address"], ("127.0.0.1", 8767))
        self.assertTrue(created["closed"])


if __name__ == "__main__":
    unittest.main()
