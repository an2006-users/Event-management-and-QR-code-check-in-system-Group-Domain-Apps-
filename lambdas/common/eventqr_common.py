import base64
import hashlib
import hmac
import json
import os
import time

import boto3

REGION = os.environ.get("AWS_REGION", "us-east-1")
EVENTS_TABLE = os.environ.get("EVENTS_TABLE", "eventqr-events")
TICKETS_TABLE = os.environ.get("TICKETS_TABLE", "eventqr-tickets")
BLOCKLIST_TABLE = os.environ.get("BLOCKLIST_TABLE", "eventqr-blocklist")
SECRET_ID = os.environ.get("SECRET_ID", "eventqr/hmac-key")
ADMIN_SECRET_ID = os.environ.get("ADMIN_SECRET_ID", "eventqr/admin-key")

_ddb = boto3.resource("dynamodb", region_name=REGION)
_sm = boto3.client("secretsmanager", region_name=REGION)

# Kết nối với 3 bảng
events_table = _ddb.Table(EVENTS_TABLE)
tickets_table = _ddb.Table(TICKETS_TABLE)
blocklist_table = _ddb.Table(BLOCKLIST_TABLE)

# Cache khoa trong mot container Lambda: {kid: key_bytes}
_KEYS = {}
_KEYS_LOADED_AT = 0
_KEY_TTL = 300  # 5 phut thi doc lai secret (de nhan khoa moi sau khi xoay)


def _decode_key(raw):
    try:
        return base64.b64decode(raw, validate=True)
    except Exception:
        return raw.encode()


def _load_keys():
    global _KEYS, _KEYS_LOADED_AT
    keys = {}
    current_kid = None
    for stage in ("AWSCURRENT", "AWSPREVIOUS"):
        try:
            sec = json.loads(_sm.get_secret_value(SecretId=SECRET_ID, VersionStage=stage)["SecretString"])
        except _sm.exceptions.ResourceNotFoundException:
            continue  # chua co ban AWSPREVIOUS (chua xoay khoa lan nao)
        keys.setdefault(sec["kid"], _decode_key(sec["key"]))
        if stage == "AWSCURRENT":
            current_kid = sec["kid"]
    _KEYS = keys
    _KEYS["__current__"] = current_kid
    _KEYS_LOADED_AT = time.time()

# Trả khóa hiện hành, dùng khi ký vé mới
def current_key():
    if not _KEYS or time.time() - _KEYS_LOADED_AT > _KEY_TTL:
        _load_keys()
    kid = _KEYS["__current__"]
    return kid, _KEYS[kid]

#Trả khóa theo kid ghi trong QR, dùng khi check-in
def key_for(kid):
    if kid not in _KEYS or time.time() - _KEYS_LOADED_AT > _KEY_TTL:
        _load_keys()
    return _KEYS.get(kid)

def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

# Tính HMAC-SHA256 rồi mã hóa base64url
def sign(payload, key):
    return b64url(hmac.new(key, payload.encode(), hashlib.sha256).digest())

# Trả kết quả cho API Gateway dạng JSON, có hỗ trợ tiếng Việt
def resp(status, body, headers=None):
    h = {"Content-Type": "application/json; charset=utf-8"}
    if headers:
        h.update(headers)
    return {"statusCode": status, "headers": h, "body": json.dumps(body, ensure_ascii=False, default=str)}

# Đọc body JSON của request, trả None nếu không phải JSON
def parse_body(event):
    raw = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode()
    try:
        return json.loads(raw)
    except ValueError:
        return None

# Lấy địa chỉ gốc của API từ chính request, dùng để tạo link vé
def api_base(event):
    """URL goc cua HTTP API (stage $default) lay tu chinh request."""
    return "https://" + event["requestContext"]["domainName"]

# Xac thuc thao tac quan tri
# Khoa quan tri luu trong Secrets Manager (eventqr/admin-key), khong nam trong code hay bien moi truong.
# Ban to chuc gui khoa qua header x-admin-key; sai hoac thieu khoa thi tra 401.
_ADMIN = {"key": None, "at": 0}

def _admin_key():
    if not _ADMIN["key"] or time.time() - _ADMIN["at"] > _KEY_TTL:
        _ADMIN["key"] = _sm.get_secret_value(SecretId=ADMIN_SECRET_ID)["SecretString"].strip()
        _ADMIN["at"] = time.time()
    return _ADMIN["key"]

def admin_denied(event):
    """Tra ve response 401 neu request khong co khoa quan tri dung, None neu hop le."""
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    given = (headers.get("x-admin-key") or "").strip()
    if not given or not hmac.compare_digest(given.encode(), _admin_key().encode()):
        print("Tu choi thao tac quan tri:", event.get("routeKey"), "co gui khoa" if given else "khong gui khoa")
        return resp(401, {"error": "Can khoa quan tri hop le (header x-admin-key)", "code": "ADMIN_KEY_REQUIRED"})
    return None
