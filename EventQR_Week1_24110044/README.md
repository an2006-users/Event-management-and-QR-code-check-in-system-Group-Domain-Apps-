# EventQR

EventQR là dự án môn Cloud Computing hướng tới quản lý sự kiện, phát hành vé điện tử và check-in bằng QR Code. Kiến trúc mục tiêu sử dụng Amazon API Gateway, AWS Lambda, Amazon DynamoDB, Amazon S3, Amazon SNS và AWS Secrets Manager.

## Trạng thái Week 1

Project có ghi nhận môi trường AWS Academy VocLabs tại Region `us-east-1`, Default VPC do AWS cung cấp và LabRole. Các notes và ảnh evidence ghi nhận việc cấu hình các dịch vụ AWS cơ bản, một số thao tác truy vấn/lưu trữ thử nghiệm, email SNS gửi thủ công và route kiểm tra `GET /hello`.

Đây là snapshot theo tài liệu và ảnh evidence Week 1. Sơ đồ kiến trúc được lưu tại `architecture.jpg`; thiết kế nền tảng Week 1 được mô tả trong `docs/design.md`.

**Lưu ý phạm vi:** phần mô tả trên là snapshot Week 1. Ở thời điểm Week 1, source nghiệp vụ chưa có; nội dung này không mô tả trạng thái Week 2 hiện tại của workspace.

## Trạng thái Week 2

Week 2 đã hoàn thành các luồng nghiệp vụ cốt lõi trên AWS Academy Learner Lab tại `us-east-1`: tạo event, đăng ký vé, tạo QR có HMAC, lưu QR trên S3, gửi email SNS, check-in có chống trùng và thống kê. Các Lambda, API routes, mã nguồn, script triển khai và ảnh kết quả được lưu trong workspace.

Kết quả được ghi nhận gồm `POST /events` và `POST /register` HTTP 201; QR/S3 và email SNS thành công; hai request check-in đồng thời lần lượt HTTP 200/409; `GET /stats` HTTP 200. Event ID `eve00f46839a`, Ticket ID `tk0088151e0d3f4734`, API `https://b0y8may98a.execute-api.us-east-1.amazonaws.com`. Báo cáo, thiết kế và đánh giá rủi ro chi tiết nằm trong `docs/week2/`; ảnh minh chứng nằm trong `evidence/week2/`.

## Trạng thái Week 3

Week 3 bổ sung giám sát CloudWatch, Dashboard `EventQR-Week3`, log retention, thu hồi vé, xoay khóa HMAC, kiểm thử giao diện GitHub Pages và xác minh cuối AWS Academy Learner Lab. Tại lần xác minh ngày 24/12/2026, 6 Lambda có Python 3.12, State `Active` và LastUpdateStatus `Successful`; cả 8 alarms Errors/Throttles ở trạng thái `OK`.

Tổng hợp smoke test được cung cấp là 18/18 PASS, 0 FAIL. Bản ghi chi tiết phân biệt kết quả đó với ảnh/source hiện có; xem [báo cáo Week 3](docs/week3/report-week3.md). Tài liệu kỹ thuật, threat model, risk register và worklog nằm trong `docs/week3/`; evidence cuối AWS tại `evidence/week3/09-final-verification/`.

## Dịch vụ nền tảng Week 1

- Các mục dưới đây mô tả tài nguyên nền tảng đã chuẩn bị ở Week 1; các luồng nghiệp vụ tích hợp được thực hiện ở Week 2.
- **Amazon DynamoDB:** `eventqr-events`, `eventqr-tickets`, `eventqr-blocklist`; có ghi nhận GSI, TTL, PITR và Tags.
- **Amazon S3:** bucket dự án, cấu hình bảo mật, Tags; đã thử upload/download tệp mẫu và Presigned URL.
- **Amazon SNS:** Topic `eventqr-ticket-notify`, Email Subscription `Confirmed`, thử Publish thủ công và nhận email.
- **AWS Secrets Manager:** Secret `eventqr/hmac-key`; Automatic Rotation đang `Disabled`.
- **AWS Lambda / API Gateway:** `eventqr-hello-fn` (Python 3.12), HTTP API `eventqr-http-api`, route `GET /hello`.
- **Amazon CloudWatch:** có ghi nhận Log Group và Log Stream; ảnh evidence thể hiện retention `Never expire`.

Các kiểm thử độc lập ở Week 1 là bước chuẩn bị nền tảng; luồng nghiệp vụ đầu-cuối Week 2 đã được thực hiện và ghi kết quả riêng trong báo cáo.

## Cấu trúc thư mục

- `docs/`: tài liệu Week 1 tại thư mục gốc; tài liệu Week 2 trong `docs/week2/`.
- `evidence/`: ảnh minh chứng được phân nhóm theo dịch vụ và kiểm thử.
- `notes/`: ghi chép thực hiện dịch vụ AWS; notes Week 2 nằm trong `notes/week2/`.
- `infra/`: có `week1_setup.sh`, `week1_teardown.sh`, `week2_deploy.sh`, `week2_teardown.sh`.
- `lambdas/`: source Lambda Week 2.
- `scripts/loadtest/`: script kiểm thử đồng thời; không tự assert PASS/FAIL.

## Tài liệu

- [Thiết kế kỹ thuật](docs/design.md)
- [Báo cáo Week 1](docs/report-week1.md)
- [Nhật ký công việc](docs/worklog.md)
- [Sổ đăng ký rủi ro](docs/risk.md)
- [Sơ đồ kiến trúc](architecture.jpg)
- [Thiết kế Week 2](docs/week2/design.md)
- [Báo cáo Week 2](docs/week2/report-week2.md)
- [Worklog Week 2](docs/week2/worklog.md)
- [Risk register Week 2](docs/week2/risk.md)
- [Thiết kế Week 3](docs/week3/design.md)
- [Báo cáo Week 3](docs/week3/report-week3.md)
- [Risk register Week 3](docs/week3/risk.md)
- [Threat Model Week 3](docs/week3/threat-model.md)
- [Worklog Week 3](docs/week3/worklog.md)




