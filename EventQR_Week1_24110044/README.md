# EventQR

EventQR là dự án môn Cloud Computing hướng tới quản lý sự kiện, phát hành vé điện tử và check-in bằng QR Code. Kiến trúc mục tiêu sử dụng Amazon API Gateway, AWS Lambda, Amazon DynamoDB, Amazon S3, Amazon SNS và AWS Secrets Manager.

## Trạng thái Week 1

Project có ghi nhận môi trường AWS Academy VocLabs tại Region `us-east-1`, Default VPC do AWS cung cấp và LabRole. Các notes và ảnh evidence ghi nhận việc cấu hình các dịch vụ AWS cơ bản, một số thao tác truy vấn/lưu trữ thử nghiệm, email SNS gửi thủ công và route kiểm tra `GET /hello`.

Đây là kết quả theo tài liệu và ảnh chụp tại thời điểm thực hiện, không phải xác minh trực tiếp trạng thái AWS hiện tại. Quyền IAM chưa được xác minh đầy đủ. Worklog chưa ghi số giờ thực tế; sơ đồ mục tiêu đã được cập nhật trong `docs/architecture.drawio` và `docs/design.md`.

**Ứng dụng EventQR chưa hoàn chỉnh và project hiện chưa có source code nghiệp vụ.** Đăng ký sự kiện, phát hành vé, tạo/ký QR bằng HMAC, check-in và thống kê chưa được chứng minh là đã triển khai. `GET /hello` chỉ kiểm tra kết nối API Gateway với Lambda.

## Dịch vụ được ghi nhận

- **Amazon DynamoDB:** `eventqr-events`, `eventqr-tickets`, `eventqr-blocklist`; có ghi nhận GSI, TTL, PITR và Tags.
- **Amazon S3:** bucket dự án, cấu hình bảo mật, Tags; đã thử upload/download tệp mẫu và Presigned URL.
- **Amazon SNS:** Topic `eventqr-ticket-notify`, Email Subscription `Confirmed`, thử Publish thủ công và nhận email.
- **AWS Secrets Manager:** Secret `eventqr/hmac-key`; Automatic Rotation đang `Disabled`.
- **AWS Lambda / API Gateway:** `eventqr-hello-fn` (Python 3.12), HTTP API `eventqr-http-api`, route `GET /hello`.
- **Amazon CloudWatch:** có ghi nhận Log Group và Log Stream; ảnh evidence thể hiện retention `Never expire`.

Các kiểm thử trên dịch vụ riêng lẻ không đồng nghĩa hệ thống nghiệp vụ đã tích hợp đầu-cuối.

## Cấu trúc thư mục

- `docs/`: thiết kế, báo cáo Week 1, worklog, sổ đăng ký rủi ro và sơ đồ kiến trúc.
- `evidence/`: ảnh minh chứng được phân nhóm theo dịch vụ và kiểm thử.
- `notes/`: ghi chép thực hiện dịch vụ AWS.
- `infra/`: hiện chưa có cấu hình hạ tầng.

## Tài liệu

- [Thiết kế kỹ thuật](docs/design.md)
- [Báo cáo Week 1](docs/report-week1.md)
- [Nhật ký công việc](docs/worklog.md)
- [Sổ đăng ký rủi ro](docs/risk.md)
- [Sơ đồ kiến trúc Draw.io](docs/architecture.drawio)




