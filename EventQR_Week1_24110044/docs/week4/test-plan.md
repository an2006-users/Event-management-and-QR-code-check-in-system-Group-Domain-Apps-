# Nhật ký kiểm thử thực tế – EventQR Week 4

## Môi trường và phạm vi

- AWS Academy Learner Lab, `us-east-1`; API `eventqr-api` (`b0y8may98a`).
- Load test chạy từ AWS CloudShell theo ảnh terminal.
- Final UI demo chạy local bằng Python 3.12.10 tại `http://127.0.0.1:8765/`.
- Không đưa email cá nhân, Bearer token, HMAC key hoặc QR payload vào tài liệu.

## Kiểm thử API và giao diện

| Thao tác | Dữ liệu/kịch bản | Kết quả thực tế | Minh chứng |
|---|---|---|---|
| `POST /register` lần đầu | Email test chưa đăng ký trong event | HTTP `201`; UI final demo hiển thị QR | [Response 201](../../evidence/week4/03-email-uniqueness/W4-03-register-success.jpg), [demo đăng ký](../../evidence/week4/09-final-demo/W4-09b-registration.jpg) |
| `POST /register` lặp | Gửi lại cùng email cho cùng event | HTTP `409`, `EMAIL_ALREADY_REGISTERED`; ảnh unit-test ghi 3 test PASS | [Response 409](../../evidence/week4/03-email-uniqueness/W4-04-register-duplicate-email.jpg), [unit tests](../../evidence/week4/03-email-uniqueness/W4-01-register-unit-tests.jpg) |
| `POST /checkin` | QR hợp lệ; thao tác một lần trên demo local | HTTP `200`, UI báo check-in thành công | [Functional test](../../evidence/week4/04-functional-testing/W4-02-checkin-success.jpg), [final demo](../../evidence/week4/09-final-demo/W4-09c-checkin.jpg) |
| `POST /checkin` lặp | Vé đã check-in | HTTP `409`, `ALREADY_CHECKED_IN` | [Duplicate check-in](../../evidence/week4/04-functional-testing/W4-03-duplicate-checkin.jpg) |
| Hai `POST /checkin` đồng thời | Hai request cùng vé test | Một HTTP `200`, một HTTP `409 ALREADY_CHECKED_IN` | [Kết quả đồng thời](../../evidence/week4/05-load-testing/W4-01-concurrent-checkin.jpg), [ticket state](../../evidence/week4/05-load-testing/W4-02-ticket-checked-in.jpg) |
| `GET /stats?eventId=...` | Tải stats trên UI cho event demo | API thành công; capacity 100, registered 1, checked-in 1, tỷ lệ 100% | [Stats demo](../../evidence/week4/09-final-demo/W4-09d-statistics.jpg) |
| `POST /tickets/{id}/revoke` | Revoke vé test trong final demo | HTTP `200`, `result: REVOKED` | [Revoke demo](../../evidence/week4/09-final-demo/W4-09e-revoke.jpg) |

## Kiểm thử Authorizer

- API Gateway: `eventqr-api`, `us-east-1`.
- Ảnh cấu hình cho thấy `EventQRAdminAuthorizer` (`CUSTOM`) trên `POST /events`, `POST /tickets/{id}/revoke`, `GET /stats`.
- `GET /stats`: thiếu token `401`; token hợp lệ `200`.
- `POST /events`: request thiếu trường `400 MISSING_FIELDS`.
- Revoke Ticket ID không tồn tại: `404 NOT_FOUND`.
- Chưa có bằng chứng test token sai/hết hạn trên cả ba route; không đánh dấu các trường hợp đó PASS.

Evidence: [route configuration](../../evidence/week4/02-admin-authentication/W4-01-api-admin-auth-current.jpg), [auth response](../../evidence/week4/02-admin-authentication/W4-02-admin-auth-test.jpg), [protected routes](../../evidence/week4/02-admin-authentication/W4-03-admin-auth-protected-routes-test.jpg).

## Load test endpoint check-in

- Endpoint: `POST /checkin`.
- Dữ liệu: 500 requests, 5 workers; event test ID trong summary là `evf9d36a983e`.
- Thao tác được chụp trong CloudShell: `python3 run_test.py` tại thư mục `week4-loadtest`.
- `summary.json` và `results.csv` được ghi trong `~/week4-loadtest/`.
- Kết quả: 500 HTTP 200; 0 HTTP 409; 0 request lỗi; 7,62 giây; 65,64 requests/second; P50 63,35 ms; P95 83,95 ms.
- Đây là 500 requests với 5 workers, không phải 500 người dùng đồng thời.

Minh chứng: [CloudShell summary](../../evidence/week4/05-load-testing/W4-03-load-test-500.jpg), [`summary.json`](../../evidence/week4/05-load-testing/summary.json), [`results.csv`](../../evidence/week4/05-load-testing/results.csv). CSV có 500 dòng dữ liệu, tất cả status là 200.

## Diễn tập DynamoDB PITR

- Bảng nguồn: `eventqr-tickets`; ảnh xác nhận PITR bật.
- Thao tác: khôi phục sang bảng mới `eventqr-tickets-restore-w4`, không ghi đè bảng nguồn.
- Kết quả: bảng mới `ACTIVE`; thao tác scan trong evidence trả 27 items.
- Bảng restore được giữ lại; không xóa sau diễn tập.

Minh chứng: [PITR source](../../evidence/week4/06-dynamodb-pitr-restore/W4-01-pitr-enabled.jpg), [restore table](../../evidence/week4/06-dynamodb-pitr-restore/W4-02-restored-table.jpg), [scan: 27 items](../../evidence/week4/06-dynamodb-pitr-restore/W4-03-restored-data.jpg).

## Kiểm tra cấu hình chi phí

- Đối chiếu sáu ảnh AWS Pricing Calculator và ảnh Cost Explorer.
- Kiểm tra bốn DynamoDB table ở `PAY_PER_REQUEST`, bảy Lambda log groups EventQR có retention 14 ngày và tám alarms được giữ.
- Giá và cấu hình chi tiết được ghi một lần tại [cost-analysis.md](./cost-analysis.md); inventory đầy đủ ở [resource-cleanup.md](./resource-cleanup.md).
