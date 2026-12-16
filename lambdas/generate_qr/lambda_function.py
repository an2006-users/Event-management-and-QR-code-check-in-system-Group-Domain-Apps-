"""Lambda generate-qr.

Hai cach goi:
1. Bat dong bo tu register: {"ticketId", "qrUrl", "eventName"} -> ky HMAC, tao anh QR, luu S3, gui SNS.
2. Qua API: GET /tickets/{id}/qr -> tao presigned URL moi va chuyen huong 302.
"""
import io
import os

import boto3
import qrcode
from qrcode.image.pure import PyPNGImage

from eventqr_common import current_key, resp, sign, tickets_table

BUCKET = os.environ["QR_BUCKET"]
TOPIC_ARN = os.environ["TOPIC_ARN"]
PRESIGN_SECONDS = int(os.environ.get("PRESIGN_SECONDS", "300"))

_s3 = boto3.client("s3")
_sns = boto3.client("sns")

# Tạo chuỗi ticketId.eventId.exp.kid.sig theo định dạng QR đã thiết kế ở tuần 1, ký bằng khóa hiện hành
def build_qr(ticket):
    kid, key = current_key()
    payload = f"{ticket['ticketId']}.{ticket['eventId']}.{int(ticket['expiresAt'])}.{kid}"
    return kid, f"{payload}.{sign(payload, key)}"


def generate(evt):
    ticket = tickets_table.get_item(Key={"ticketId": evt["ticketId"]}).get("Item")
    if not ticket:
        print("Khong tim thay ve", evt["ticketId"])
        return {"ok": False}

    kid, qr_text = build_qr(ticket)
    img = qrcode.make(qr_text, image_factory=PyPNGImage, box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf)
    key = f"qr/{ticket['eventId']}/{ticket['ticketId']}.png"
    _s3.put_object(Bucket=BUCKET, Key=key, Body=buf.getvalue(), ContentType="image/png")

    tickets_table.update_item(
        Key={"ticketId": ticket["ticketId"]},
        UpdateExpression="SET qrKey = :k, kid = :kid, qrPayload = :p",
        ExpressionAttributeValues={":k": key, ":kid": kid, ":p": qr_text},
    )

    # Gửi email chứa link /tickets/{id}/qr tới những email đã xác nhận trên topic
    _sns.publish(
        TopicArn=TOPIC_ARN,
        Subject="[EventQR] Ve tham du su kien",
        Message=(
            f"Xin chao {ticket['fullName']},\n\n"
            f"Ban da dang ky thanh cong su kien: {evt.get('eventName', ticket['eventId'])}\n"
            f"Ma ve: {ticket['ticketId']}\n"
            f"Mo link sau de xem ma QR (dua ma nay cho nhan vien tai cong):\n{evt['qrUrl']}\n"
        ),
    )
    print("Da tao QR", ticket["ticketId"], key)
    return {"ok": True, "qrKey": key}

# Mỗi lần mở link tạo presigned URL mới, vì URL ký bằng thông tin tạm của LabRole có thể hết hạn sớm
def get_qr(event):
    ticket_id = (event.get("pathParameters") or {}).get("id", "")
    ticket = tickets_table.get_item(Key={"ticketId": ticket_id}).get("Item")
    if not ticket:
        return resp(404, {"error": "Khong co ve"})
    if not ticket.get("qrKey"):
        return resp(404, {"error": "Anh QR dang duoc tao, thu lai sau vai giay"})
    url = _s3.generate_presigned_url(
        "get_object", Params={"Bucket": BUCKET, "Key": ticket["qrKey"]}, ExpiresIn=PRESIGN_SECONDS
    )
    return {"statusCode": 302, "headers": {"Location": url}, "body": ""}


def lambda_handler(event, context):
    if "routeKey" in event:          # goi qua HTTP API
        return get_qr(event)
    return generate(event)           # goi bat dong bo tu register