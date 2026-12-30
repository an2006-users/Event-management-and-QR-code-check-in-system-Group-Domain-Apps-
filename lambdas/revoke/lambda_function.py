# Lambda revoke: POST /tickets/{id}/revoke {reason}.
# Thu hoi ve: doi trang thai ve sang REVOKED (chi khi ve dang ISSUED) va ghi vao bang Blocklist.
# 200 thu hoi thanh cong, 404 khong co ve, 409 ve da check-in hoac da bi thu hoi truoc do.

import time
from botocore.exceptions import ClientError
from eventqr_common import admin_denied, blocklist_table, parse_body, resp, tickets_table

BLOCKLIST_KEEP_AFTER_EXPIRY = 24 * 3600  # giu ban ghi Blocklist them 1 ngay sau khi ve het han


def lambda_handler(event, context):
     # Thu hoi ve chi danh cho ban to chuc
    denied = admin_denied(event)
    if denied:
        return denied
    ticket_id = (event.get("pathParameters") or {}).get("id", "")
    body = parse_body(event) or {}
    reason = (body.get("reason") or "khong ghi ly do").strip()[:200]
    now = int(time.time())

    # 1. Doi trang thai ve: chi ve dang ISSUED moi thu hoi duoc
    try:
        out = tickets_table.update_item(
            Key={"ticketId": ticket_id},
            UpdateExpression="SET #s = :revoked, revokedAt = :now, revokeReason = :reason",
            ConditionExpression="#s = :issued",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":revoked": "REVOKED", ":issued": "ISSUED", ":now": now, ":reason": reason},
            ReturnValues="ALL_NEW",
            ReturnValuesOnConditionCheckFailure="ALL_OLD",
        )
    except ClientError as e:
        if e.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
        old = e.response.get("Item")
        if not old:
            return resp(404, {"result": "NOT_FOUND", "error": "Khong co ve"})
        return resp(409, {"result": "NOT_REVOCABLE", "error": "Ve khong o trang thai ISSUED",
                          "status": old.get("status", {}).get("S")})

    item = out["Attributes"]

    # 2. Ghi Blocklist de ham checkin chan ngay (TTL tu xoa sau khi ve het han)
    blocklist_table.put_item(Item={
        "ticketId": ticket_id,
        "eventId": item["eventId"],
        "reason": reason,
        "revokedAt": now,
        "expiresAt": int(item["expiresAt"]) + BLOCKLIST_KEEP_AFTER_EXPIRY,
    })
    print("Da thu hoi ve", ticket_id, "ly do:", reason)
    return resp(200, {"result": "REVOKED", "ticketId": ticket_id, "reason": reason, "revokedAt": now})
