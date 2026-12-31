# Báo cáo kết quả kỹ thuật EventQR – Week 4

## Môi trường kiểm tra

- Ngày ghi nhận: 31/12/2026.
- AWS Academy Learner Lab, region `us-east-1`.
- API Gateway HTTP API: `eventqr-api`, ID `b0y8may98a`.
- Local demo: Python 3.12.10, `http://127.0.0.1:8765/`.

## Thực hiện và kết quả

| Hạng mục | Thao tác/cấu hình đã kiểm tra | Kết quả | Minh chứng chi tiết |
|---|---|---|---|
| Admin Authentication | Kiểm tra Authorizer trên `POST /events`, `POST /tickets/{id}/revoke`, `GET /stats`; gửi các request test có/không token và dữ liệu thiếu | Cả ba route có `EventQRAdminAuthorizer` (`CUSTOM`); stats thiếu token `401`, có token hợp lệ `200`; event thiếu trường `400 MISSING_FIELDS`; revoke ID không tồn tại `404 NOT_FOUND` | [Test plan](./test-plan.md), [ảnh cấu hình](../../evidence/week4/02-admin-authentication/W4-01-api-admin-auth-current.jpg) |
| Email Uniqueness | Gửi cùng email hai lần trong cùng event; chạy unit tests register | Lần đầu `201`; lần hai `409 EMAIL_ALREADY_REGISTERED`; 3 unit tests PASS | [Test plan](./test-plan.md), [evidence](../../evidence/week4/03-email-uniqueness/) |
| Check-in đồng thời | Gửi hai yêu cầu check-in cho cùng vé test | Một `200`, một `409 ALREADY_CHECKED_IN` | [Ảnh concurrency](../../evidence/week4/05-load-testing/W4-01-concurrent-checkin.jpg) |
| Load test | AWS CloudShell chạy `python3 run_test.py`; 500 requests, 5 workers | 500 HTTP 200; 0 HTTP 409; 0 lỗi; 7,62 giây; 65,64 req/s; P50 63,35 ms; P95 83,95 ms | [`summary.json`](../../evidence/week4/05-load-testing/summary.json), [`results.csv`](../../evidence/week4/05-load-testing/results.csv), [ảnh summary](../../evidence/week4/05-load-testing/W4-03-load-test-500.jpg) |
| PITR/restore | Khôi phục `eventqr-tickets` sang `eventqr-tickets-restore-w4`; xem trạng thái và scan dữ liệu | Bảng restore `ACTIVE`; scan evidence có 27 items; bảng nguồn được giữ | [PITR evidence](../../evidence/week4/06-dynamodb-pitr-restore/) |
| Chi phí | Đối chiếu sáu ảnh Pricing Calculator và Cost Explorer; rà soát các cấu hình | Calculator ~USD 1.20/tháng; MTD ~USD 1.24 cấp account; 4 bảng `PAY_PER_REQUEST`; log retention 14 ngày trên 7 Lambda groups | [Cost analysis](./cost-analysis.md) |
| Resource inventory | Kiểm kê DynamoDB, CloudWatch, S3, Lambda, API Gateway, SNS, Secrets Manager | 8 alarms giữ; S3 có 26 objects/~13,9 KiB; giữ API phụ `eventqr-http-api` và Lambda `eventqr-hello-fn`; không xóa tài nguyên | [Inventory và cleanup](./resource-cleanup.md) |
| Final demo | Chạy UI local và thao tác đăng ký/QR, check-in, stats, revoke | 5 ảnh; check-in `200`; stats capacity 100/registered 1/checked-in 1/rate 100%; revoke `200 REVOKED` | [Demo record và ảnh](./demo-script.md) |

Load test dùng 5 workers, không phải 500 người dùng đồng thời. Cost Explorer MTD là số liệu cấp account; không quy toàn bộ cho EventQR. Không có phép đo số tiền tiết kiệm trước/sau.

## Người thực hiện và công cụ hỗ trợ

Người thực hiện trực tiếp thao tác AWS Console, CloudShell và PowerShell; kiểm tra/cấu hình tài nguyên; chạy test; khôi phục và xác minh bảng; xem chi phí/inventory; chạy local server và chụp ảnh. ChatGPT hỗ trợ hướng dẫn, phân tích, đối chiếu và soạn thảo, không trực tiếp thao tác AWS hoặc chạy test thay người thực hiện. Phân bổ thời gian và disclosure đầy đủ: [worklog.md](./worklog.md).
