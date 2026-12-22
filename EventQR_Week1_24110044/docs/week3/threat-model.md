# Threat Model EventQR — Week 3

> Đánh giá dựa trên source EventQR hiện có, smoke test ngày 21/12/2026 và evidence CloudWatch ngày 22/12/2026. Các biện pháp đề xuất chỉ được xem là đã triển khai khi có cấu hình hoặc minh chứng tương ứng.

## Mục lục

1. [Phạm vi và tài sản](#1-phạm-vi-và-tài-sản)
2. [Threat scenarios](#2-threat-scenarios)
3. [Giám sát và cảnh báo](#3-giám-sát-và-cảnh-báo)
4. [Kết quả đánh giá](#4-kết-quả-đánh-giá)
5. [Liên kết](#5-liên-kết)

## 1. Phạm vi và tài sản

Tài sản cần bảo vệ gồm ticket và trạng thái check-in trong DynamoDB; QR payload/ảnh QR; khóa HMAC và `kid` trong Secrets Manager; email và link truy cập QR; API; AWS roles; log và evidence.

### Thành phần và ranh giới tin cậy

- **Actors:** người tham dự gửi thông tin đăng ký; nhân viên cổng gửi QR để check-in; người gọi API không xác thực có thể gửi request không mong muốn; người có quyền AWS hoặc quyền xem evidence có thể truy cập tài nguyên/thông tin nhạy cảm.
- **Ranh giới bên ngoài:** client kết nối HTTPS tới API Gateway `eventqr-api`; API Gateway chuyển route tới Lambda tương ứng. Deploy script được rà soát không gắn authorizer cho các route này.
- **Ranh giới dịch vụ AWS:** Lambda dùng role để truy cập DynamoDB, S3, SNS và Secrets Manager. Account là `851725565467`, Region `us-east-1`; script chỉ định execution role `LabRole`, trong khi ảnh caller identity hiển thị assumed role `voclabs`.
- **Ranh giới vận hành/chia sẻ:** ảnh chụp màn hình có thể chứa email, link ticket hoặc dữ liệu secret; người xem tài liệu/evidence không nhất thiết là người có quyền vận hành AWS.

Smoke test dùng API endpoint ở `us-east-1`. GitHub Pages và revoke endpoint không thuộc luồng được kiểm thử trong đợt này.

## 2. Threat scenarios

| Mối đe dọa | Tài sản/điểm yếu và tác động | Biện pháp giảm thiểu | Giám sát/cảnh báo | Trạng thái dựa trên căn cứ |
|---|---|---|---|---|
| Làm giả QR | Nếu khóa lộ hoặc xác minh sai, payload giả có thể được chấp nhận | HMAC-SHA256, kiểm tra `kid`, ticket/event/expiry; bảo vệ Secret; không log payload/key | Có thể bổ sung metric lỗi HMAC; hiện chưa có evidence về metric/alarm chuyên biệt | Source có HMAC verification; smoke test hợp lệ thành công; không có test forged QR trong evidence Week 3 |
| Quét vé nhiều lần | Ticket có thể bị dùng lặp nếu update không atomic; counter event cập nhật riêng có thể lệch | Conditional write theo trạng thái vé và `checkedInAt`; đối soát counter | Lambda Errors/Throttles là tín hiệu tổng quát; duplicate-attempt metric cần instrumentation riêng | Source Week 2 có conditional write; Week 3 ghi nhận check-in HTTP 200; không chạy concurrency test mới |
| Lộ khóa HMAC | Ảnh Week 1 hiển thị Secret Value; nếu ảnh bị truy cập trái phép, người có key material có thể thử ký QR giả | Hạn chế truy cập evidence; đánh giá xử lý/rotation theo quy trình được phê duyệt; least privilege Secrets Manager | Theo dõi truy cập secret bằng audit/metric nếu được cấu hình | Ảnh có Secret Value đã được nhận diện; không có bằng chứng về truy cập trái phép và không xoay khóa trong đợt này |
| Lộ đường dẫn ảnh QR | Email/evidence có thể để lộ link truy cập ticket/ảnh | Cấu hình bucket private; presigned URL ngắn hạn; hạn chế chia sẻ email/ảnh | Tránh ghi unsubscribe URL hoặc QR payload; kiểm tra log truy cập nếu cấu hình | Ảnh email Week 3 hiển thị QR link và unsubscribe URL; tài liệu chỉ nêu URL QR phục vụ nhận diện luồng, không chép unsubscribe URL hoặc payload |
| Spam đăng ký | Endpoint có thể bị lạm dụng tạo ticket/email hoặc tiêu hao capacity | Authentication/authorization, validation, throttling và kiểm soát abuse | API Gateway/Lambda metrics; custom rate metric nếu cần | Deploy script không cấu hình authorizer cho route mới; chưa có evidence rate limiting |
| Quyền IAM quá rộng | Role vượt quyền cần thiết có thể đọc/sửa tài nguyên | Least privilege, giới hạn action/resource, rà soát policy | Theo dõi AccessDenied qua nguồn audit nếu được thiết lập | Script tham chiếu `LabRole`; policy chi tiết không được rà soát trong smoke-test evidence |
| Nghe lén đường truyền | Dữ liệu đăng ký/QR có thể bị lộ nếu truyền qua kênh không mã hóa | Dùng HTTPS/TLS; không đặt secret/QR payload trong URL hoặc log | Rà soát endpoint/certificate và API access logs theo cấu hình | API endpoint kiểm thử dùng HTTPS; không có kết quả kiểm thử cấu hình TLS chi tiết |
| Cache khóa cũ sau rotation | Execution environment có thể giữ key cache tối đa 300 giây sau khi đọc | Có kế hoạch chuyển đổi tương thích; giữ khóa cũ theo thời gian cần thiết; kiểm thử cache reuse | Metric/log rotation-aware nếu được thiết kế | TTL 300 giây có trong source; chưa thực hiện rotation test |

## 3. Giám sát và cảnh báo

Ngày 22/12/2026 đã triển khai 8 CloudWatch Alarms cho Errors/Throttles của bốn Lambda và cấu hình SNS action tới `eventqr-ticket-notify`. Email cảnh báo đã được nhận. Việc chuyển trạng thái `OK → ALARM → OK` được mô phỏng bằng `aws cloudwatch set-alarm-state`; đây không phải kiểm thử tạo lỗi Lambda thực tế. Các threat-specific signals như lỗi HMAC, duplicate check-in, spam request hoặc AccessDenied vẫn cần metric filter/instrumentation/audit configuration riêng; không mặc định các tín hiệu này đã được thiết lập.

| Signal | Nguồn dự kiến | Cơ chế có thể áp dụng | Trạng thái thực tế |
|---|---|---|---|
| Lambda Errors | CloudWatch Lambda metrics cho 4 Lambda | 4 alarms → SNS `eventqr-ticket-notify` | Đã tạo; email cảnh báo đã nhận; kiểm thử chuyển trạng thái bằng `set-alarm-state` |
| Lambda Throttles | CloudWatch Lambda metrics cho 4 Lambda | 4 alarms → SNS `eventqr-ticket-notify` | Đã tạo và cấu hình SNS action; nằm trong nhóm 8 alarms được kiểm tra |
| API Gateway requests/errors | CloudWatch API Gateway metrics | Dashboard/threshold theo cấu hình được duyệt | Chưa có dashboard Week 3 |
| HMAC failures / duplicate attempts | Log/custom metric nếu được instrument | Metric filter/custom metric rồi alarm nếu được thiết kế | Chưa có instrumentation/alarm được ghi nhận |
| IAM denied events | Audit source/metric filter nếu có | Metric filter/alarm theo phạm vi được duyệt | Chưa có cấu hình cụ thể được cung cấp |

## 4. Kết quả đánh giá

- Đã rà soát source HMAC: hỗ trợ `AWSCURRENT`/`AWSPREVIOUS`, `kid`, cache 300 giây.
- Kết quả version listing được cung cấp có `AWSCURRENT`, không có `AWSPREVIOUS`; chưa xoay khóa.
- Ngày 22/12 đã tạo 8 alarms Errors/Throttles cho bốn Lambda, cấu hình SNS action và nhận email cảnh báo; luồng trạng thái được mô phỏng `OK → ALARM → OK` bằng `set-alarm-state`, không tạo lỗi Lambda thực tế.
- Ảnh Secrets Manager Week 1 hiển thị Secret Value; đây là rủi ro cần quản lý quyền truy cập ảnh và đánh giá khóa, không phải bằng chứng rằng secret đã bị khai thác.
- Ảnh SNS Week 3 hiển thị dữ liệu người nhận và unsubscribe URL; không sao chép unsubscribe URL, Secret Value hoặc QR payload vào tài liệu.
- Smoke test xác nhận đường đi hợp lệ event/register/QR/SNS/check-in/stats; không thay thế kiểm thử giả mạo, spam, concurrency hoặc rotation.

## 5. Liên kết

- [Risk register](risk.md)
- [Thiết kế Week 3](design.md)
- [Báo cáo Week 3](report-week3.md)
- [Worklog Week 3](worklog.md)
- [Ghi chú smoke test](../../notes/week3/01-preparation-and-smoke-test.txt)
