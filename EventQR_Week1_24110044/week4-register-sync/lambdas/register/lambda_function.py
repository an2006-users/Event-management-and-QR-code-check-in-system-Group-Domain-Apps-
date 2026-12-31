"""Lambda register: POST /events (tao su kien) va POST /register (dang ky ve)."""
import hashlib
import json
import os
import time
import uuid
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import ClientError

from eventqr_common import api_base, events_table, parse_body, resp, tickets_table

GENERATE_QR_FN = os.environ.get("GENERATE_QR_FN", "eventqr-generate-qr")
TICKET_VALID_AFTER_START = 24 * 3600  # ve het han 24 gio sau gio bat dau su kien

_lambda = boto3.client("lambda")
_serializer = TypeSerializer()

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

    ticket_id = "tk" + uuid.uuid4().hex[:16]
    normalized_email = body["email"].strip().lower()
    email_hash = hashlib.sha256(normalized_email.encode("utf-8")).hexdigest()
    unique_ticket_id = f"UNIQUE#{ev['eventId']}#{email_hash}"

    # Vé hết hạn 24 giờ sau giờ bắt đầu sự kiện. Mục test 410 dùng đúng quy tắc này
    exp = int(ev["startEpoch"]) + TICKET_VALID_AFTER_START
    ticket = {
        "ticketId": ticket_id,
        "eventId": ev["eventId"],
        "email": normalized_email,
        "fullName": body["fullName"].strip(),
        "status": "ISSUED",
        "issuedAt": int(time.time()),
        "expiresAt": exp,
    }

    def serialize_item(item):
        return {key: _serializer.serialize(value) for key, value in item.items()}

    try:
        tickets_table.meta.client.transact_write_items(
            TransactItems=[
                {
                    "Put": {
                        "TableName": tickets_table.name,
                        "Item": serialize_item({"ticketId": unique_ticket_id}),
                        "ConditionExpression": "attribute_not_exists(ticketId)",
                    }
                },
                {
                    "Put": {
                        "TableName": tickets_table.name,
                        "Item": serialize_item(ticket),
                        "ConditionExpression": "attribute_not_exists(ticketId)",
                    }
                },
                {
                    "Update": {
                        "TableName": events_table.name,
                        "Key": serialize_item({"eventId": ev["eventId"]}),
                        "UpdateExpression": "SET #registeredCount = #registeredCount + :one",
                        "ConditionExpression": "#registeredCount < #capacity",
                        "ExpressionAttributeNames": {
                            "#registeredCount": "registeredCount",
                            "#capacity": "capacity",
                        },
                        "ExpressionAttributeValues": {
                            ":one": _serializer.serialize(1),
                        },
                    }
                },
            ]
        )
    except ClientError as e:
        error_code = e.response.get("Error", {}).get("Code")
        if error_code == "TransactionCanceledException":
            reasons = e.response.get("CancellationReasons", [])
            if (
                len(reasons) > 0
                and reasons[0].get("Code") == "ConditionalCheckFailed"
            ):
                return resp(409, {"error": "EMAIL_ALREADY_REGISTERED"})
            if (
                len(reasons) > 2
                and reasons[2].get("Code") == "ConditionalCheckFailed"
            ):
                current_event = events_table.get_item(
                    Key={"eventId": ev["eventId"]},
                    ConsistentRead=True,
                ).get("Item")
                if current_event and int(current_event["registeredCount"]) >= int(
                    current_event["capacity"]
                ):
                    return resp(409, {"error": "EVENT_FULL"})
        raise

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
    body = parse_body(event)
    if body is None:
        return resp(400, {"error": "Body khong phai JSON"})
    route = event.get("routeKey", "")
    if route == "POST /events":
        return create_event(body)
    if route == "POST /register":
        return register(body, event)
    return resp(404, {"error": "Route khong ho tro", "route": route})
