# Thiết kế kỹ thuật EventQR

> **Phạm vi tài liệu:** Các phần Week 1 bên dưới là ảnh chụp lịch sử của giai đoạn chuẩn bị nền tảng. Week 2 đã hoàn thành luồng nghiệp vụ cốt lõi; kiến trúc triển khai, source và kết quả được trình bày tại [thiết kế Week 2](week2/design.md) và [báo cáo tổng kết Week 2](week2/report-week2.md). Những mô tả giới hạn ở Week 1 không đại diện cho trạng thái sau Week 2.

## Trạng thái hệ thống sau Week 2

Đã triển khai và ghi nhận các luồng tạo sự kiện, đăng ký vé, phát hành QR ký HMAC-SHA256, lưu ảnh QR trên S3, gửi email SNS, check-in chống trùng bằng DynamoDB conditional write và thống kê theo event. Các Lambda Week 2 gồm `eventqr-register`, `eventqr-generate-qr`, `eventqr-checkin` và `eventqr-stats`, tích hợp qua API Gateway HTTP API. Kết quả kiểm thử và cấu hình chi tiết được tổng hợp trong [tài liệu thiết kế Week 2](week2/design.md).

## 1. Mục tiêu

EventQR hướng tới quản lý sự kiện, phát hành vé điện tử và check-in bằng QR Code có chữ ký HMAC. Kiến trúc mục tiêu sử dụng API Gateway, Lambda, DynamoDB, S3, SNS, Secrets Manager và CloudWatch.

Tài liệu này phân biệt **kiến trúc mục tiêu** với **tài nguyên và kiểm thử đã ghi nhận**. Không có bằng chứng source code nghiệp vụ hoặc kiểm thử đầu-cuối; do đó đăng ký sự kiện, phát hành vé, tạo/xác minh QR, check-in, chống check-in trùng và thống kê chưa được xem là đã triển khai.

## 2. Môi trường và nền tảng

- Môi trường được notes ghi nhận: AWS Academy VocLabs, Region `us-east-1`.
- Có Default VPC do AWS cung cấp. Đây không phải VPC riêng do nhóm thiết kế; cấu hình VPC tùy chỉnh chưa được ghi nhận.
- Có LabRole trong môi trường VocLabs. Bằng chứng hiện có không đủ xác minh đầy đủ phạm vi quyền, trust relationship hay quyền của từng dịch vụ.
- Trạng thái mô tả trong tài liệu dựa trên notes và ảnh chụp; không xác minh trực tiếp tài nguyên hiện tại trên AWS.

## 3. Kiến trúc mục tiêu và hiện trạng

| Thành phần | Vai trò mục tiêu | Hiện trạng theo notes/evidence |
|---|---|---|
| API Gateway | Cung cấp HTTP API cho nghiệp vụ EventQR. | HTTP API `eventqr-http-api`, route `GET /hello`, stage `$default`; kết quả HTTP 200 có evidence. Đây là API kiểm tra, không phải API nghiệp vụ. |
| Lambda | Xử lý sự kiện, vé, QR, check-in và thông báo. | `eventqr-hello-fn`, Python 3.12; đã kiểm thử Hello. Chưa có source code nghiệp vụ. |
| DynamoDB | Lưu sự kiện, vé và blocklist. | Ba bảng, khóa, GSI, TTL và PITR được ghi nhận; có kiểm thử truy vấn cơ bản. Chưa có tích hợp ứng dụng. |
| S3 | Lưu file QR và cấp quyền truy cập tạm thời. | Bucket đã cấu hình bảo mật và Tags; đã thử upload/download file mẫu và Presigned URL. Chưa có bằng chứng ứng dụng tạo/lưu QR. |
| SNS | Gửi email thông báo vé. | Topic `eventqr-ticket-notify`, Email Subscription `Confirmed`; Publish thủ công và nhận email thử nghiệm. Chưa tích hợp Lambda. Tags được ghi nhận trong notes/thông tin cập nhật. |
| Secrets Manager | Lưu HMAC key cho backend. | Secret `eventqr/hmac-key`; Automatic Rotation `Disabled`. Truy xuất từ Console có evidence; chưa xác nhận Lambda đọc Secret hoặc sử dụng HMAC. |
| CloudWatch | Lưu log và hỗ trợ giám sát. | Có Log Group/Log Stream trong evidence; retention ghi nhận `Never expire`. Chưa có bằng chứng alarm/dashboard. |

