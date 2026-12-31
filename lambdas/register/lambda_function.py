"""Lambda register: POST /events (tao su kien) va POST /register (dang ky ve)."""
import json
import os
import random
import time
import uuid
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

from eventqr_common import admin_denied, api_base, events_table, parse_body, resp, tickets_table

GENERATE_QR_FN = os.environ.get("GENERATE_QR_FN", "eventqr-generate-qr")
TICKET_VALID_AFTER_START = 24 * 3600  # ve het han 24 gio sau gio bat dau su kien

_lambda = boto3.client("lambda")

#	Kiểm tra đủ trường, đọc startAt dạng ISO (ví dụ 2026-12-20T08:00:00+07:00), ghi sự kiện với bộ đếm bằng 0, trả 201 kèm eventId
def create_event(body):
    missing = [f for f in ("name", "startAt", "venue", "capacity") if not body.get(f)]
    if missing:
        return resp(400, {"error": "Thieu truong", "fields": missing})
    try:
        start = datetime.fromisoformat(body["startAt"])
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        capacity = int(body["capacity"])
        if capacity <= 0:
            raise ValueError
    except ValueError:
        return resp(400, {"error": "startAt phai dang ISO 8601, capacity la so nguyen duong"})

    event_id = "ev" + uuid.uuid4().hex[:10]
    events_table.put_item(Item={
        "eventId": event_id,
        "name": body["name"],
        "venue": body["venue"],
        "startAt": start.isoformat(),
        "startEpoch": int(start.timestamp()),
        "capacity": capacity,
        "registeredCount": 0,
        "checkedInCount": 0,
        "createdAt": int(time.time()),
    })
    return resp(201, {"eventId": event_id})


def register(body, event):
    missing = [f for f in ("eventId", "email", "fullName") if not body.get(f)]
    if missing:
        return resp(400, {"error": "Thieu truong", "fields": missing})

    ev = events_table.get_item(Key={"eventId": body["eventId"]}).get("Item")
    if not ev:
        return resp(404, {"error": "Khong co su kien"})

    # Giu cho va chong trung email trong MOT giao dich DynamoDB:
    # (1) ghi ban ghi REG#<eventId>#<email>, that bai neu email nay da dang ky su kien (T8)
    # (2) tang bo dem, that bai neu het cho. Mot dieu kien sai thi ca hai deu khong ghi.
    email = body["email"].strip().lower()
        # Nhieu nguoi dang ky cung luc vao cung su kien co the lam giao dich bi huy vi TransactionConflict
    # (cung ghi vao ban ghi bo dem) -> thu lai voi thoi gian cho tang dan, khong bao nham la het cho.
    for attempt in range(8):
        try:
            events_table.meta.client.transact_write_items(TransactItems=[
                {"Put": {
                    "TableName": events_table.name,
                    "Item": {"eventId": f"REG#{ev['eventId']}#{email}", "type": "registration",
                             "createdAt": int(time.time())},
                    "ConditionExpression": "attribute_not_exists(eventId)",
                }},
                {"Update": {
                    "TableName": events_table.name,
                    "Key": {"eventId": ev["eventId"]},
                    "UpdateExpression": "ADD registeredCount :one",
                    "ConditionExpression": "registeredCount < #cap",
                    "ExpressionAttributeNames": {"#cap": "capacity"},  # capacity la tu khoa danh rieng cua DynamoDB
                    "ExpressionAttributeValues": {":one": 1},
                }},
            ])
            break
        except ClientError as e:
            if e.response["Error"]["Code"] != "TransactionCanceledException":
                raise
            reasons = [r.get("Code") for r in e.response.get("CancellationReasons", [])] + [None, None]
            if reasons[0] == "ConditionalCheckFailed":
                return resp(409, {"error": "Email nay da dang ky su kien", "code": "EMAIL_ALREADY_REGISTERED"})
            if reasons[1] == "ConditionalCheckFailed":
                return resp(409, {"error": "Su kien da het cho"})
            print("Xung dot giao dich, thu lai lan", attempt + 1, reasons[:2])
            time.sleep(min(1.0, 0.05 * 2 ** attempt) * random.uniform(0.5, 1.5))
    else:
        return resp(503, {"error": "He thong dang ban, vui long thu lai", "code": "TRY_AGAIN"})
    ticket_id = "tk" + uuid.uuid4().hex[:16]
    # Vé hết hạn 24 giờ sau giờ bắt đầu sự kiện. Mục test 410 dùng đúng quy tắc này
    exp = int(ev["startEpoch"]) + TICKET_VALID_AFTER_START
    tickets_table.put_item(Item={
        "ticketId": ticket_id,
        "eventId": ev["eventId"],
        "email": email,
        "fullName": body["fullName"].strip(),
        "status": "ISSUED",
        "issuedAt": int(time.time()),
        "expiresAt": exp,
    })

    # Link GET /tickets/{id}/qr. Mỗi lần mở link, hệ thống tạo một presigned URL mới
    qr_url = f"{api_base(event)}/tickets/{ticket_id}/qr"
    # Goi bat dong bo: nguoi dung khong phai cho tao anh QR va gui email
    _lambda.invoke(
        FunctionName=GENERATE_QR_FN,
        # Gọi generate-qr chạy nền, người dùng nhận ticketId ngay mà không phải chờ tạo ảnh và gửi email
        InvocationType="Event",
        Payload=json.dumps({"ticketId": ticket_id, "qrUrl": qr_url, "eventName": ev["name"]}).encode(),
    )
    return resp(201, {"ticketId": ticket_id, "qrUrl": qr_url})


def lambda_handler(event, context):
    route = event.get("routeKey", "")
    # Tao su kien la thao tac cua ban to chuc: kiem tra khoa quan tri truoc khi doc body
    if route == "POST /events":
        denied = admin_denied(event)
        if denied:
            return denied
    body = parse_body(event)
    if body is None:
        return resp(400, {"error": "Body khong phai JSON"})
    if route == "POST /events":
        return create_event(body)
    if route == "POST /register":
        return register(body, event)
    return resp(404, {"error": "Route khong ho tro", "route": route})
