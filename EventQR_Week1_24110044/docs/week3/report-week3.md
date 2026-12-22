# Báo cáo tổng kết EventQR — Week 3

## Mục lục

- [Báo cáo tổng kết EventQR — Week 3](#báo-cáo-tổng-kết-eventqr--week-3)
  - [Mục lục](#mục-lục)
  - [1. Mục tiêu và phạm vi](#1-mục-tiêu-và-phạm-vi)
  - [2. Môi trường và tài nguyên AWS](#2-môi-trường-và-tài-nguyên-aws)
  - [3. Triển khai](#3-triển-khai)
  - [4. Quy trình smoke test thủ công](#4-quy-trình-smoke-test-thủ-công)
  - [5. Kết quả kiểm thử](#5-kết-quả-kiểm-thử)
  - [6. Rà soát bảo mật HMAC](#6-rà-soát-bảo-mật-hmac)
  - [7. Minh chứng](#7-minh-chứng)
  - [8. Kết quả theo ngày](#8-kết-quả-theo-ngày)
    - [8.1. Ngày 21/12/2026](#81-ngày-21122026)
    - [8.2. Ngày 22/12/2026](#82-ngày-22122026)
  - [9. Kết luận](#9-kết-luận)
  - [10. Tài liệu liên quan](#10-tài-liệu-liên-quan)

## 1. Mục tiêu và phạm vi

Trong ngày 21/12/2026, em triển khai source Week 2 lên tài khoản AWS cá nhân và chạy smoke test thủ công qua AWS CloudShell. Phạm vi kiểm thử gồm tạo event, đăng ký vé, kiểm tra object QR trên S3, nhận email SNS, check-in và truy vấn thống kê.

Đây là smoke test thủ công các luồng cốt lõi trên source hiện có. `tests/smoke_test.sh` không có trong repository và không được chạy. Worklog chỉ ghi nhận phần việc của Vạn Thành Phát.

## 2. Môi trường và tài nguyên AWS

| Thành phần | Giá trị |
|---|---|
| Sinh viên | Vạn Thành Phát |
| MSSV | `24110044` |
| AWS Account ID | `851725565467` |
| AWS Region | `us-east-1` (US East/N. Virginia) |
| IAM role | Execution role theo deploy script: `LabRole`; caller assumed role trong ảnh: `voclabs` |
| API | `eventqr-api` |
| API ID | `b0y8may98a` |
| API endpoint | `https://b0y8may98a.execute-api.us-east-1.amazonaws.com` |
| S3 bucket | `eventqr-24110044-851725565467-2026` |
| Secrets Manager secret ID | `eventqr/hmac-key` |
| SNS topic | `eventqr-ticket-notify` |
| Event kiểm thử | `EventQR Week 3 - Phat Test`, ID `ev3d3c1a05ee`, bắt đầu `2026-12-22T08:00:00+07:00`, địa điểm `Hoi truong A`, capacity `20` |
| Ticket kiểm thử | `tkc4dd8e843acc4ec6`, người đăng ký `Van Thanh Phat`, `kid=v1` |

Ảnh tài khoản cho thấy account AWS cá nhân và CloudShell ở `us-east-1`; caller identity dùng assumed role `voclabs`. Không đưa UserId/ARN đầy đủ, unsubscribe URL hoặc giá trị bí mật vào báo cáo.

## 3. Triển khai

Trong AWS CloudShell, đã chuẩn bị thư mục và biến môi trường rồi triển khai:

```bash
cd ~/eventqr
export AWS_DEFAULT_REGION=us-east-1
export AWS_PAGER=""
bash infra/week2_deploy.sh 24110044 eventqr-24110044-851725565467-2026
```

Ảnh triển khai hiển thị script hoàn tất, API endpoint và năm route. Script cập nhật bốn Lambda Python 3.12 và API HTTP API `eventqr-api` (ID `b0y8may98a`). Đây là cập nhật source Week 2 ngày 21/12; CloudWatch Alarms được triển khai riêng ngày 22/12. Không có kết quả xác nhận dashboard, log retention, endpoint revoke hoặc hàm rotate-key trong phạm vi báo cáo này.

| Lambda | Vai trò trong source |
|---|---|
| `eventqr-register` | Tạo event và đăng ký ticket |
| `eventqr-generate-qr` | Ký/tạo QR, lưu S3, publish SNS; phục vụ redirect URL QR |
| `eventqr-checkin` | Xác minh QR và cập nhật trạng thái check-in |
| `eventqr-stats` | Trả số đăng ký, check-in và counters |

Routes được hiển thị trong ảnh deploy:

| Method | Route |
|---|---|
| `POST` | `/events` |
| `POST` | `/register` |
| `POST` | `/checkin` |
| `GET` | `/tickets/{id}/qr` |
| `GET` | `/stats` |

## 4. Quy trình smoke test thủ công

Các request được thực hiện thủ công trong CloudShell; không chạy `tests/smoke_test.sh` vì file không có trong repository.

1. Gọi `POST /events` để tạo `EventQR Week 3 - Phat Test`, bắt đầu `2026-12-22T08:00:00+07:00`, địa điểm `Hoi truong A`, capacity 20.
2. Gọi `POST /register` với event ID vừa tạo và người đăng ký `Van Thanh Phat`; ticket được tạo với `status=ISSUED`, `kid=v1`.
3. Dùng `aws s3api head-object` kiểm tra object QR trong bucket.
4. Kiểm tra email thông báo vé nhận qua SNS.
5. Đọc `qrPayload` từ item ticket vào biến shell (không in/lưu payload) rồi gọi `POST /checkin`.
6. Gọi `GET /stats?eventId=ev3d3c1a05ee` để đối chiếu thống kê và counters.

Các lệnh và response đã biết được ghi trong [ghi chú chuẩn bị và smoke test](../../notes/week3/01-preparation-and-smoke-test.txt). QR payload không được lưu vào tài liệu.

## 5. Kết quả kiểm thử

| Hạng mục | Kết quả | Căn cứ |
|---|---|---|
| Tạo event | HTTP 201; event `ev3d3c1a05ee`; tên `EventQR Week 3 - Phat Test`; `startAt=2026-12-22T08:00:00+07:00`; `venue=Hoi truong A`; capacity 20 | `W3-01-create-event.jpg` hiển thị request và HTTP/2 201; Event ID theo kết quả được cung cấp |
| Đăng ký vé | HTTP 201; ticket `tkc4dd8e843acc4ec6`; email `24110044@student.hcmute.edu.vn`; người đăng ký `Van Thanh Phat`; trạng thái ban đầu `ISSUED`, `kid=v1`; QR URL: `https://b0y8may98a.execute-api.us-east-1.amazonaws.com/tickets/tkc4dd8e843acc4ec6/qr` | `W3-02-register-ticket.jpg` hiển thị request và HTTP/2 201; ID/trạng thái theo kết quả được cung cấp |
| QR trên S3 | `qr/ev3d3c1a05ee/tkc4dd8e843acc4ec6.png`, `image/png`, 566 bytes; `head-object` trả metadata, `AES256` | `W3-03-verify-qr-s3.jpg` |
| SNS email | Đã nhận email thông báo vé tại `24110044@student.hcmute.edu.vn` | `W3-04-sns-email.jpg`; ảnh hiển thị người nhận và unsubscribe URL; không sao chép unsubscribe URL |
| Check-in | API HTTP 200; DynamoDB: `status=CHECKED_IN`, `gateId=gate-A`, có `checkedInAt` | `W3-05-checkin-success.jpg` hiển thị request và HTTP/2 200; các trường DynamoDB theo kết quả kiểm tra được cung cấp |
| Statistics | HTTP 200; `capacity=20`, `registered=1`, `checkedIn=1`, `checkInRate=1.0`, `registeredCount=1`, `checkedInCount=1` | `W3-06-event-statistics.jpg` hiển thị response JSON |

## 6. Rà soát bảo mật HMAC

Đã đọc `lambdas/common/eventqr_common.py`. Source:

- Đọc các version stage `AWSCURRENT` và `AWSPREVIOUS`; dùng `kid` để định danh khóa.
- Cache khóa trong biến toàn cục của execution environment Lambda với TTL 300 giây.
- Dùng `AWSCURRENT` để ký QR mới và `kid` trong payload để tìm khóa xác minh.

Kết quả `list-secret-version-ids` được cung cấp cho lần kiểm tra này cho thấy secret `eventqr/hmac-key` chỉ có version mang nhãn `AWSCURRENT`, chưa có `AWSPREVIOUS`. Chưa thực hiện xoay khóa; khả năng check-in QR cũ sau rotation chưa được kiểm thử.

Ảnh Week 1 `evidence/07-testing/13-secrets-manager-retrieve-success.jpg` hiển thị Secret Value. Đây là rủi ro lộ khóa HMAC; báo cáo không chép value và ảnh vẫn được giữ nguyên. Hạn chế quyền chia sẻ ảnh và quy trình thay/thu hồi khóa cần được xử lý riêng; lần cập nhật tài liệu này không thay đổi AWS.

## 7. Minh chứng

Ảnh smoke test có đuôi `.jpg`; evidence monitoring gồm các file `.jpg` và `.png` theo đúng tên thực tế:

| Đường dẫn | Nội dung đã xem |
|---|---|
| `evidence/week3/01-preparation/W3-00a-aws-account.jpg` | CloudShell caller identity với Account ID; giao diện ở `us-east-1` |
| `evidence/week3/01-preparation/W3-00c-deploy.jpg` | Lệnh deploy, bốn Lambda được cập nhật, API endpoint và routes |
| `evidence/week3/02-smoke-test/W3-01-create-event.jpg` | Request tạo event và HTTP/2 201 |
| `evidence/week3/02-smoke-test/W3-02-register-ticket.jpg` | Request đăng ký và HTTP/2 201 |
| `evidence/week3/02-smoke-test/W3-03-verify-qr-s3.jpg` | `head-object`, object key, content type và kích thước 566 bytes |
| `evidence/week3/02-smoke-test/W3-04-sns-email.jpg` | Email SNS đã nhận; ảnh chứa thông tin người nhận và unsubscribe URL |
| `evidence/week3/02-smoke-test/W3-05-checkin-success.jpg` | Lệnh lấy QR payload vào biến shell và request check-in HTTP/2 200 |
| `evidence/week3/02-smoke-test/W3-06-event-statistics.jpg` | Request stats HTTP/2 200 và số liệu trả về |
| `evidence/week3/03-monitoring-alarms/W3-04a-monitoring-inventory.png` | Kiểm kê account, Lambda, SNS topic và alarm hiện có trước khi cấu hình |
| `evidence/week3/03-monitoring-alarms/W3-04b-alarm-dry-run.jpg` | Kết quả dry-run, hiển thị kế hoạch alarms và cấu hình |
| `evidence/week3/03-monitoring-alarms/W3-04c-alarm-dry-run-details.jpg` | Chi tiết dry-run cho các alarms dự kiến |
| `evidence/week3/03-monitoring-alarms/W3-04-alarm.jpg` | CloudWatch hiển thị 8 alarms cùng trạng thái và actions enabled |
| `evidence/week3/03-monitoring-alarms/W3-05-email-alarm.jpg` | Email cảnh báo cho alarm `eventqr-checkin-errors`, chuyển trạng thái `OK -> ALARM` trong kiểm thử |

Ảnh `W3-05` cho thấy request check-in thành công nhưng không hiển thị trực tiếp item DynamoDB sau cập nhật; các thuộc tính ticket trong bảng kết quả theo thông tin kiểm tra DynamoDB được cung cấp. Các ảnh được giữ nguyên, không chỉnh sửa hoặc tạo ảnh mới.

## 8. Kết quả theo ngày

### 8.1. Ngày 21/12/2026

Kết quả ngày 21/12 tập trung vào triển khai source hiện có và smoke test thủ công các API nghiệp vụ như các mục trên. CloudWatch Alarms chưa được tạo trong ngày này; dashboard, log retention, revoke ticket, HMAC rotation và GitHub Pages/mobile check-in không có kết quả triển khai hoặc kiểm thử được ghi nhận. `tests/smoke_test.sh` không được chạy.

### 8.2. Ngày 22/12/2026

Đã triển khai 8 CloudWatch Alarms theo dõi `Errors` và `Throttles` cho `eventqr-register`, `eventqr-checkin`, `eventqr-generate-qr` và `eventqr-stats`. Cả 8 alarm được cấu hình SNS action tới `eventqr-ticket-notify`. Đã kiểm tra cấu hình alarm và nhận email cảnh báo qua email subscription đã xác nhận.

Đã kiểm thử luồng thông báo bằng `aws cloudwatch set-alarm-state`, mô phỏng chuyển trạng thái `OK → ALARM → OK`. Đây là kiểm thử chuyển trạng thái alarm có kiểm soát; không tạo lỗi Lambda thực tế. Worklog ghi nhận thời lượng ngày 22/12 là 1 giờ 30 phút.

Dashboard, log retention, revoke ticket, HMAC rotation và GitHub Pages/mobile check-in không được tính là công việc đã hoàn thành nếu chưa có kết quả hoặc evidence tương ứng.

## 9. Kết luận

Ngày 21/12/2026, em đã cập nhật bốn Lambda hiện có và API `eventqr-api` trên account `851725565467`, sau đó thực hiện smoke test thủ công cho luồng event → register → QR/S3/SNS → check-in → statistics. Ngày 22/12/2026, em triển khai và xác minh 8 CloudWatch Alarms cho Errors/Throttles, cấu hình SNS action và nhận email cảnh báo. Kiểm thử `OK → ALARM → OK` dùng `set-alarm-state`, không phát sinh lỗi Lambda thực tế.

Phần rà soát HMAC xác nhận source hỗ trợ hai version stage và cache 300 giây, trong khi kết quả liệt kê version hiện chỉ có `AWSCURRENT`. Vì chưa xoay khóa, tương thích QR cũ sau rotation chưa được kiểm thử. Ảnh Secret Value Week 1 vẫn là rủi ro bảo mật; không có key material nào được đưa vào báo cáo.

## 10. Tài liệu liên quan

- [Thiết kế Week 3](design.md)
- [Risk register Week 3](risk.md)
- [Threat model Week 3](threat-model.md)
- [Worklog Week 3](worklog.md)
- [Ghi chú chuẩn bị và smoke test](../../notes/week3/01-preparation-and-smoke-test.txt)
- [Báo cáo Week 2](../week2/report-week2.md)
