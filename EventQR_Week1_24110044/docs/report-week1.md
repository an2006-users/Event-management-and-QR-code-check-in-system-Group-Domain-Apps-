# Báo cáo tiến độ EventQR – Week 1

## 1. Mục tiêu tuần 1

- Tìm hiểu các dịch vụ AWS phục vụ kiến trúc EventQR.
- Chuẩn bị môi trường AWS Academy VocLabs và ghi nhận Region sử dụng.
- Cấu hình các dịch vụ nền tảng cần thiết, áp dụng Tags và lưu bằng chứng.
- Thực hiện một số kiểm tra cơ bản để xác nhận thao tác dịch vụ.
- Thiết kế kiến trúc mục tiêu, phân biệt rõ với phần đã thực hiện.

## 2. Môi trường AWS

| Hạng mục | Ghi nhận |
|---|---|
| Môi trường | AWS Academy VocLabs |
| Region | `us-east-1` (US East – N. Virginia) |
| VPC | Default VPC do AWS cung cấp; không phải VPC riêng do nhóm thiết kế. |
| IAM | Có LabRole trong môi trường VocLabs. Bằng chứng hiện có không xác minh đầy đủ phạm vi quyền hoặc quyền của Lambda. |
| Cách xác minh | Chỉ dựa trên notes và ảnh chụp trong project; không thực hiện kiểm tra trực tiếp trên AWS Console trong báo cáo này. |

## 3. Các dịch vụ đã cấu hình

| Dịch vụ | Cấu hình được ghi nhận | Giới hạn |
|---|---|---|
| Amazon S3 | Bucket tại `us-east-1`; Block all public access bật; Object Ownership `Bucket owner enforced`; ACL disabled; SSE-S3; Tags đã bổ sung. | Upload/download và Presigned URL chỉ thử với file mẫu; chưa có bằng chứng ứng dụng lưu QR. |
| Amazon DynamoDB | `eventqr-events` (PK `eventId`), `eventqr-tickets` (PK `ticketId`, GSI `eventId-index` theo `eventId`), `eventqr-blocklist` (PK `ticketId`, TTL `expiresAt`); On-demand; PITR của Tickets ghi nhận bật 35 ngày; Tags đã bổ sung cho cả ba bảng. | Cấu hình dựa trên notes/evidence; chưa có tích hợp ứng dụng hoặc xử lý check-in trùng. |
| Amazon SNS | Topic `eventqr-ticket-notify`, Standard; Email Subscription `Confirmed`; Tags được ghi nhận đã có. | Publish thủ công; chưa tích hợp Lambda. |
| AWS Secrets Manager | Secret `eventqr/hmac-key`; dùng khóa mã hóa `aws/secretsmanager`; Automatic Rotation `Disabled`. | Chỉ truy xuất từ Console; chưa xác nhận Lambda đọc Secret hoặc sử dụng HMAC. |
| AWS Lambda | `eventqr-hello-fn`, Python 3.12. | Mới là function kiểm tra Hello, chưa có mã nghiệp vụ EventQR. |
| Amazon API Gateway | HTTP API `eventqr-http-api`, route `GET /hello`, stage `$default`. | Không có API nghiệp vụ được xác nhận. |
| Amazon CloudWatch | Có Log Group và Log Stream trong evidence; retention ghi nhận `Never expire`. | Chưa có bằng chứng alarm hoặc dashboard. |

## 4. Các thao tác kiểm thử đã thực hiện

Các kết quả sau là kiểm tra độc lập dựa trên ảnh evidence; chúng không chứng minh luồng EventQR đầu-cuối.