Đường kết nối có bằng chứng là API Gateway `GET /hello` tới Lambda Hello và log thực thi trên CloudWatch. DynamoDB, S3, SNS và Secrets Manager hiện chỉ được kiểm tra độc lập; không mô tả chúng như các tích hợp Lambda đang hoạt động.

## 4. Sơ đồ kiến trúc

Sơ đồ [architecture.jpg](../architecture.jpg) trình bày kiến trúc mục tiêu đầu-cuối của EventQR khi hoàn thành, không phải báo cáo trạng thái triển khai. Sơ đồ Mermaid dưới đây giữ lại lát cắt ngắn về đường `GET /hello` đã có evidence và các tích hợp nghiệp vụ mục tiêu; trạng thái Week 1 được mô tả riêng trong [report-week1.md](./report-week1.md).

![Sơ đồ kiến trúc EventQR](../architecture.jpg)

```mermaid
flowchart LR
    U[Người kiểm thử]
    API[API Gateway<br/>eventqr-http-api<br/>GET /hello]
    L[Lambda<br/>eventqr-hello-fn<br/>Python 3.12]
    CW[CloudWatch Logs]
    DB[(DynamoDB<br/>events / tickets / blocklist)]
    S3[(Amazon S3)]
    SNS[Amazon SNS<br/>eventqr-ticket-notify]
    SM[AWS Secrets Manager<br/>eventqr/hmac-key]

    U -->|"Đã kiểm thử"| API
    API -->|"GET /hello, HTTP 200"| L
    L -->|"Log thực thi có evidence"| CW
    L -.->|"Dịch vụ đã cấu hình, chưa tích hợp nghiệp vụ"| DB
    L -.->|"Bucket đã cấu hình, chưa tích hợp nghiệp vụ"| S3
    L -.->|"Topic đã cấu hình, gửi thử thủ công thành công"| SNS
    L -.->|"Secret đã tạo, chưa tích hợp Lambda retrieval"| SM
```

Trong sơ đồ Mermaid, mũi tên liền thể hiện luồng kiểm thử đã ghi nhận. DynamoDB, S3, SNS và Secrets Manager đã được tạo/cấu hình độc lập; Lambda chưa được tích hợp vào nghiệp vụ EventQR. SNS đã gửi thử thủ công thành công, nhưng các mũi tên nét đứt không khẳng định Lambda đã truy cập các dịch vụ này thành công.

## 5. Data Model dự kiến và cấu hình hiện có

| Bảng | Khóa/cấu hình đã ghi nhận | Ghi chú |
|---|---|---|
| `eventqr-events` | PK `eventId` (String) | Tags được ghi nhận đã bổ sung. |
| `eventqr-tickets` | PK `ticketId` (String); GSI `eventId-index` với PK `eventId` | PITR được ghi nhận bật, thời gian khôi phục 35 ngày; Tags đã bổ sung. |
| `eventqr-blocklist` | PK `ticketId` (String); TTL `expiresAt` (Number) | Tags đã bổ sung. TTL xóa theo tiến trình nền, không bảo đảm xóa đúng thời điểm hết hạn. |

Billing mode được notes ghi nhận là On-demand (PAY_PER_REQUEST). Chưa xác nhận các thuộc tính nghiệp vụ khác hoặc schema production. Chưa có code thực hiện ghi/đọc ứng dụng, chống check-in trùng hay thu hồi vé. PITR, TTL, Tags và các thiết lập khác được ghi nhận theo project evidence/notes, không phải xác minh live.

## 6. S3 và QR Code

- Bucket theo ghi chú: `eventqr-24110044-851725565467-2026`, Region `us-east-1`.
- Cấu hình được ghi nhận: Block all public access bật; Object Ownership `Bucket owner enforced`; ACL disabled; mã hóa mặc định SSE-S3; Versioning disabled.
- Tags đã được bổ sung theo evidence và ghi chú. Một ảnh cấu hình cũ hiển thị chưa có user-defined tags; không dùng ảnh cũ đó để phủ định lần bổ sung sau.
- Upload/download file mẫu và Presigned URL 5 phút đã được thử. Đây không phải thao tác sinh hay lưu QR Code thực tế.
- Chưa có định dạng QR Code/payload được thống nhất. Luồng dự kiến là backend tạo QR, lưu đối tượng nếu cần và cấp URL tạm thời với quyền tối thiểu.

