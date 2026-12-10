# Bằng chứng tuần 1

Tài khoản Learner Lab 9923-8242-0471, region us-east-1. Số hình khớp với báo cáo tuần 1.

| File | Nội dung |
|---|---|
| Hinh04-tai-khoan-cloudshell | `aws sts get-caller-identity`, region, thời gian |
| Hinh05-s3-ma-hoa-sse-s3 | Bucket eventqr-24110005-qr dùng mã hóa SSE-S3 |
| Hinh06-s3-chan-public | Bucket bật Block all public access |
| Hinh07-s3-tags | Tag của bucket |
| Hinh08-dynamodb-3-bang | Ba bảng DynamoDB (On-demand) |
| Hinh09-tickets-pitr | PITR của bảng eventqr-tickets |
| Hinh10-sns-confirmed | Subscription email ở trạng thái Confirmed |
| Hinh11-sns-email-test | Email thử nghiệm từ SNS |
| Hinh12-secret-tags | Secret eventqr/hmac-key và các tag (không hiện giá trị khóa) |
| Hinh13-lambda-labrole | Lambda eventqr-hello-fn dùng LabRole, trigger API Gateway |
| Hinh14-api-hello | Kết quả gọi HTTP API |
| Hinh15-kiem-tra-tag | `aws resourcegroupstaggingapi get-resources` |
| Hinh16-rotation-loi-quyen | Lỗi thiếu quyền khi bật rotation |
| Hinh17a–d | Kiểm thử presigned URL: tạo URL 120 giây, truy cập được, bị từ chối khi hết hạn, tệp gốc vẫn còn |
| Hinh18-chi-phi-cost-and-usage | Chi phí tháng 12 trên Console Home |

URL trong Hinh17a đã hết hạn; không ảnh nào chứa secret key hay giá trị khóa HMAC.
