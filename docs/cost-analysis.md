# Phân tích chi phí AWS – EventQR

Ngày 31/12/2026. Đơn giá: US East (N. Virginia), chưa trừ free tier.

Kết quả: chi phí biến đổi khoảng **0,02 USD cho một sự kiện 500 người** và **0,45 USD cho một sự kiện 10.000 người**. Chi phí cố định khoảng **2,50 USD mỗi tháng** (2 secret và 17 alarm). Khoản lớn nhất khi sự kiện đông là **email SNS** (khoảng 44% chi phí biến đổi).

## 1. Đơn giá sử dụng

| Dịch vụ | Đơn giá (us-east-1) | Free tier |
|---|---|---|
| API Gateway HTTP API | 1,00 USD / 1 triệu request (300 triệu đầu) | 1 triệu request/tháng trong 12 tháng |
| Lambda | 0,20 USD / 1 triệu request; 0,0000166667 USD / GB-giây (x86) | 1 triệu request và 400.000 GB-giây/tháng |
| DynamoDB on-demand | 0,625 USD / 1 triệu WRU; 0,125 USD / 1 triệu RRU; lưu trữ 0,25 USD/GB-tháng | 25 GB lưu trữ |
| DynamoDB PITR | 0,20 USD/GB-tháng; khôi phục 0,15 USD/GB | – |
| S3 Standard | 0,023 USD/GB-tháng; PUT 0,005 USD / 1.000; GET 0,0004 USD / 1.000 | – |
| SNS | 0,50 USD / 1 triệu request; email 2,00 USD / 100.000 | 1 triệu request, 1.000 email/tháng |
| Secrets Manager | 0,40 USD / secret / tháng; 0,05 USD / 10.000 API call | – |
| CloudWatch | Alarm 0,10 USD / alarm / tháng; dashboard 3,00 USD / tháng; log 0,50 USD/GB | 10 alarm, 3 dashboard, 5 GB log |

Nguồn: [Lambda](https://aws.amazon.com/lambda/pricing/), [API Gateway](https://aws.amazon.com/api-gateway/pricing/), [DynamoDB on-demand](https://aws.amazon.com/dynamodb/pricing/on-demand), [S3](https://aws.amazon.com/s3/pricing/), [SNS](https://aws.amazon.com/sns/faqs), [Secrets Manager](https://aws.amazon.com/secrets-manager/pricing/), [CloudWatch](https://aws.amazon.com/cloudwatch/pricing/).

## 2. Lượng sử dụng cho mỗi người tham dự

Ước tính theo luồng của hệ thống và kết quả load test ngày 31/12 ([docs/load-test.md](load-test.md)).

| Thành phần | Mỗi người | Giải thích |
|---|---|---|
| Request API | 4,2 | Đăng ký 1; mở link ảnh QR 2 (email + quét lại); check-in 1,2 (có quét lại) |
| Lượt chạy Lambda | 5,2 | 4,2 lượt theo API + 1 lượt `generate-qr` chạy nền |
| GB-giây Lambda | 0,325 | 5,2 lượt × 256 MB × 0,25 giây trung bình (load test: check-in lớn nhất 371 ms, đa số khoảng 120 ms) |
| WRU DynamoDB | 8 | Giao dịch đăng ký 2 bản ghi × 2 WRU = 4; ghi vé 1; ghi mã QR 1; check-in cập nhật vé và bộ đếm 2 |
| RRU DynamoDB | 5 | Đọc sự kiện, đọc vé khi tạo QR và mở link, đọc Blocklist khi check-in |
| S3 | 1 PUT, 2 GET | Một ảnh QR khoảng 1 KB; lưu trữ không đáng kể |
| SNS | 1 request, 1 email | Một email gửi link vé |
| Log CloudWatch | khoảng 5 KB | Khoảng 1 KB log mỗi lượt Lambda |

## 3. Chi phí một sự kiện

| Khoản | 500 người | 10.000 người |
|---|---:|---:|
| API Gateway | 0,0021 | 0,0420 |
| Lambda (request + thời gian chạy) | 0,0032 | 0,0646 |
| DynamoDB (ghi + đọc) | 0,0028 | 0,0563 |
| S3 (PUT + GET) | 0,0029 | 0,0580 |
| SNS (request + email) | 0,0103 | 0,2050 |
| Log CloudWatch | 0,0012 | 0,0244 |
| **Tổng chi phí biến đổi (USD)** | **≈ 0,02** | **≈ 0,45** |

Nếu còn free tier (1 triệu request API, 1 triệu request Lambda, 1.000 email mỗi tháng), một sự kiện 500 người gần như **0 USD**.

## 4. Chi phí cố định mỗi tháng

| Khoản | Số lượng | USD/tháng |
|---|---|---:|
| Secrets Manager | 2 secret (`eventqr/hmac-key`, `eventqr/admin-key`) | 0,80 |
| CloudWatch alarm | 17 alarm (12 Lambda, 1 API 5xx, 3 DynamoDB, 1 SNS) | 1,70 (0,70 nếu trừ 10 alarm miễn phí) |
| CloudWatch dashboard | 1 dashboard `EventQR` | 0 (trong 3 dashboard miễn phí) |
| DynamoDB lưu trữ + PITR | Vài MB | ≈ 0 |
| **Tổng** | | **≈ 2,50** |

Chi phí thực tế đã dùng trên Learner Lab của tài khoản 9923-8242-0471, ghi nhận lúc 02:37 ngày 1/1/2027: **1,5 USD trên 50 USD** cho toàn bộ 4 tuần, kể cả các lần load test ([W4-07](../evidence/Week4/W4-07-chi-phi-thuc-te.png)).

## 5. Cách giảm chi phí

| Cách | Tác động |
|---|---|
| Chỉ gửi email khi người dùng yêu cầu, hoặc gửi link vé ngay trong trang đăng ký | Email là khoản lớn nhất ở quy mô 10.000 người |
| Bớt alarm Throttles cho các hàm ít dùng (`stats`, `revoke`, `rotate-key`) | 17 xuống 14 alarm, giảm 0,30 USD/tháng |
| Chuyển Lambda sang kiến trúc arm64 | Đơn giá GB-giây thấp hơn khoảng 20% |
| Đặt lưu log 7 ngày thay vì 14 ngày sau khi hệ thống ổn định | Giảm dung lượng log lưu trữ |
| Xóa ảnh QR trong S3 sau khi sự kiện kết thúc (S3 Lifecycle) | Không giữ dữ liệu không còn dùng |

## 6. Tài nguyên cần dọn sau khi chấm điểm

Chỉ dọn sau khi đã nộp và demo xong, mỗi người dọn trên tài khoản của mình.

| Tài nguyên | Tên | Ghi chú |
|---|---|---|
| Lambda | 6 hàm `eventqr-*` | Xóa trước API |
| HTTP API | `eventqr-api` | |
| DynamoDB | `eventqr-events`, `eventqr-tickets`, `eventqr-blocklist` | Xóa bảng thì mất luôn PITR |
| S3 | `eventqr-24110005-qr` | Phải xóa hết ảnh QR trước |
| SNS | `eventqr-ticket-notify` | |
| Secrets Manager | `eventqr/hmac-key`, `eventqr/admin-key` | Xóa có thời gian chờ 7–30 ngày (khôi phục được trong thời gian này); muốn xóa ngay dùng --force-delete-without-recovery |
| CloudWatch | 17 alarm, dashboard `EventQR`, log group `/aws/lambda/eventqr-*` | |

