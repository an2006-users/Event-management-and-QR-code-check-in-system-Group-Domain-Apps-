# Cấu hình EventQR đã kiểm tra – Week 4

## 1. Môi trường và tài nguyên

- AWS Academy Learner Lab, region `us-east-1`.
- API Gateway HTTP API: `eventqr-api`, API ID `b0y8may98a`.
- Giao diện demo local: Python 3.12.10, `http://127.0.0.1:8765/`.
- Trong Week 4, các thao tác AWS được đối chiếu qua AWS Console/CloudShell; mã nguồn và tài nguyên không được thay đổi trong đợt hoàn thiện tài liệu này.
- Resource inventory và ảnh chi tiết: [resource-cleanup.md](./resource-cleanup.md).

## 2. Cấu hình route quản trị và kết quả kiểm thử

Ảnh API Gateway ghi nhận `EventQRAdminAuthorizer` (`CUSTOM`) trên ba route:

| Method và route | Cấu hình/kết quả đã kiểm tra | Minh chứng |
|---|---|---|
| `POST /events` | Authorizer được gắn; request có token nhưng thiếu trường trả `400 MISSING_FIELDS` | [Route config](../../evidence/week4/02-admin-authentication/W4-01-api-admin-auth-current.jpg), [protected routes test](../../evidence/week4/02-admin-authentication/W4-03-admin-auth-protected-routes-test.jpg) |
| `POST /tickets/{id}/revoke` | Authorizer được gắn; ID không tồn tại trả `404 NOT_FOUND`; final demo vé test trả `200 REVOKED` | [Protected routes test](../../evidence/week4/02-admin-authentication/W4-03-admin-auth-protected-routes-test.jpg), [demo revoke](../../evidence/week4/09-final-demo/W4-09e-revoke.jpg) |
| `GET /stats` | Authorizer được gắn; thiếu token trả `401`, token hợp lệ trả `200` | [Auth test](../../evidence/week4/02-admin-authentication/W4-02-admin-auth-test.jpg) |

Các response trên không chứng minh đã kiểm thử đầy đủ token sai/hết hạn trên cả ba route. Không ghi giá trị token vào tài liệu.

## 3. Cấu hình và hành vi register được đối chiếu

- Source được đọc: [`lambdas/register/lambda_function.py`](../../lambdas/register/lambda_function.py).
- Luồng kiểm thử: gửi `POST /register` lần đầu với email test trong event; gửi lại cùng email trong event đó.
- Kết quả: lần đầu `201`; lần lặp `409 EMAIL_ALREADY_REGISTERED`; ảnh unit-test ghi nhận 3 test PASS.
- Mã nguồn dùng transaction/conditional write cho uniqueness marker, ticket và event counter. Đây là mô tả source; kết quả deploy được xác nhận riêng bằng HTTP/evidence.
- Chi tiết test: [test-plan.md](./test-plan.md); ảnh [HTTP 201](../../evidence/week4/03-email-uniqueness/W4-03-register-success.jpg), [HTTP 409](../../evidence/week4/03-email-uniqueness/W4-04-register-duplicate-email.jpg), [unit tests](../../evidence/week4/03-email-uniqueness/W4-01-register-unit-tests.jpg).

## 4. Luồng hệ thống đã được demo/kiểm tra

| Bước | Request hoặc dịch vụ | Kết quả được ghi nhận |
|---:|---|---|
| 1 | `POST /register` | API đăng ký trả thành công; giao diện hiển thị QR trong final demo |
| 2 | Generate QR, S3 và SNS | Các Lambda/S3/SNS có trong inventory; demo xác nhận QR hiển thị. Không có kiểm thử độc lập SNS trong bộ evidence Week 4 |
| 3 | `POST /checkin` | Check-in demo trả `200`; concurrency test riêng trả một `200` và một `409 ALREADY_CHECKED_IN` |
| 4 | `GET /stats?eventId=...` | Demo hiển thị capacity 100, registered 1, checked-in 1 và tỷ lệ 100% |
| 5 | `POST /tickets/{id}/revoke` | Vé test trong demo trả `200 REVOKED` |

Mã nguồn liên quan QR/check-in/revoke được để nguyên. Chi tiết request và kết quả kiểm thử nằm trong [test-plan.md](./test-plan.md) và [demo-script.md](./demo-script.md).

## 5. DynamoDB và vận hành đã xác minh

- Bốn bảng trong inventory: `eventqr-events`, `eventqr-tickets`, `eventqr-blocklist`, `eventqr-tickets-restore-w4`; cả bốn có billing mode `PAY_PER_REQUEST`.
- `eventqr-tickets` có ảnh PITR enabled; restore được tạo riêng thành `eventqr-tickets-restore-w4`, trạng thái `ACTIVE`, scan evidence trả 27 items.
- Bảng restore được giữ, không thay bảng nguồn.
- Chi tiết trạng thái và ảnh: [resource-cleanup.md](./resource-cleanup.md), [PITR evidence](../../evidence/week4/06-dynamodb-pitr-restore/).

## 6. Giới hạn được giữ nguyên trong kết luận

- Load profile là 500 requests với 5 workers, không phải 500 người dùng đồng thời.
- Pricing Calculator là estimate; Cost Explorer MTD là cấp tài khoản.
- Evidence là snapshot thời điểm thao tác, không đại diện cho trạng thái AWS hiện tại sau ngày chụp.
