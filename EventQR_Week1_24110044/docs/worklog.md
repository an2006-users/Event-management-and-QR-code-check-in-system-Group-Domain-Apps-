# Nhật ký công việc cá nhân EventQR - Week 1

## Nhật ký công việc

| STT | Ngày thực hiện | Thành viên | Công việc | Kết quả | Thời gian | Trạng thái |
|---:|---|---|---|---|---|---|
| 1 | 10-12-2026 | Vạn Thành Phát | Chuẩn bị tài khoản AWS Academy VocLabs, môi trường AWS và xác định Region `us-east-1`. | Đã ghi nhận môi trường AWS Academy VocLabs và truy cập AWS Console/CloudShell. Không lưu Account ID, ARN hoặc thông tin xác thực trong worklog. | 1 giờ | Hoàn thành |
| 2 | 10-12-2026 | Vạn Thành Phát | Tạo và cấu hình Amazon S3: bảo mật bucket, mã hóa, Tags, upload/download và Presigned URL. | Bucket được cấu hình theo ghi chú evidence; Block all public access bật, Object Ownership là Bucket owner enforced, ACL disabled và mã hóa SSE-S3. Đã thử upload/download file mẫu và Presigned URL. Tags S3 đã được bổ sung theo thông tin cập nhật; chưa lưu QR Code từ ứng dụng. | 1 giờ | Hoàn thành |
| 3 | 10-12-2026 | Vạn Thành Phát | Tạo ba bảng Amazon DynamoDB: `eventqr-events`, `eventqr-tickets`, `eventqr-blocklist`; cấu hình khóa chính, GSI, TTL, PITR và Tags. | Đã ghi nhận `eventqr-events` với PK `eventId`, `eventqr-tickets` với PK `ticketId` và GSI `eventId-index`, cùng `eventqr-blocklist` với PK `ticketId` và TTL `expiresAt`. PITR được ghi nhận bật cho bảng Tickets; Tags đã bổ sung cho cả ba bảng theo thông tin cập nhật. Các item kiểm thử và truy vấn cơ bản đã được ghi nhận, nhưng chưa có code ứng dụng. | 1 giờ | Hoàn thành |
| 4 | 10-12-2026 | Vạn Thành Phát | Tạo Amazon SNS Topic `eventqr-ticket-notify`, cấu hình Email Subscription, xác nhận subscription và thử gửi email; ghi nhận Tags. | Email Subscription có trạng thái `Confirmed`; đã thử Publish thông báo thủ công và ghi nhận email thử nghiệm được nhận. Tags SNS đã được bổ sung theo thông tin cập nhật. Việc gửi email chỉ là kiểm thử thủ công, chưa tích hợp AWS Lambda. | 1 giờ 30 phút | Hoàn thành |
| 5 | 10-12-2026 | Vạn Thành Phát | Tạo Secret `eventqr/hmac-key`, kiểm tra truy xuất bằng AWS Console và trạng thái Automatic Rotation. | Secret được ghi nhận tồn tại; truy xuất bằng Console đã được kiểm tra và Automatic Rotation đang `Disabled`. Không ghi Secret Value, mật khẩu hoặc credentials trong worklog. Chưa có bằng chứng Lambda đọc Secret hoặc ký/xác minh HMAC. | 1 giờ | Hoàn thành |
| 6 | 10-12-2026 | Vạn Thành Phát | Tạo AWS Lambda `eventqr-hello-fn` bằng Python 3.12 và kiểm thử function. | Lambda test ghi nhận thực thi thành công và trả dữ liệu mẫu. Đây là function kiểm tra kết nối, chưa phải logic nghiệp vụ EventQR. | 1 giờ | Hoàn thành |
| 7 | 10-12-2026 | Vạn Thành Phát | Tạo Amazon API Gateway HTTP API `eventqr-http-api`, cấu hình route `GET /hello` và kiểm tra phản hồi. | Đã ghi nhận HTTP API, route `GET /hello`, stage `$default` và phản hồi HTTP 200. Đây là kiểm thử kết nối API Gateway–Lambda, không phải API nghiệp vụ hoàn chỉnh. | 1 giờ | Hoàn thành |
| 8 | 10-12-2026 | Vạn Thành Phát | Kiểm thử độc lập DynamoDB, S3, SNS, Secrets Manager, Lambda, API Gateway và CloudWatch; lưu bằng chứng theo thư mục evidence. | Đã ghi nhận truy vấn DynamoDB, upload/download S3, Presigned URL, Publish SNS, truy xuất Secret bằng Console, Lambda test, API HTTP 200 và CloudWatch log. Các kiểm thử là độc lập hoặc ở mức kết nối cơ bản; chưa kiểm thử luồng ứng dụng đầu-cuối. | 1 giờ 30 phút | Hoàn thành |
| 9 | Chưa xác định | Chưa xác định | Nghiệp vụ EventQR như quản lý sự kiện, phát hành vé, tạo QR/HMAC và check-in vẫn chưa triển khai. | Chưa có source code hoặc bằng chứng tích hợp cho đăng ký sự kiện, phát hành vé, ký/xác minh HMAC, chống check-in trùng và thống kê. | Chưa ghi nhận | Chưa thực hiện |