| Dịch vụ/thao tác | Kết quả ghi nhận | Phạm vi |
|---|---|---|
| DynamoDB Events | Truy vấn item thử nghiệm theo `eventId`. | Truy vấn cơ bản, không phải dữ liệu sự kiện thật. |
| DynamoDB Tickets | Truy vấn theo `ticketId` và qua GSI `eventId-index`. | Item thử nghiệm; chưa kiểm thử nghiệp vụ phát hành vé. |
| DynamoDB Blocklist/TTL | Truy vấn item thử nghiệm và kiểm tra TTL bật với `expiresAt`. | Không chứng minh TTL xóa item ngay khi hết hạn hoặc check-in bị từ chối. |
| DynamoDB PITR | Kiểm tra cấu hình PITR Tickets, ghi nhận thời gian khôi phục 35 ngày. | Chưa có bằng chứng thực hiện restore drill. |
| S3 upload/download | Upload, liệt kê và tải về file mẫu thành công. | Không phải QR Code được tạo bởi ứng dụng. |
| S3 Presigned URL | Thử truy cập khi URL còn hiệu lực, sau khi hết hạn và xác nhận object gốc vẫn còn. | Kiểm tra URL tạm thời cho file mẫu, không phải phát hành vé. |
| SNS email | Subscription `Confirmed`; Publish thủ công và email thử nghiệm đã nhận. | Không kiểm thử Lambda gửi email theo nghiệp vụ. |
| Secrets Manager | Truy xuất Secret từ AWS Console có kết quả. | Không kiểm thử Lambda retrieval, HMAC signing/verification hoặc Rotation. |
| Lambda/API Gateway | Lambda Hello chạy thành công; `GET /hello` trả HTTP 200; có CloudWatch log. | Chỉ kiểm tra kết nối API Gateway–Lambda và log. |

## 5. Bằng chứng đã thu thập

Ảnh được lưu theo nhóm trong `evidence/`. Một số bằng chứng tiêu biểu:

| Nhóm | Evidence tiêu biểu | Có thể xác nhận |
|---|---|---|
| AWS Account/VPC/IAM | `evidence/01-account/` | Môi trường/Region, Default VPC theo ghi nhận và sự hiện diện LabRole; không đủ để xác nhận đầy đủ quyền IAM. |
| S3 | `evidence/02-s3/`; `07-s3-upload-success.jpg`, `08-s3-object-listed.jpg`, `09-s3-download-verified.jpg`, `17-s3-presigned-url-created.jpg`, `18-s3-presigned-url-access.jpg`, `19-s3-presigned-url-expired.jpg`, `20-s3-original-file-retained.jpg` trong `evidence/07-testing/` | Cấu hình bucket, bảo mật, upload/download và Presigned URL file mẫu. |
| DynamoDB | `evidence/03-dynamodb/`; `01-dynamodb-test-create.jpg`, `02-dynamodb-test-query.jpg`, `03-dynamodb-ticket-query.jpg`, `04-dynamodb-gsi-query.jpg`, `05-blocklist-test-query.jpg`, `06-blocklist-ttl-enabled.jpg` trong `evidence/07-testing/` | Bảng, GSI, TTL, PITR và truy vấn cơ bản. Tags đã bổ sung theo notes/thông tin cập nhật; không yêu cầu chụp lại. |
| SNS | `evidence/04-sns/`; `10-sns-test-published.jpg`, `11-sns-test-email-received.jpg` trong `evidence/07-testing/` | Topic, subscription đã xác nhận và email thử nhận được. Publish thủ công; Tags được ghi nhận trong notes. |
| Secrets Manager | `evidence/05-secrets-manager/`; `22-secrets-manager-rotation-status.jpg` trong `evidence/07-testing/` | Secret được tạo và Rotation đang Disabled. Ảnh truy xuất giá trị không được liên kết vì có thể lộ Secret. |
| Lambda/API/CloudWatch | `evidence/06-lambda-api/`; `14-lambda-integration-test.jpg`, `15-api-gateway-http-response.jpg`, `16-cloudwatch-lambda-execution.jpg` trong `evidence/07-testing/` | Lambda Hello, API `GET /hello` và log thực thi. |

Không đưa ảnh có email cá nhân, thông tin định danh, Presigned URL hoặc Secret Value vào liên kết báo cáo. Cần rà soát/che các ảnh nhạy cảm trước khi chia sẻ project công khai; ảnh gốc không bị chỉnh sửa trong phạm vi công việc này.

## 6. Các nội dung chưa triển khai