## 7. API Specification và Lambda

| API hiện có | Mục đích | Trạng thái |
|---|---|---|
| `GET /hello` | Kiểm tra API Gateway gọi Lambda Hello. | Đã ghi nhận HTTP 200 và thực thi Lambda thành công. |

API đăng ký sự kiện, phát hành vé, truy vấn vé, lấy QR và check-in chưa được xác nhận là đã tạo. Tên route và hợp đồng request/response cho các API nghiệp vụ chưa được chốt.

## 8. QR Code Format và HMAC

Định dạng payload, thuật toán chi tiết, key identifier/version và quy tắc xác minh chưa được thiết kế/chứng minh hoàn chỉnh. Secret `eventqr/hmac-key` được ghi nhận tồn tại, nhưng Lambda chưa được xác nhận đọc Secret; chưa có bằng chứng ký hoặc xác minh HMAC. Automatic Rotation đang `Disabled`.

Không ghi giá trị Secret vào tài liệu. Có ảnh evidence truy xuất Secret cần được che trước khi chia sẻ công khai; xem [risk.md](./risk.md).

## 9. Security Design

- **Mạng:** hiện dùng Default VPC do AWS cung cấp; chưa có thiết kế VPC riêng được ghi nhận.
- **IAM:** mục tiêu là quyền tối thiểu theo từng tài nguyên. Có LabRole nhưng chưa xác minh đủ policy, trust relationship và quyền thực tế của Lambda.
- **S3:** ghi nhận đã bật chặn truy cập công khai, Bucket owner enforced, ACL disabled và SSE-S3. Không chia sẻ Presigned URL còn hiệu lực.
- **Secret:** giới hạn quyền đọc Secret; không commit hoặc ghi giá trị vào log/tài liệu/ảnh chia sẻ. Rotation chưa bật.
- **Check-in:** thiết kế mục tiêu cần xác thực HMAC, kiểm tra trạng thái vé và cập nhật nguyên tử để ngăn quét trùng; chưa triển khai.
- **Dữ liệu:** PITR chỉ được ghi nhận bật cho bảng Tickets; chưa có bằng chứng chính sách khôi phục được kiểm thử.
- **Tags:** notes/thông tin cập nhật ghi nhận Tags cho S3, cả ba bảng DynamoDB và SNS; ảnh Tags không bao phủ đồng đều mọi tài nguyên.

## 10. Các luồng nghiệp vụ mục tiêu

1. Người tổ chức tạo sự kiện qua API; Lambda lưu dữ liệu vào `eventqr-events`.
2. Backend phát hành vé, lưu vào `eventqr-tickets` và tạo QR có chữ ký HMAC lấy từ Secrets Manager.
3. Nếu lưu ảnh QR, backend tải lên S3 và cấp Presigned URL phù hợp.
4. Cổng check-in gửi QR tới backend để kiểm tra chữ ký, hiệu lực, blocklist và trạng thái đã dùng.
5. Backend ghi nhận check-in theo cách chống cập nhật trùng; SNS có thể gửi thông báo khi nghiệp vụ phù hợp.
6. Lambda ghi log lên CloudWatch.

Các bước trên mô tả kiến trúc mục tiêu tại thời điểm Week 1; các luồng nghiệp vụ đầu-cuối đã được triển khai và ghi nhận riêng trong tài liệu Week 2.

## 11. Phạm vi lịch sử Week 1

- Ở thời điểm chốt Week 1, source nghiệp vụ chưa nằm trong phạm vi tuần đó; các chức năng EventQR tích hợp được triển khai ở Week 2.
- Các bảng DynamoDB, bucket S3, SNS, Secret, Lambda Hello và API `/hello` là nền tảng được chuẩn bị để tái sử dụng.
- Bảng này là lịch sử tiến trình Week 1, không phải checklist đánh giá hoàn thành Week 2. Các đề xuất bảo mật/khôi phục hiện tại nằm trong [risk register Week 2](week2/risk.md).
