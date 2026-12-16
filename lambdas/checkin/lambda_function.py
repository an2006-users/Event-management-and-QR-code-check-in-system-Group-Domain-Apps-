"""Lambda checkin: POST /checkin {qrPayload, gateId}.
401 sai chu ky / sai dinh dang, 410 het han, 403 da thu hoi, 404 khong co ve, 409 da check-in.
"""
import hmac
import time
from botocore.exceptions import ClientError
from eventqr_common import blocklist_table, events_table, key_for, parse_body, resp, sign, tickets_table


def lambda_handler(event, context):
    body = parse_body(event) or {}
    qr = (body.get("qrPayload") or "").strip()
    gate = (body.get("gateId") or "gate-1").strip()[:32]

    # 1. Dinh dang: ticketId.eventId.exp.kid.sig
    parts = qr.split(".")
    if len(parts) != 5:
        return resp(401, {"result": "INVALID", "error": "Ma QR khong dung dinh dang"})
    ticket_id, event_id, exp, kid, sig = parts

    # 2. Chu ky HMAC (so sanh thoi gian co dinh)
    key = key_for(kid)
    payload = f"{ticket_id}.{event_id}.{exp}.{kid}"
    if key is None or not hmac.compare_digest(sign(payload, key), sig):
        return resp(401, {"result": "INVALID", "error": "Chu ky khong hop le"})

    # 3. Han dung
    now = int(time.time())
    if not exp.isdigit() or now > int(exp):
        return resp(410, {"result": "EXPIRED", "error": "Ve da het han"})

    # 4. Blocklist (ve bi thu hoi)
    if blocklist_table.get_item(Key={"ticketId": ticket_id}).get("Item"):
        return resp(403, {"result": "REVOKED", "error": "Ve da bi thu hoi"})

    # 5. Ghi co dieu kien: chi doi sang CHECKED_IN khi ve dang ISSUED va chua co checkedInAt
    try:
        out = tickets_table.update_item(
            Key={"ticketId": ticket_id},
            UpdateExpression="SET #s = :checked_in, checkedInAt = :now, gateId = :gate",
            ConditionExpression="#s = :issued AND attribute_not_exists(checkedInAt)",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":checked_in": "CHECKED_IN", ":issued": "ISSUED", ":now": now, ":gate": gate},
            ReturnValues="ALL_NEW",
            ReturnValuesOnConditionCheckFailure="ALL_OLD",
        )
    except ClientError as e:
        if e.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
        old = e.response.get("Item")
        if not old:
            return resp(404, {"result": "NOT_FOUND", "error": "Khong co ve"})
        if old.get("status", {}).get("S") == "REVOKED":
            return resp(403, {"result": "REVOKED", "error": "Ve da bi thu hoi"})
        return resp(409, {
            "result": "ALREADY_CHECKED_IN",
            "error": "Ve da duoc su dung",
            "checkedInAt": old.get("checkedInAt", {}).get("N"),
            "gateId": old.get("gateId", {}).get("S"),
        })

    # 6. Tang bo dem so nguoi da check-in cua su kien
    item = out["Attributes"]
    events_table.update_item(
        Key={"eventId": item["eventId"]},
        UpdateExpression="ADD checkedInCount :one",
        ExpressionAttributeValues={":one": 1},
    )
    return resp(200, {"result": "OK", "ticketId": ticket_id, "fullName": item["fullName"], "gateId": gate})