- Chưa có source code ứng dụng hoặc IaC trong `infra/`.
- Chưa có API đăng ký/quản lý sự kiện hoặc phát hành vé.
- Chưa có chức năng tạo QR Code và ký/xác minh HMAC.
- Chưa có tích hợp Lambda với DynamoDB, S3, SNS hoặc Secrets Manager cho nghiệp vụ.
- Chưa có check-in, chống check-in trùng, thu hồi vé hoặc thống kê sự kiện.
- Chưa bật Secrets Manager Automatic Rotation.
- Chưa có bằng chứng CloudWatch alarm/dashboard hoặc kiểm thử phục hồi dữ liệu.
- Worklog chưa ghi số giờ thực tế; không ước lượng hoặc tự điền thời lượng.

Đây là các giới hạn hiện tại, không phải kết luận rằng các yêu cầu thuộc những tuần sau đã thất bại.

## 7. Hạn chế và vấn đề cần tiếp tục

1. **VPC/IAM:** VPC hiện là Default VPC; bằng chứng LabRole chưa đủ xác minh phạm vi quyền và cấu hình IAM chi tiết.
2. **Xác minh tài nguyên:** không có kiểm tra AWS live trong báo cáo; mọi kết luận về cấu hình dựa trên ảnh/notes tại thời điểm ghi nhận.
3. **Tags:** S3 và cả ba bảng DynamoDB đã được ghi nhận bổ sung Tags; SNS Tags cũng được ghi nhận. Bộ ảnh hiện có không cung cấp ảnh Tags riêng cho mọi tài nguyên.
4. **Secret:** có ảnh retrieval chứa Secret Value và sai khác giữa field trong notes với ảnh; không công khai ảnh/giá trị. Rotation đang Disabled.
5. **S3:** ảnh cấu hình cũ hiển thị chưa có user-defined tags, trong khi evidence/ghi chú cập nhật ghi nhận tags đã được bổ sung. Dùng bằng chứng bổ sung mới hơn, không suy ra trạng thái live hiện tại.
6. **Tích hợp:** các bài thử dịch vụ riêng lẻ không chứng minh luồng nghiệp vụ hoạt động kết hợp.
7. **Worklog:** các ô thời lượng vẫn `Chưa ghi nhận`; thành viên/ngày chưa xác nhận cho phần lớn đầu việc.
8. **Môi trường VocLabs:** quyền và thời gian tồn tại của tài nguyên có thể bị giới hạn bởi lab; cần làm theo quyền được cấp, không giả định có thể thay đổi IAM role.

## 8. Chi phí sử dụng AWS

Nhóm theo dõi chi phí sử dụng tài nguyên thông qua mục Cost and usage trên AWS Console trong môi trường AWS Academy VocLabs.

Theo ảnh chụp tại thời điểm kiểm tra:

Hạng mục

Giá trị ghi nhận

Chi phí hiện tại trong tháng

0,01 USD

Dự báo chi phí cuối tháng

Chưa có dữ liệu

Savings opportunities

Chưa bật

Dịch vụ xuất hiện trong biểu đồ

Secrets Manager, CloudWatch, S3, Key Management Service và các dịch vụ khác

Chi phí được ghi nhận nhằm theo dõi mức sử dụng tài nguyên AWS trong quá trình thực hiện dự án EventQR.

Bằng chứng: evidence/08-cost/01-aws-cost-and-usage.jpg

Lưu ý: Số liệu trên phản ánh thông tin hiển thị tại thời điểm chụp ảnh, không đại diện cho tổng chi phí cuối cùng của dự án hoặc chi phí dự kiến cho các tuần tiếp theo.
## 9. Kết luận tuần 1

Project có hồ sơ và bằng chứng cho một số bước cấu hình, kiểm tra dịch vụ AWS độc lập và kiểm tra đường đi cơ bản API Gateway–Lambda Hello. Tags cho S3, ba bảng DynamoDB và SNS được ghi nhận đã bổ sung. Tài liệu không khẳng định ứng dụng EventQR hoàn chỉnh: chưa có source code nghiệp vụ và chưa có kiểm thử tích hợp đăng ký sự kiện, phát hành vé, QR/HMAC hoặc check-in.

Trước khi chốt hồ sơ Week 1, nhóm cần hoàn thiện bằng chứng phù hợp cho VPC/IAM, cập nhật worklog bằng thời lượng thực tế và xử lý ảnh nhạy cảm trước khi chia sẻ. Trạng thái tài nguyên AWS hiện tại cần được xác nhận trực tiếp trên AWS Console nếu cần kết luận về trạng thái live.

