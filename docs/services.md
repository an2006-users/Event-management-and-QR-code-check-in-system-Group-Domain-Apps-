# Tìm hiểu dịch vụ (tuần 1)

Nội dung chi tiết nằm ở mục 1 của [báo cáo tuần 1](Bao_cao_cuoi_ki_tuan_1.pdf). Bảng dưới tóm tắt vai trò của từng dịch vụ và nguồn học.

| Dịch vụ | Vai trò trong EventQR | Nguồn |
|---|---|---|
| AWS Lambda | Chạy logic: register, generate-qr, checkin, stats, rotate-key | ACF Module 6, Section 5: Introduction to AWS Lambda; Lambda Developer Guide |
| Amazon API Gateway (HTTP API) | Cửa ngõ HTTPS cho trang đăng ký và trang check-in | ACF không có bài riêng; API Gateway Developer Guide – "Choose between REST APIs and HTTP APIs" |
| Amazon DynamoDB | Lưu sự kiện, vé, danh sách thu hồi; ghi có điều kiện chống check-in trùng; TTL; PITR | ACF Module 8, Section 2: Amazon DynamoDB; DynamoDB Developer Guide |
| Amazon S3 | Lưu ảnh QR (private, SSE-S3), cấp presigned URL | ACF Module 7, Section 2: Amazon S3; S3 User Guide |
| Amazon SNS | Gửi email link vé; kênh cảnh báo của CloudWatch | ACF không có bài riêng; SNS Developer Guide |
| AWS Secrets Manager | Lưu khóa HMAC theo phiên bản (kid), xoay khóa | ACF không có bài riêng; Secrets Manager User Guide |
| Amazon CloudWatch | Log, metric, alarm, dashboard (tuần 3) | ACF Module 10, Section 2: Amazon CloudWatch |
| IAM (LabRole) | Execution role cho mọi Lambda; giới hạn của Learner Lab | ACF Module 4, Section 2: AWS IAM; Readme của Learner Lab |
