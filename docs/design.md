# Thiết kế hệ thống

## Sơ đồ

![Kiến trúc](architecture.png)

File gốc: `architecture.drawio` (mở bằng app.diagrams.net).

![Luồng đăng ký](Sequence_DangKy.png)

![Luồng check-in](Sequence_CheckIn.png)

Mã nguồn PlantUML: `Sequence_DangKy.puml`, `Sequence_CheckIn.puml` (sinh ảnh bằng `tools/sequence_eventqr.py`).

## Quyết định thiết kế

| Quyết định | Lựa chọn | Lý do |
|---|---|---|
| Kiểu kiến trúc | Serverless | Không quản lý máy chủ, tự mở rộng khi nhiều cổng quét cùng lúc |
| Loại API | HTTP API | Rẻ, độ trễ thấp hơn REST API; đủ cho Lambda proxy và CORS |
| Lambda trong VPC | Không | Chỉ gọi dịch vụ managed; tránh NAT Gateway và cold start thêm |
| Chế độ DynamoDB | On-demand | Lưu lượng dồn vào giờ mở cổng |
| Chống check-in trùng | UpdateItem + ConditionExpression | Nguyên tử ở phía DynamoDB |
| Email vé | SNS, subscription đã xác nhận | Giới hạn của SNS email |
| Link ảnh QR | `GET /tickets/{id}/qr` cấp presigned URL mới | URL ký bằng credential tạm hết hạn cùng credential |
| Khóa HMAC | Secrets Manager, gắn `kid` | Xoay khóa mà vé cũ vẫn hợp lệ |

## Data model

| Bảng | Khóa | Thuộc tính chính |
|---|---|---|
| `eventqr-events` | PK `eventId` | name, startAt, venue, capacity, registeredCount, checkedInCount |
| `eventqr-tickets` | PK `ticketId`, GSI `eventId-index` | eventId, email, fullName, status (ISSUED / CHECKED_IN / REVOKED), kid, issuedAt, expiresAt, checkedInAt, gateId |
| `eventqr-blocklist` | PK `ticketId` | reason, revokedAt, revokedBy, expiresAt (TTL) |

Ghi có điều kiện khi check-in:

```
UpdateExpression:    SET #s = :in, checkedInAt = :now, gateId = :gate
ConditionExpression: #s = :issued AND attribute_not_exists(checkedInAt)
```

Sai điều kiện → `ConditionalCheckFailedException` → API trả `409`.

## API

| Method + route | Request | Thành công | Lỗi |
|---|---|---|---|
| `POST /events` | name, startAt, venue, capacity | 201, eventId | 400 |
| `POST /register` | eventId, email, fullName | 201, ticketId | 400; 404; 409 hết chỗ |
| `GET /tickets/{id}/qr` | — | 302 tới presigned URL | 404 |
| `POST /checkin` | qrPayload, gateId | 200, tên người tham dự | 401 sai chữ ký; 410 hết hạn; 403 đã thu hồi; 409 đã check-in |
| `POST /tickets/{id}/revoke` | reason | 200 | 404 |
| `GET /stats?eventId=` | — | 200, registered, checkedIn, tỉ lệ | 404 |

## Định dạng mã QR

```
payload = ticketId.eventId.exp.kid
sig     = base64url( HMAC-SHA256( key[kid], payload ) )
QR      = payload.sig
```

Xác minh: đọc `kid` → lấy khóa tương ứng → tính lại chữ ký → so sánh bằng `hmac.compare_digest`. QR không chứa email/họ tên.