## Sử dụng công cụ AI hỗ trợ thực hiện dự án

- Công cụ AI sử dụng: ChatGPT.
- Mục đích: Tư vấn, hỗ trợ tìm hiểu và hướng dẫn cấu hình các dịch vụ AWS trong quá trình thực hiện dự án EventQR.
- Nội dung hỗ trợ:
  + Giải thích chức năng và cách sử dụng các dịch vụ AWS.
  + Hướng dẫn cấu hình S3, DynamoDB, SNS, Secrets Manager, Lambda, API Gateway và CloudWatch.
  + Tư vấn các thiết lập phù hợp với yêu cầu dự án.
  + Hướng dẫn kiểm tra kết quả cấu hình và thu thập bằng chứng.
  + Hỗ trợ phân tích và xử lý các vấn đề phát sinh.

ChatGPT được sử dụng như công cụ hỗ trợ tư vấn và hướng dẫn trong quá trình thực hiện Week 1. Em trực tiếp thao tác cấu hình, kiểm tra kết quả và thu thập bằng chứng trên môi trường AWS.

## Tổng kết công việc cá nhân – Week 1

### Kết quả đạt được

Các kết quả cá nhân đã ghi nhận gồm thiết lập môi trường AWS Academy VocLabs, cấu hình các tài nguyên nền tảng và kiểm thử độc lập từng dịch vụ. Cụ thể:

- Chuẩn bị môi trường AWS Academy VocLabs và xác định Region `us-east-1`.
- Thiết lập Amazon S3, DynamoDB, SNS, Secrets Manager, Lambda và API Gateway theo phạm vi từng dịch vụ.
- Cấu hình bảo mật S3, mã hóa, Tags và các tính năng phục vụ ghi nhận ban đầu.
- Thực hiện kiểm tra cơ bản trên DynamoDB, S3, SNS, Secrets Manager, Lambda, API Gateway và CloudWatch.
- Lưu ảnh bằng chứng theo từng thư mục trong `evidence/`.
- Kiểm tra API Gateway kết nối Lambda qua endpoint `GET /hello` và ghi nhận phản hồi HTTP 200.
- Theo dõi CloudWatch Logs để ghi nhận kết quả thực thi Lambda Hello.
- Chuẩn bị tài liệu và bằng chứng phục vụ báo cáo Week 1.

Nhóm kết quả đã hoàn thành là thiết lập môi trường, cấu hình dịch vụ AWS và kiểm thử độc lập. Chưa có source code nghiệp vụ, chưa tích hợp các dịch vụ thành luồng EventQR hoàn chỉnh.

### Công việc cần tiếp tục

- Phát triển nghiệp vụ quản lý sự kiện.
- Xây dựng chức năng phát hành vé và tạo QR.
- Tích hợp HMAC và AWS Secrets Manager.
- Xây dựng quy trình check-in và chống check-in trùng.
- Tích hợp Lambda với DynamoDB, S3 và SNS.
- Tiếp tục kiểm tra bảo mật, giám sát và phục hồi dữ liệu trong các tuần tiếp theo.

## Tổng thời gian cá nhân

| Thành viên | Tổng thời gian |
|---|---|
| Vạn Thành Phát | 9 giờ |

- Tổng thời gian được tính từ các mục 1–8; mục 9 đang nghiên cứu thực hiện nên không tính vào tổng.
