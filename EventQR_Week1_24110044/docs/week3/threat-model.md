# Threat Model EventQR — Week 3

> Đánh giá dựa trên source EventQR, ghi nhận kiểm thử và evidence Week 3. Trạng thái động của alarms được cập nhật theo lần kiểm tra ngày 24/12/2026.

## Mục lục

- [Threat Model EventQR — Week 3](#threat-model-eventqr--week-3)
  - [Mục lục](#mục-lục)
  - [1. Phạm vi và tài sản](#1-phạm-vi-và-tài-sản)
    - [Thành phần và ranh giới tin cậy](#thành-phần-và-ranh-giới-tin-cậy)
  - [2. Threat scenarios](#2-threat-scenarios)
    - [Đánh giá khả năng, ảnh hưởng và xử lý](#đánh-giá-khả-năng-ảnh-hưởng-và-xử-lý)
  - [3. Giám sát và cảnh báo](#3-giám-sát-và-cảnh-báo)
  - [4. Kết quả đánh giá](#4-kết-quả-đánh-giá)
  - [5. Liên kết](#5-liên-kết)

## 1. Phạm vi và tài sản

Tài sản cần bảo vệ gồm ticket và trạng thái check-in trong DynamoDB; QR payload/ảnh QR; khóa HMAC và `kid` trong Secrets Manager; email và link truy cập QR; API; AWS roles; log và evidence.

### Thành phần và ranh giới tin cậy

- **Actors:** người tham dự gửi thông tin đăng ký; nhân viên cổng gửi QR để check-in; người gọi API không xác thực có thể gửi request không mong muốn; người có quyền AWS hoặc quyền xem evidence có thể truy cập tài nguyên/thông tin nhạy cảm.
- **Ranh giới bên ngoài:** client kết nối HTTPS tới API Gateway `eventqr-api`; API Gateway chuyển route tới Lambda tương ứng. Deploy script được rà soát không gắn authorizer cho các route này.
- **Ranh giới dịch vụ AWS:** Môi trường là AWS Academy Learner Lab, account `851725565467`, Region `us-east-1`. Script chỉ định execution role `LabRole`; ảnh caller identity hiển thị assumed role `voclabs`. Đây là hai vai trò ở hai ngữ cảnh khác nhau.
- **Ranh giới vận hành/chia sẻ:** ảnh chụp màn hình có thể chứa email, link ticket hoặc dữ liệu secret; người xem tài liệu/evidence không nhất thiết là người có quyền vận hành AWS.

Smoke test và các luồng bổ sung sử dụng API endpoint HTTPS ở `us-east-1`. Route revoke và giao diện GitHub Pages check-in đã có kết quả kiểm thử được ghi nhận.

Khả năng xảy ra và ảnh hưởng trong threat assessment bên dưới là đánh giá định tính theo đặc điểm hệ thống, không phải xác suất thống kê từ dữ liệu vận hành. Các biện pháp ghi là đề xuất không được hiểu là đã cấu hình.

## 2. Threat scenarios

| Mối đe dọa | Tài sản | Biện pháp giảm thiểu | CloudWatch/SNS signal | Trạng thái thực tế | Khoảng trống |
|---|---|---|---|---|---|
| Làm giả QR | QR payload, ticket, khóa HMAC trong Secrets Manager | Source xác minh HMAC-SHA256 theo `kid` và hạn QR; check-in kiểm tra trạng thái ticket bằng conditional write. Không đưa key material vào tài liệu; giới hạn quyền truy cập Secret và evidence. | Alarms `Errors`/`Throttles` của Lambda là tín hiệu vận hành tổng quát, không xác định QR giả. Chưa có alarm chuyên biệt cho lỗi chữ ký HMAC. | Secret `eventqr/hmac-key`: `v1` ở `AWSPREVIOUS`, `v2` ở `AWSCURRENT`; dùng khóa cũ/mới sau rotation đã kiểm thử. Tổng kết 18-case ghi nhận test chữ ký QR bị chỉnh sửa trả HTTP 401. Cache khóa tối đa 300 giây. | Kết quả 401 thuộc tổng kết smoke test được cung cấp; không có output riêng cho test case trong workspace. Chưa có metric/alarm riêng cho lỗi xác minh HMAC. Khóa cũ vẫn được chấp nhận khi còn ở `AWSPREVIOUS`. |
| Quét vé nhiều lần | Ticket, trạng thái `CHECKED_IN`, bộ đếm check-in của event | DynamoDB conditional write chỉ cập nhật khi ticket còn `ISSUED` và chưa có `checkedInAt`; tiếp tục đối soát counter vì cập nhật ticket và counter là các thao tác riêng. | Alarms Lambda `Errors`/`Throttles` không nhận diện trực tiếp lần quét trùng. Chưa có alarm chuyên biệt cho duplicate check-in. | Evidence GitHub Pages ghi nhận check-in HTTP 200 và lần quét lại HTTP 409 (`ALREADY_CHECKED_IN`): [HTTP 200](../../evidence/week3/08-github-pages/W3-09-trang-checkin-ok.jpg), [HTTP 409](../../evidence/week3/08-github-pages/W3-10-trang-checkin-409.jpg). Tổng kết 18-case cũng ghi nhận kiểm thử đồng thời một HTTP 200 và một HTTP 409. | Ảnh Pages chứng minh lần quét lại; kiểm thử đồng thời có kết quả trong tổng kết và có script `scripts/loadtest/double_checkin.sh`, nhưng không có log run của suite 18 test. Chưa có metric/alarm riêng cho số lần quét trùng. |
| Lộ khóa HMAC | Secret `eventqr/hmac-key`, khả năng ký QR, ảnh chụp có thông tin nhạy cảm | Không ghi Secret Value/key/QR payload vào tài liệu; hạn chế truy cập và chia sẻ ảnh nhạy cảm; duy trì quy trình thu hồi khóa nếu cần. | Lambda `Errors`/`Throttles` và SNS không phát hiện việc đọc hoặc lộ Secret. Chưa có alarm chuyên biệt cho truy cập Secret hay rò rỉ key. | Rotation ghi nhận `v1`=`AWSPREVIOUS`, `v2`=`AWSCURRENT`; đã kiểm thử dùng được QR/khóa cũ và mới. Ảnh Week 1 từng hiển thị Secret Value; không có bằng chứng trong phạm vi rà soát cho thấy Secret đã bị truy cập trái phép. | Ảnh nhạy cảm vẫn cần được kiểm soát quyền truy cập; `AWSPREVIOUS` tiếp tục được chấp nhận. Chưa có bằng chứng cấu hình alarm riêng theo dõi truy cập Secret. |
| Lộ đường dẫn ảnh QR | QR object trong S3, presigned URL, ticket và dữ liệu người tham dự | Link `GET /tickets/{id}/qr` tạo presigned URL có thời hạn; source đặt mặc định `PRESIGN_SECONDS=300`. Không chia sẻ URL ký hoặc QR payload; giới hạn quyền đọc object. | Lambda `Errors`/`Throttles` không cho biết link bị lộ hay object bị truy cập trái phép. Chưa có alarm chuyên biệt cho việc lạm dụng URL hoặc truy cập S3. | Smoke test xác nhận QR được lưu trong S3 và gửi link qua email. Evidence GitHub Pages có QR payload hiển thị; nội dung payload không được chép vào tài liệu. | Chưa có bằng chứng về alarm theo dõi truy cập object/link, cấu hình log truy cập S3 hoặc kiểm thử lạm dụng presigned URL. |
| Spam đăng ký | API `POST /events`, `POST /register`, capacity event, email/SNS và tài nguyên Lambda | Bổ sung xác thực/ủy quyền, giới hạn tốc độ và biện pháp chống abuse phù hợp trước khi mở rộng sử dụng; kiểm tra validation/capacity ở source. | Alarms Lambda `Errors`/`Throttles` chỉ phản ánh lỗi/quá tải ở mức vận hành; không xác định spam. Chưa có alarm chuyên biệt cho tốc độ đăng ký bất thường. | Deploy script được rà soát tạo routes không gắn authorizer; capacity có conditional update trong source register. | Chưa có evidence về rate limiting, authorizer hoặc metric/alarm phát hiện tần suất đăng ký bất thường. |
| Quyền IAM `LabRole` quá rộng | Quyền của Lambda tới DynamoDB, S3, SNS, Secrets Manager và các tài nguyên AWS khác | Dùng least privilege; rà soát action/resource của execution role theo từng Lambda và giới hạn phạm vi cần thiết. | Lambda `Errors`/`Throttles` không xác định trực tiếp sự kiện IAM `AccessDenied`. Chưa có alarm chuyên biệt cho IAM denied events được xác nhận. | Môi trường là AWS Academy Learner Lab; `LabRole` được chỉ định làm execution role, còn caller identity trong ảnh là assumed role `voclabs`. | Chưa có policy detail đủ để kết luận `LabRole` rộng hơn nhu cầu; chưa xác nhận metric filter/alarm cho `AccessDenied`. |
| Nghe lén đường truyền | Dữ liệu đăng ký, QR URL/payload và API request/response | Dùng HTTPS; tránh đưa Secret Value hoặc QR payload vào URL/log; rà soát cấu hình TLS và cách chia sẻ link. | CloudWatch Lambda `Errors`/`Throttles` và SNS không phát hiện nghe lén đường truyền. Chưa có alarm chuyên biệt cho sự kiện này. | API endpoint sử dụng HTTPS. | Chưa có kết quả kiểm thử đầy đủ phiên bản TLS, cipher suite, chứng thư và cấu hình TLS; HTTPS endpoint tự nó không chứng minh các mục này đã được kiểm tra. |
| Sử dụng vé đã thu hồi | Ticket trong `eventqr-tickets`, bản ghi `eventqr-blocklist`, trạng thái check-in | Revoke ghi trạng thái `REVOKED` và blocklist; check-in kiểm tra blocklist trước khi cập nhật ticket. | Alarms Lambda `Errors`/`Throttles` là tín hiệu tổng quát, không trực tiếp xác nhận trạng thái revoke hoặc lần check-in bị từ chối. Chưa có alarm chuyên biệt cho revoke/check-in sau revoke. | Đã kiểm thử ticket hợp lệ revoke HTTP 200, trạng thái `REVOKED` và blocklist được cập nhật; check-in tiếp theo HTTP 403; ticket không tồn tại HTTP 404. | Hai cập nhật ticket và blocklist không được xác nhận là transaction nguyên tử; chưa có signal/alarm chuyên biệt để phát hiện trạng thái không đồng bộ. |
| Lỗi hoặc gián đoạn dịch vụ AWS | API Gateway, Lambda, DynamoDB, S3, SNS, Secrets Manager và dữ liệu giao dịch | Duy trì theo dõi các dịch vụ và quy trình vận hành/khôi phục phù hợp; rà soát retry và xử lý lỗi theo từng luồng. | Errors/Throttles của bốn Lambda và dashboard là tín hiệu vận hành chung; không thay thế theo dõi tình trạng từng dịch vụ hoặc AWS Health. Chưa xác nhận alarm chuyên biệt cho sự cố dependency. | Tại lần xác minh 24/12/2026, 6/6 Lambda Active/Successful, 8 alarms OK và Dashboard tồn tại. Không có kiểm thử outage dịch vụ thực tế được ghi nhận. | Chưa có bằng chứng về diễn tập khôi phục hoặc giám sát chuyên biệt cho từng dependency; thời gian phục hồi không được đo. |

### Đánh giá khả năng, ảnh hưởng và xử lý

| Mối đe dọa | Khả năng xảy ra (định tính) | Ảnh hưởng | Phòng ngừa/giảm thiểu và xử lý |
|---|---|---|---|
| Làm giả hoặc chỉnh sửa QR | Trung bình; test chỉnh sửa QR có trong tổng kết nhưng tần suất tấn công chưa đo | Cao: có thể tạo yêu cầu check-in giả nếu xác minh thất bại | Đã có xác minh HMAC và kiểm tra trạng thái vé. Khi phát hiện lạm dụng, từ chối QR không hợp lệ, rà soát log và xử lý ticket/khóa theo quy trình; alarm chuyên biệt chưa có. |
| Quét/check-in trùng | Trung bình; luồng duplicate và concurrency đã được kiểm tra, tần suất thực tế chưa đo | Cao: có thể ảnh hưởng quyền vào sự kiện và số liệu | Conditional write hiện có trả xung đột; kiểm tra trạng thái ticket và đối soát counter khi có sai lệch. Chưa có metric/alarm chuyên biệt cho duplicate. |
| Lộ khóa HMAC | Trung bình; evidence lịch sử có ảnh hiển thị Secret Value, chưa có bằng chứng khai thác trái phép | Nghiêm trọng: có thể ký QR giả | Hạn chế quyền truy cập ảnh/Secret; khi nghi ngờ lộ khóa, đánh giá phạm vi, rotation/thu hồi theo quy trình và kiểm tra ticket bị ảnh hưởng. |
| Lộ đường dẫn QR/S3 | Trung bình; email/link QR là một kênh chia sẻ | Cao: người có link có thể truy cập nội dung trong thời hạn ký | Presigned URL mặc định 300 giây theo source; không phát tán URL/payload. Khi lộ link, giới hạn chia sẻ và xử lý ticket phù hợp; chưa có signal truy cập lạm dụng chuyên biệt. |
| Spam đăng ký | Trung bình; API route được deploy không gắn authorizer theo script đã rà soát | Cao: cạn quota/tài nguyên hoặc phát sinh đăng ký không mong muốn | Bổ sung auth/rate limiting là hướng giảm thiểu; theo dõi Errors/Throttles hiện có và xử lý request bất thường. Chưa có evidence rate limit hoặc alarm spam. |
| IAM `LabRole` quá rộng | Chưa định lượng; chưa có policy detail đủ để so sánh với nhu cầu | Cao nếu quyền vượt phạm vi cần thiết | Rà soát action/resource của role và thu hẹp quyền nếu phù hợp; tín hiệu `AccessDenied` không được 8 alarms Lambda hiện tại phát hiện trực tiếp. |
| Nghe lén đường truyền | Chưa định lượng từ kiểm thử TLS | Cao: có thể lộ thông tin truyền tải | API dùng HTTPS; rà soát TLS/certificate và tránh đưa secret/payload vào URL/log. HTTPS endpoint không thay thế kiểm thử cấu hình TLS. |
| Đồng bộ revoke và blocklist | Trung bình; có hai thao tác ghi riêng, tần suất lỗi không đo | Cao: vé thu hồi có thể không bị chặn hoặc trạng thái không nhất quán | Khi phát hiện lệch, đối soát `eventqr-tickets` với `eventqr-blocklist` và sửa trạng thái theo quy trình. Không khẳng định hai cập nhật là transaction nguyên tử. |
| Lỗi/gián đoạn dịch vụ AWS | Chưa định lượng; không có outage exercise trong evidence | Cao: có thể gián đoạn đăng ký, tạo QR hoặc check-in | Dùng tín hiệu vận hành hiện có để đánh giá lỗi; xác định quy trình khôi phục và theo dõi phụ thuộc. Chưa có thời gian khôi phục được đo. |

## 3. Giám sát và cảnh báo

Tám CloudWatch Alarms theo dõi `Errors` và `Throttles` của `eventqr-register`, `eventqr-generate-qr`, `eventqr-checkin` và `eventqr-stats`; alarm action gửi tới SNS `eventqr-ticket-notify`. Email cảnh báo đã được nhận ở lần kiểm thử trước. Trạng thái cả tám alarms được xác nhận là `OK` tại lần kiểm tra ngày 24/12/2026. Việc chuyển `OK → ALARM → OK` trước đó được mô phỏng bằng `aws cloudwatch set-alarm-state`, không tạo lỗi Lambda thực tế. Ảnh alarm trong evidence là ảnh chụp ở thời điểm trước đó, không dùng làm căn cứ cho trạng thái ngày 24/12.

Dashboard `EventQR-Week3` có widget Lambda Errors/Throttles và Lambda Invocations. Các alarms và dashboard cung cấp tín hiệu vận hành chung; chúng không trực tiếp phát hiện QR giả, quét vé trùng, spam đăng ký, lộ Secret hoặc IAM `AccessDenied`. Chưa có metric/instrumentation và alarm chuyên biệt cho các tình huống đó được xác nhận. SNS email subscription đã xác nhận và email alarm đã được nhận trong lần kiểm thử trước.

| Signal | Nguồn | Cơ chế hiện có | Trạng thái thực tế |
|---|---|---|---|
| Lambda Errors | CloudWatch Lambda metrics, bốn Lambda nêu trên | Alarm theo metric `Errors`; SNS action tới `eventqr-ticket-notify` | Alarm được xác nhận `OK` ngày 24/12; email alarm đã nhận trong lần kiểm thử trước |
| Lambda Throttles | CloudWatch Lambda metrics, bốn Lambda nêu trên | Alarm theo metric `Throttles`; SNS action tới `eventqr-ticket-notify` | Alarm được xác nhận `OK` ngày 24/12 |
| Lambda Invocations | CloudWatch Lambda metrics | Widget trên dashboard `EventQR-Week3` | Widget được xác nhận trong dashboard |
| Tình huống threat-specific | HMAC validation, duplicate check-in, registration/API, S3/Secret access, IAM events | Chưa có metric/instrumentation/alarm chuyên biệt được xác nhận | Không được suy ra khả năng phát hiện trực tiếp từ alarms `Errors`/`Throttles`; đây là khoảng trống giám sát |

## 4. Kết quả đánh giá

- Source `eventqr_common.py` đọc `AWSCURRENT`/`AWSPREVIOUS` và cache khóa tối đa 300 giây; version hiện tại là `v1`=`AWSPREVIOUS`, `v2`=`AWSCURRENT`. Khả năng sử dụng khóa cũ và mới sau rotation đã được kiểm thử. Không ghi Secret Value.
- GitHub Pages evidence ghi nhận check-in HTTP 200 và quét lại HTTP 409. Đây là bằng chứng từ giao diện; không diễn giải thành kiểm thử concurrency đồng thời.
- Ngày 24/12/2026, cả tám alarm được xác nhận ở trạng thái `OK`; SNS action trỏ tới `eventqr-ticket-notify`, email cảnh báo đã được nhận ở lần kiểm thử trước. Bài `OK → ALARM → OK` dùng `set-alarm-state`, không tạo lỗi Lambda thực tế.
- Dashboard `EventQR-Week3` có widget Lambda Errors/Throttles và Invocations. Alarms hiện tại là tín hiệu vận hành tổng quát, không phải phát hiện trực tiếp từng threat.
- Revoke ticket: HTTP 200 và `REVOKED`, blocklist được cập nhật; ticket không tồn tại HTTP 404; check-in tiếp theo HTTP 403. Không khẳng định hai cập nhật là transaction nguyên tử.
- Smoke test tổng hợp do em cung cấp ghi nhận 18 PASS, 0 FAIL. Không có suite 18 test case và output đầy đủ trong workspace; report phân biệt kết quả tổng hợp với evidence theo từng luồng.
- Evidence cuối ngày 24/12/2026 xác nhận 6/6 Lambda `Active`/`Successful` trên Python 3.12, cả 8 alarms `OK` và Dashboard `EventQR-Week3` tồn tại.
- AWS là Academy Learner Lab account `851725565467`; `LabRole` là execution role trong deploy script, `voclabs` là assumed role thể hiện trong caller identity.
- API endpoint dùng HTTPS; cấu hình TLS chi tiết chưa được kiểm thử đầy đủ.
- Chưa có metric/instrumentation/alarm chuyên biệt được xác nhận cho QR giả, quét trùng, spam, lộ Secret hoặc IAM `AccessDenied`.
- Evidence QR/email có thể chứa QR payload, link, email hoặc unsubscribe URL; không chép các giá trị nhạy cảm vào threat model.

## 5. Liên kết

- [Risk register](risk.md)
- [Thiết kế Week 3](design.md)
- [Báo cáo Week 3](report-week3.md)
- [Worklog Week 3](worklog.md)
- [Ghi chú smoke test](../../notes/week3/01-preparation-and-smoke-test.txt)
- [Ghi chú CloudWatch Alarms](../../notes/week3/02-monitoring-alarms.txt)
- [Ghi chú HMAC rotation](../../notes/week3/06-hmac-key-rotation.txt)
- [Ghi chú GitHub Pages check-in](../../notes/week3/07-github-pages-checkin.txt)
- [Evidence trạng thái alarms](../../evidence/week3/03-monitoring-alarms/W3-04-alarm.jpg)
- [Evidence Dashboard](../../evidence/week3/04-cloudwatch-dashboard/W3-08a-dashboard.jpg)
- [Evidence revoke ticket](../../evidence/week3/06-revoke-ticket/W3-10c-revoke-checkin-denied.jpg)
- [Evidence version stages HMAC](../../evidence/week3/07-hmac-key-rotation/W3-11g-hmac-rotation-verified.jpg)
- [Evidence check-in HTTP 200](../../evidence/week3/08-github-pages/W3-09-trang-checkin-ok.jpg)
- [Evidence quét lại HTTP 409](../../evidence/week3/08-github-pages/W3-10-trang-checkin-409.jpg)
- [Evidence xác minh AWS cuối kỳ](../../evidence/week3/09-final-verification/W3-12-final-aws-verification.jpg)
