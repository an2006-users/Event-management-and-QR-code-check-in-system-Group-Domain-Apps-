"""Local EventQR test console and fixed-host API proxy."""

import argparse
import json
import re
from email.utils import parsedate_to_datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


API_BASE = "https://b0y8may98a.execute-api.us-east-1.amazonaws.com"
WEB_ROOT = Path(__file__).resolve().parent
LOOPBACK_HOST = "127.0.0.1"
LOCAL_SERVER_VERSION = "eventqr-local-checkin-diagnostics-v1"
MAX_REQUEST_BYTES = 64 * 1024
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
TICKET_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,80}$")


class EventQRHandler(SimpleHTTPRequestHandler):
    server_version = "EventQRLocal/1.0"
    sys_version = ""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_ROOT), **kwargs)

    def log_message(self, format_string, *args):
        return

    def end_headers(self):
        self.send_header("X-EventQR-Local-Version", LOCAL_SERVER_VERSION)
        server = getattr(self, "server", None)
        if server is not None:
            self.send_header("X-EventQR-Local-Port", str(server.server_port))
        if not urlsplit(self.path).path.startswith("/api/"):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        parsed = urlsplit(self.path)
        if parsed.path == "/api/server-time":
            self._server_time()
            return

        if parsed.path == "/api/stats":
            self._proxy("GET", "/stats", parsed.query)
            return

        match = re.fullmatch(r"/api/tickets/([^/]+)/qr", parsed.path)
        if match and TICKET_ID_PATTERN.fullmatch(match.group(1)):
            self._proxy("GET", f"/tickets/{match.group(1)}/qr")
            return

        if parsed.path.startswith("/api/"):
            self._send_json(404, {"error": "Local proxy route not found"})
            return

        super().do_GET()

    def _server_time(self):
        request = Request(
            f"{API_BASE}/register",
            headers={
                "Origin": "http://127.0.0.1",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
            method="OPTIONS",
        )
        try:
            with urlopen(request, timeout=10) as response:
                date_header = response.headers.get("Date")
                if not 200 <= response.status < 300 or not date_header:
                    self._send_json(502, {"error": "AWS API did not provide server time"})
                    return
        except (HTTPError, URLError, TimeoutError, OSError):
            self._send_json(502, {"error": "Could not obtain time from the configured AWS API"})
            return

        try:
            server_date = parsedate_to_datetime(date_header)
            if server_date.tzinfo is None:
                raise ValueError("Date header has no timezone")
            server_time = int(server_date.timestamp())
        except (TypeError, ValueError, OverflowError):
            self._send_json(502, {"error": "AWS API returned an invalid Date header"})
            return
        self._send_json(200, {"serverTime": server_time})

    def do_POST(self):
        parsed = urlsplit(self.path)
        is_revoke = False
        if parsed.path in {"/api/events", "/api/register", "/api/checkin"}:
            upstream_path = parsed.path.removeprefix("/api")
        else:
            revoke_match = re.fullmatch(r"/api/tickets/([^/]+)/revoke", parsed.path)
            if not revoke_match or not TICKET_ID_PATTERN.fullmatch(revoke_match.group(1)):
                self._send_json(404, {"error": "Local proxy route not found"})
                return
            upstream_path = f"/tickets/{revoke_match.group(1)}/revoke"
            is_revoke = True

        content_type = self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "Invalid Content-Length"})
            return

        if is_revoke and content_length == 0:
            self._proxy("POST", upstream_path)
            return
        if content_type != "application/json":
            self._send_json(415, {"error": "Content-Type must be application/json"})
            return
        if content_length <= 0 or content_length > MAX_REQUEST_BYTES:
            self._send_json(413, {"error": "Request body size is not allowed"})
            return

        body = self.rfile.read(content_length)
        try:
            json.loads(body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            self._send_json(400, {"error": "Request body must be valid JSON"})
            return

        self._proxy("POST", upstream_path, body=body)

    def _proxy(self, method, upstream_path, query="", body=None):
        url = f"{API_BASE}{upstream_path}"
        if query:
            url = f"{url}?{query}"

        headers = {"Accept": "*/*"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        authorization = self.headers.get("Authorization")
        if authorization:
            headers["Authorization"] = authorization

        request = Request(url, data=body, headers=headers, method=method)
        try:
            with urlopen(request, timeout=25) as response:
                status = response.status
                response_headers = response.headers
                response_body = response.read(MAX_RESPONSE_BYTES + 1)
        except HTTPError as error:
            status = error.code
            response_headers = error.headers
            response_body = error.read(MAX_RESPONSE_BYTES + 1)
        except (URLError, TimeoutError, OSError):
            self._send_json(502, {"error": "Could not reach the configured AWS API"})
            return

        if len(response_body) > MAX_RESPONSE_BYTES:
            self._send_json(502, {"error": "AWS API response exceeded the local size limit"})
            return

        self.send_response(status)
        content_type = response_headers.get("Content-Type")
        if content_type:
            self.send_header("Content-Type", content_type)
        location = response_headers.get("Location")
        if location:
            self.send_header("Location", location)
        self.send_header("X-EventQR-Response-Source", "upstream")
        for header_name in ("x-amzn-requestid", "x-amz-apigw-id"):
            request_id = response_headers.get(header_name)
            if request_id:
                self.send_header("X-EventQR-Upstream-Request-Id", request_id)
                break
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(response_body)))
        self.end_headers()
        if response_body:
            self.wfile.write(response_body)

    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("X-EventQR-Response-Source", "local-proxy")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    parser = argparse.ArgumentParser(description="Run the local EventQR AWS test console.")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    server = ThreadingHTTPServer((LOOPBACK_HOST, args.port), EventQRHandler)
    print(f"EventQR local console: http://{LOOPBACK_HOST}:{args.port}")
    print(f"Upstream API: {API_BASE}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
