# Báo cáo tổng kết EventQR — Week 2

## 1. Tổng quan

Các yêu cầu nghiệp vụ Week 2 đã được hoàn thành và kết quả triển khai/kiểm thử được ghi lại trong Worklog cùng ảnh minh chứng. Hệ thống thực hiện tạo sự kiện, đăng ký người tham dự, phát hành vé, tạo QR có chữ ký HMAC, lưu QR trên S3, gửi email qua SNS, check-in và thống kê. Các ghi chú bảo mật, giới hạn kỹ thuật và hướng cải thiện trong báo cáo là đánh giá nâng cao, không làm thay đổi kết quả hoàn thành các mục tiêu Week 2.

Phạm vi kiểm tra gồm source Python, script triển khai/xóa, script kiểm thử concurrent, tài liệu Week 2, toàn bộ 74 ảnh JPG trong `evidence/` và sơ đồ `architecture.jpg`. Không gọi AWS, deploy/teardown hoặc chạy script có tác động dữ liệu. Không truy xuất Secret Value từ AWS; khi xem ảnh tĩnh, phát hiện một ảnh Week 1 hiển thị giá trị Secret, nội dung đó không được sao chép vào báo cáo.

### 1.1 Môi trường và định danh triển khai

| Thành phần | Thông tin |
|---|---|
| AWS Academy | Learner Lab |
| AWS Account ID | `851725565467` |
| Region | `us-east-1` (US East/N. Virginia) |
| IAM role dùng trong deploy script | `LabRole` |
| API | `eventqr-api`, ID `b0y8may98a` |
| API base URL | `https://b0y8may98a.execute-api.us-east-1.amazonaws.com` |
| S3 bucket | `eventqr-24110044-851725565467-2026` |
| SNS topic | `eventqr-ticket-notify` |
| Event đã ghi nhận | `eve00f46839a`, `Hoi thao Cloud`, capacity `100` |
| Ticket đã ghi nhận | `tk0088151e0d3f4734` |
| S3 object đã ghi nhận | `qr/eve00f46839a/tk0088151e0d3f4734.png` |

Ảnh CloudShell hiển thị account ID và AWS Region nêu trên. Ảnh email và item DynamoDB có dữ liệu định danh người nhận; ảnh QR/email có URL truy cập hoặc unsubscribe mang tính nhạy cảm. Báo cáo không chép các giá trị đó.

## 2. Cấu trúc và phạm vi Week 2

| Nhóm | Thành phần |
|---|---|
| Infrastructure | `infra/week1_setup.sh`, `infra/week1_teardown.sh`, `infra/week2_deploy.sh`, `infra/week2_teardown.sh` |
| Lambda Week 2 | `lambdas/register/lambda_function.py`, `lambdas/generate_qr/lambda_function.py`, `lambdas/checkin/lambda_function.py`, `lambdas/stats/lambda_function.py` |
| Module dùng chung | `lambdas/common/eventqr_common.py` |
| Kiểm thử | `scripts/loadtest/double_checkin.sh`; `tests/unit/` và `tests/integration/` không có test file |
| Tài liệu | `docs/week2/design.md`, `report-week2.md`, `risk.md`, `worklog.md`; 11 ghi chú trong `notes/week2/` |
| Evidence | 20 ảnh JPG trong các thư mục `evidence/week2/01-preparation/` đến `09-monitoring/` |

Source Week 2 là phần mở rộng trên nền tài nguyên Week 1. Các script Week 1 cấu hình DynamoDB/S3/SNS/Secrets Manager; deploy script Week 2 đóng gói và tạo Lambda/API. Không có thư mục `loadtest/` ở root; đường dẫn script thực tế là `scripts/loadtest/double_checkin.sh`.

## 3. Infrastructure và script

### 3.1 `infra/week2_deploy.sh`

- Nhận mã sinh viên làm tham số bắt buộc và tên S3 bucket làm tham số tùy chọn.
- Dùng STS để lấy AWS Account ID; Region khai báo là `us-east-1`; Lambda execution role tham chiếu `LabRole`.
- Tìm SNS topic và Secret ID từ cấu hình script; các Lambda nhận các environment variables như tên bảng, bucket, topic ARN, Secret ID và tên function generate QR.
- Tạo package riêng cho từng Lambda, sao chép `eventqr_common.py` vào package; cài `qrcode==7.4.2` và `pypng==0.20220715.0` cho generate-QR.
- Cấu hình runtime Python 3.12, memory 256 MB; timeout register/check-in/stats 10 giây và generate-QR 30 giây.
- Tạo hoặc cập nhật bốn Lambda. API Gateway là HTTP API, Lambda proxy payload format 2.0; CORS cho phép origin `*`.
- API mới nhận stage `$default` với auto-deploy. Script tạo integration/permission và route khi thiếu; route/integration đã tồn tại không được reconcile đầy đủ.
- Ghi API URL vào `.api_url` bằng thao tác ghi đè. Thư mục build tạm được dọn ở cuối script.
- Script không có tính idempotent hoàn chỉnh: việc tạo route được bỏ qua nếu route key đã tồn tại, ngay cả khi mapping cũ khác Lambda dự kiến.

Ảnh `W2-01-deploy.jpg` thể hiện đầu ra tạo bốn Lambda, API ID, base URL và năm routes; `W2-02-lambda-functions.jpg` hiển thị bốn function Week 2 cùng `eventqr-hello-fn`, tất cả runtime Python 3.12. `W2-03-api-routes.jpg` hiển thị các route trong API Gateway. Đây là nội dung nhìn thấy trong ảnh; các chi tiết integration không hiện trong ảnh route.

### 3.2 `infra/week2_teardown.sh`

Script xóa bốn Lambda Week 2, API `eventqr-api` và file `.api_url`. Script không xóa các tài nguyên nền Week 1 như DynamoDB, S3, SNS hoặc Secret. Teardown có tác động trực tiếp tới AWS; không được chạy trong lần kiểm tra này.

### 3.3 Script Week 1

`infra/week1_setup.sh` cấu hình các bảng, bucket, SNS topic và Secret; ghi chú Week 1 nêu DynamoDB On-demand, PITR 35 ngày cho tickets và TTL `expiresAt` trên blocklist. `infra/week1_teardown.sh` có phạm vi xóa bảng, bucket, topic và Secret; bucket được xóa cùng object và Secret dùng force-delete. Các hành vi này là căn cứ từ script Week 1, không phải trạng thái live quan sát trong ảnh Week 2.

## 4. Lambda và API

| Lambda | Route/chức năng | Input và output chính | AWS services |
|---|---|---|---|
| `eventqr-register` | `POST /events`, `POST /register` | JSON event hoặc thông tin đăng ký; trả `eventId`, hoặc `ticketId`/`qrUrl` | DynamoDB Events/Tickets; invoke generate-QR bất đồng bộ |
| `eventqr-generate-qr` | `GET /tickets/{id}/qr`; xử lý async từ register | Đọc ticket; tạo PNG, cập nhật metadata, publish SNS; GET trả redirect `302` với presigned URL | DynamoDB, Secrets Manager, S3, SNS |
| `eventqr-checkin` | `POST /checkin` | `qrPayload`, tùy chọn `gateId`; trả kết quả check-in hoặc mã lỗi | Secrets Manager, DynamoDB Tickets/Blocklist/Events |
| `eventqr-stats` | `GET /stats?eventId=...` | Query string `eventId`; trả số đăng ký, check-in, rate và counters | DynamoDB Events/Tickets GSI |

API routes theo `infra/week2_deploy.sh` và ảnh đầu ra deploy:

| Method | Route | Lambda dự kiến |
|---|---|---|
| `POST` | `/events` | `eventqr-register` |
| `POST` | `/register` | `eventqr-register` |
| `GET` | `/tickets/{id}/qr` | `eventqr-generate-qr` |
| `POST` | `/checkin` | `eventqr-checkin` |
| `GET` | `/stats` | `eventqr-stats` |

Script tạo route mới không khai báo authorizer; HTTP API mới bật CORS `AllowOrigins=["*"]`. Source Week 1 có `eventqr-hello-fn`, nhưng deploy script Week 2 không khai báo route `/hello`.

Ảnh `W2-03-api-routes.jpg` hiển thị danh sách route trong API Gateway; bộ chọn stage trên ảnh hiển thị `-`, không phải trang chi tiết stage. Các method/route trong bảng được hiển thị trong đầu ra deploy `W2-01` và khai báo trong script.

### 4.1 Input, response và lỗi theo Lambda

| Lambda | Hành vi source | Lỗi được ánh xạ trong source |
|---|---|---|
| Register | `POST /events` trả `{"eventId":...}`; `POST /register` trả `{"ticketId":...,"qrUrl":...}`. | 400 thiếu trường/JSON lỗi hoặc `startAt`/capacity không hợp lệ; 404 event không tồn tại; 409 capacity hết. Lỗi AWS khác được raise lên runtime. |
| Generate-QR | Async invoke tạo QR/S3/ticket metadata/SNS; GET QR trả `302 Location` tới presigned URL. | GET trả 404 khi ticket không có hoặc QR chưa có. Async event không có response HTTP; lỗi dịch vụ không được bắt tại handler. |
| Check-in | Nhận JSON `qrPayload`, tùy chọn `gateId`; success trả `result=OK`, ticket ID, tên và gate. | 401 payload/HMAC sai; 410 hết hạn; 403 blocklist/REVOKED; 404 ticket không tồn tại; 409 đã check-in; lỗi AWS khác được raise lên runtime. |
| Stats | Query `eventId`; trả event, registered, checkedIn, `checkInRate` và counters. | 400 thiếu `eventId`; 404 event không tồn tại; lỗi query/DynamoDB không được ánh xạ thành response nghiệp vụ riêng. |

`parse_body` trả `None` khi JSON parse lỗi; handler register trả 400 cho trường hợp đó. JSON hợp lệ nhưng không phải object, hoặc trường có kiểu không mong đợi, có thể phát sinh exception vì handler dùng `.get()`, `.strip()` và conversion trực tiếp. `int()` trên float có thể cắt phần thập phân khi nhận capacity. Generate-QR, stats và lỗi DynamoDB không điều kiện trong register/check-in không có lớp xử lý tổng quát tại handler.

### 4.2 IAM permissions theo hành vi source

| Function | AWS actions cần cho thao tác được lập trình |
|---|---|
| `eventqr-register` | DynamoDB `GetItem`, `UpdateItem`, `PutItem`; Lambda `InvokeFunction` với generate-QR; CloudWatch Logs runtime actions. |
| `eventqr-generate-qr` | DynamoDB `GetItem`, `UpdateItem`; Secrets Manager `GetSecretValue`; S3 `PutObject` và quyền đọc object tương ứng với URL; SNS `Publish`; CloudWatch Logs runtime actions. |
| `eventqr-checkin` | Secrets Manager `GetSecretValue`; DynamoDB `GetItem` cho blocklist và `UpdateItem` cho ticket/event; CloudWatch Logs runtime actions. |
| `eventqr-stats` | DynamoDB `GetItem` cho event, `Query` trên GSI tickets; CloudWatch Logs runtime actions. |

`infra/week2_deploy.sh` gắn `LabRole`; workspace không có policy document theo từng function để đối chiếu mức quyền thực tế.

## 5. DynamoDB

| Bảng/index | Key được source sử dụng | Dữ liệu/vai trò |
|---|---|---|
| `eventqr-events` | Partition key `eventId` | `name`, `venue`, `startAt`, `startEpoch`, `capacity`, `registeredCount`, `checkedInCount`, `createdAt` |
| `eventqr-tickets` | Partition key `ticketId` | `eventId`, `email`, `fullName`, `status`, `issuedAt`, `expiresAt`, QR metadata, `checkedInAt`, `gateId` |
| `eventqr-blocklist` | Partition key `ticketId` | Check-in đọc để từ chối ticket bị thu hồi |
| `eventId-index` | GSI của Tickets, partition key `eventId` | Stats query ticket theo event, có xử lý phân trang |

Source và script không mô tả sort key được sử dụng. TTL được ghi trong cấu hình Week 1 cho blocklist theo `expiresAt`; PITR 35 ngày được ghi cho tickets. Ticket `expiresAt` cũng được dùng bởi logic ứng dụng, nhưng không đồng nghĩa bảng tickets có TTL. Không có ảnh Week 2 thể hiện trang Table details/index/TTL/PITR.

Ảnh `W2-11-dynamodb-ticket-after-checkin.jpg` hiển thị kết quả `get-item` cho ticket, bao gồm `checkedInAt`, `eventId`, `expiresAt`, `gateId`, `fullName` và `email`; báo cáo chỉ trích các trường phục vụ trạng thái vé, không công bố dữ liệu cá nhân.

## 6. Luồng event và đăng ký

### 6.1 Tạo event — `POST /events`

Source nhận `name`, `venue`, `startAt`, `capacity`; kiểm tra trường bắt buộc, parse ISO 8601, tạo `eventId` dạng `ev` + 10 ký tự hex, ghi event cùng `registeredCount=0` và `checkedInCount=0`. HTTP 201 được trả khi tạo event thành công.

Ảnh `W2-04-post-events.jpg` hiển thị request với event `Hoi thao Cloud`, venue `Hoi truong A`, `startAt=2026-12-20T08:00:00+07:00`, capacity 100; response là event ID `eve00f46839a` và HTTP 201.

### 6.2 Đăng ký — `POST /register`

Source nhận `eventId`, `fullName`, `email`; đọc event, reserve capacity bằng conditional update `registeredCount < capacity`, tạo ticket `ISSUED`, sau đó invoke generate-QR bất đồng bộ. Ticket hết hạn tại `startEpoch + 24 giờ`. Reservation, put ticket và invoke không nằm trong cùng transaction; lỗi sau reservation có thể làm counter lệch. Source không triển khai idempotency/chống đăng ký trùng.

Ảnh `W2-05-post-register.jpg` hiển thị HTTP 201, Ticket ID `tk0088151e0d3f4734` và `qrUrl`. Email hiển thị trong ảnh không được chép vào báo cáo. Do QR Lambda được gọi async, HTTP 201 không chứng minh QR/email đã hoàn tất tại thời điểm response.

## 7. QR, HMAC, S3 và SNS

`eventqr_common.py` đọc Secret mặc định `eventqr/hmac-key` (có thể override qua `SECRET_ID`), tìm `kid`/`key` ở `AWSCURRENT` và `AWSPREVIOUS`, cache khóa 300 giây và dùng HMAC-SHA256 với base64url. Ảnh `evidence/07-testing/13-secrets-manager-retrieve-success.jpg` cho thấy Secret thực tế có các trường `kid` và `key` (không trích giá trị khóa); điều này khớp schema source. Ghi chú Week 1 `notes/secrets-manager.txt` mô tả `hmacKey`, nên phần ghi chú đó không khớp ảnh Secret đã chụp. Ảnh `evidence/07-testing/22-secrets-manager-rotation-status.jpg` thể hiện automatic rotation đang Disabled.

Ảnh `13-secrets-manager-retrieve-success.jpg` hiển thị giá trị khóa HMAC trong giao diện Secrets Manager. Đây là dữ liệu bí mật đã xuất hiện trong evidence; người có quyền đọc ảnh có thể lấy khóa để tạo chữ ký QR giả hợp lệ. Không sao chép giá trị vào tài liệu hoặc chat. Hướng xử lý là giới hạn quyền truy cập ảnh và thay/thu hồi khóa theo quy trình được duyệt; báo cáo này không thay đổi ảnh hoặc tài nguyên AWS.

Luồng generate-QR theo source:

1. Đọc ticket từ `eventqr-tickets`.
2. Tạo QR payload từ `ticketId.eventId.expiresAt.kid` và HMAC-SHA256 signature.
3. Tạo PNG bằng `qrcode`/PyPNG.
4. Upload S3 tại `qr/{eventId}/{ticketId}.png`.
5. Cập nhật `qrKey`, `kid`, `qrPayload` trên ticket.
6. Publish email qua SNS với ticket ID, event name và link xem QR.

Ảnh `W2-06-anh-qr.jpg` hiển thị QR trên trình duyệt. Thanh địa chỉ có URL ký; query/signature không được chép vào báo cáo. Ảnh `W2-07-s3-qr.jpg` hiển thị bucket `eventqr-24110044-851725565467-2026`, prefix event `eve00f46839a`, một PNG tên theo ticket và kích thước 573 bytes.

Ảnh `W2-08-email-ve.jpg` hiển thị email SNS với subject `[EventQR] Ve tham du su kien`, event `Hoi thao Cloud`, ticket ID và link QR. Ảnh cũng chứa dữ liệu người nhận cùng URL unsubscribe; các giá trị đó không được trích dẫn công khai.

GET `/tickets/{id}/qr` trả 404 khi ticket/QR chưa có; nếu có, source tạo presigned URL mặc định 300 giây và trả redirect `302`. Các bước S3, DynamoDB và SNS không atomic; async retry có thể lặp side effect.

## 8. Check-in và concurrency

`POST /checkin` nhận `qrPayload` và tùy chọn `gateId`. Source xác thực cấu trúc payload và HMAC; QR sai chữ ký trả 401, hết hạn 410, ticket bị blocklist/`REVOKED` 403, ticket không tồn tại 404. Conditional `UpdateItem` chỉ chuyển ticket từ `ISSUED` sang `CHECKED_IN` khi chưa có `checkedInAt`; đồng thời ghi `checkedInAt` và `gateId`. Condition fail trả 409 `ALREADY_CHECKED_IN`.

Đây là thao tác nguyên tử trên một item ticket, bảo vệ điểm quyết định chống check-in trùng. Việc tăng `checkedInCount` trên event diễn ra sau đó bằng thao tác riêng nên counter có thể lệch nếu update thứ hai lỗi.

`scripts/loadtest/double_checkin.sh` đọc `.api_url`, lấy `qrPayload` từ DynamoDB rồi gửi hai curl song song với `gate-A` và `gate-B`; script đợi tiến trình và in status/body, không tự assert PASS/FAIL. Ảnh `W2-10-double-checkin.jpg` hiển thị đúng lệnh CloudShell `bash loadtest/double_checkin.sh tk0088151e0d3f4734`, `gate-B -> HTTP 200`, `gate-A -> HTTP 409`, body `ALREADY_CHECKED_IN`, và ticket được gắn `gate-B`. Worklog dùng CloudShell path `loadtest/double_checkin.sh`; file workspace là `scripts/loadtest/double_checkin.sh`.

## 9. Statistics và CloudWatch

### 9.1 Statistics

Stats nhận `eventId` từ query string; thiếu/rỗng trả 400, event không có trả 404. Lambda đọc event, query GSI `eventId-index` có pagination, đếm ticket/check-in và tính `checkInRate` làm tròn 3 chữ số. `registered`/`checkedIn` được tính từ Tickets; counters được đọc từ Events nên có thể khác nhau.

Ảnh `W2-15-stats.jpg` hiển thị `GET /stats?eventId=eve00f46839a` trả HTTP 200:

| Trường | Giá trị |
|---|---:|
| `name` | `Hoi thao Cloud` |
| `capacity` | 100 |
| `registered` | 1 |
| `checkedIn` | 1 |
| `checkInRate` | 1.0 |
| `counters.registeredCount` | 1 |
| `counters.checkedInCount` | 1 |

Worklog ghi nhận một lần `/stats` trước đó trả HTTP 400; source trả 400 khi thiếu/rỗng `eventId`, nhưng dữ liệu request cũ không chỉ ra nguyên nhân.

### 9.2 CloudWatch

Ảnh CloudWatch thể hiện log groups `/aws/lambda/eventqr-checkin`, `eventqr-generate-qr`, `eventqr-hello-fn`, `eventqr-register`, `eventqr-stats`. Cột `retentionInDays` là `None` đối với các log group được liệt kê; log group hello hiển thị stored bytes 2385, các log group Week 2 hiển thị 0 tại thời điểm chụp.

Ảnh logs cho thấy hai log streams của `eventqr-checkin` và hai stream của `eventqr-stats`. Các nội dung Lambda REPORT nhìn thấy:

| Function | Duration | Billed Duration | Memory Size | Max Memory Used | Init Duration |
|---|---:|---:|---:|---:|---:|
| `eventqr-checkin` | 315.12 ms | 873 ms | 256 MB | 91 MB | 557.80 ms |
| `eventqr-stats` | 177.77 ms | 697 ms | 256 MB | 91 MB | 519.23 ms |

Ảnh `W2-16-cloudwatch-report.jpg` và `W2-16b-cloudwatch-report.jpg` hiển thị cùng nội dung REPORT check-in 315.12 ms. Worklog cũng ghi một giá trị 334.93 ms, không xuất hiện trong hai ảnh REPORT này. Source không cấu hình CloudWatch Metrics, alarms hoặc dashboard.

## 10. Kiểm thử và kết quả

Không có test file trong `tests/unit/` hoặc `tests/integration/`. Bộ kiểm thử tự động không được cung cấp; script concurrency là shell script thủ công và không có assert. Không chạy test suite hoặc lệnh AWS trong quá trình review.

| Tình huống | Kết quả | Căn cứ |
|---|---|---|
| Tạo event | HTTP 201, `eve00f46839a` | `evidence/week2/02-registration/W2-04-post-events.jpg` và worklog |
| Đăng ký vé | HTTP 201, ticket `tk0088151e0d3f4734`, có `qrUrl` | `evidence/week2/02-registration/W2-05-post-register.jpg` |
| Hiển thị QR | QR được hiển thị | `evidence/week2/03-qr-generation/W2-06-anh-qr.jpg` |
| Lưu S3 | Một PNG, 573 bytes, dưới prefix event | `evidence/week2/03-qr-generation/W2-07-s3-qr.jpg` |
| Email SNS | Email được nhận với ticket ID và link QR | `evidence/week2/04-sns-notification/W2-08-email-ve.jpg` |
| Check-in đồng thời | Một HTTP 200 và một HTTP 409 `ALREADY_CHECKED_IN`; `gate-B` thắng | `evidence/week2/06-concurrent-checkin/W2-10-double-checkin.jpg` |
| DynamoDB sau check-in | Có `checkedInAt`, `gateId=gate-B` | `evidence/week2/07-dynamodb/W2-11-dynamodb-ticket-after-checkin.jpg` |
| Stats | HTTP 200; registered=1, checkedIn=1, rate=1.0, counters=1 | `evidence/week2/08-statistics/W2-15-stats.jpg` |
| QR sửa đổi | HTTP 401 | Kết quả em báo cáo; source có nhánh HMAC |
| Vé hết hạn | HTTP 410 | Kết quả em báo cáo; source có nhánh thời hạn |
| Vé bị thu hồi | HTTP 403 | Kết quả em báo cáo; source kiểm tra blocklist/`REVOKED` |
| Capacity bằng 1, đăng ký tiếp | HTTP 409 | Kết quả em báo cáo; source có conditional capacity update |
| Stats lần cũ | HTTP 400 | Kết quả em báo cáo; request cũ không có trong worklog |

### Định hướng mở rộng tự động hóa kiểm thử

Các kịch bản Week 2 nêu trên đã được thực hiện và ghi nhận. Workspace hiện chưa có bộ unit/integration test tự động; `double_checkin.sh` là script kiểm thử thủ công, in kết quả nhưng không assert. Nếu tiếp tục phát triển, có thể tự động hóa thêm input lỗi, event không tồn tại, race capacity, đăng ký lặp, lỗi dịch vụ, retry/idempotency, phân trang stats và kiểm thử tải. Đây là cơ hội nâng cao chất lượng sau khi hoàn thành Week 2.

## 11. Bảo mật và rủi ro kỹ thuật

1. **API access:** deploy script không thêm authorizer; CORS `*` trên API mới. Source không có xác thực người tổ chức/nhân viên cổng.
2. **IAM:** deploy script tham chiếu `LabRole`; policy chi tiết không nằm trong workspace. Cần duy trì least privilege cho DynamoDB, S3, SNS, Secrets Manager và Lambda invoke.
3. **Input:** source kiểm tra một số trường nhưng không áp dụng schema/type validation đồng nhất; cần kiểm soát type/range và nội dung chuỗi.
4. **Capacity/idempotency:** reserve counter trước khi put ticket; không có idempotency key hoặc duplicate registration guard. Lỗi giữa các bước làm counter lệch.
5. **Async QR/SNS:** đăng ký trả 201 trước khi QR/email hoàn tất; không có transaction/outbox bù trừ giữa ticket, S3, metadata và SNS.
6. **Concurrency:** conditional update ticket ngăn check-in trùng nguyên tử; counter event tăng ở thao tác riêng.
7. **Secret/HMAC:** source và ảnh Secret cùng thể hiện schema `kid`/`key`; ghi chú Week 1 dùng `hmacKey`; ảnh Secrets Manager cũng hiển thị giá trị khóa, và automatic rotation đang Disabled.
8. **Evidence exposure:** ảnh Week 1 `evidence/07-testing/13-secrets-manager-retrieve-success.jpg` để lộ Secret Value; ảnh email hiển thị người nhận/unsubscribe URL, ảnh QR hiển thị URL có chữ ký, ảnh DynamoDB hiển thị dữ liệu người tham dự. Các giá trị cụ thể không được sao chép vào báo cáo.
9. **Sơ đồ và phạm vi triển khai:** `architecture.jpg` có các thành phần revoke/rotate-key và cảnh báo CloudWatch→SNS; các Lambda/route đó không có trong source hoặc deploy script Week 2 đã kiểm tra. Sơ đồ cần được hiểu là kiến trúc mục tiêu, không phải inventory triển khai Week 2.
10. **CloudWatch retention:** ảnh `describe-log-groups` hiển thị `retentionInDays=None`; workspace không có cấu hình alarm/dashboard.
11. **Teardown:** Week 1 teardown xóa persistent resources; Week 2 teardown xóa bốn Lambda/API và `.api_url`. Phạm vi cần được phân biệt trước thao tác vận hành.

## 12. Tài liệu và minh chứng đã đối chiếu

Đã đọc các file `infra/week1_setup.sh`, `infra/week1_teardown.sh`, `infra/week2_deploy.sh`, `infra/week2_teardown.sh`, bốn Lambda Week 2, `eventqr_common.py`, `scripts/loadtest/double_checkin.sh`, 11 notes Week 2 và tài liệu trong `docs/week2/`.

Toàn bộ 20 ảnh được mở và đối chiếu nội dung:

| Nhóm ảnh | Nội dung quan sát |
|---|---|
| `01-preparation/W2-00b`, `W2-00c` | AWS Console/Region và đầu ra STS; ảnh chứa định danh tài khoản/người dùng |
| `01-preparation/W2-01` đến `W2-03` | Deploy output, danh sách Lambda, API routes |
| `02-registration/W2-04`, `W2-05` | HTTP 201 tạo event và đăng ký |
| `03-qr-generation/W2-06`, `W2-07` | QR hiển thị và object S3 |
| `04-sns-notification/W2-08` | Email SNS nhận được |
| `05-checkin/W2-09` | Chuẩn bị biến API/event/ticket |
| `06-concurrent-checkin/W2-10` | Kết quả 200/409 của hai request |
| `07-dynamodb/W2-11` | Item ticket sau check-in |
| `08-statistics/W2-15-stats` | JSON response stats HTTP 200 |
| `09-monitoring/W2-12` đến `W2-16b` | Log groups/streams, Lambda REPORT; hai ảnh W2-16 có cùng nội dung hiển thị |

Các nhóm ảnh Week 1 còn lại cũng được xem trực tiếp: account/role/Region; S3 bucket, public access block, encryption, tags, upload/download và presigned URL (URL hết hạn trả AccessDenied); DynamoDB event/ticket/GSI/blocklist/TTL/PITR; SNS publish và email; Secret metadata/schema/rotation; Lambda hello và API `GET /hello` trả JSON HTTP 200; CloudWatch invocation; cost dashboard hiển thị `$0.01` ở Current month tại thời điểm chụp. `architecture.jpg` vẽ thêm `revoke`, `rotate-key` và alarm notification; đó là phần thiết kế, không có Lambda/route tương ứng trong source Week 2. API Week 1 `eventqr-http-api`/`w08d2h7wu9` và `/hello` tách biệt với API Week 2 `eventqr-api`/`b0y8may98a`.

Các link ảnh trong tài liệu trỏ tới file hiện hữu. Mô tả ảnh được đối chiếu với nội dung nhìn thấy; dữ liệu cá nhân, Secret Value và URL có quyền truy cập không được chép vào báo cáo. Riêng ảnh Secret có giá trị khóa hiển thị: không phát hành ảnh này ra ngoài nhóm có quyền, và thay khóa theo quy trình quản trị phù hợp.

## 13. Đánh giá kỹ thuật và hướng cải thiện

Các hạng mục dưới đây là rủi ro vận hành hoặc cải tiến kiến trúc được giữ lại để định hướng phát triển. Chúng không phải yêu cầu nghiệp vụ còn thiếu của Week 2; các kết quả hoàn thành được liệt kê ở mục 10.
| Mức | Vấn đề | Thành phần/vị trí | Ảnh hưởng | Hướng xử lý |
|---|---|---|---|---|
| CRITICAL | Ảnh chụp Secret Manager hiển thị giá trị khóa HMAC | `evidence/07-testing/13-secrets-manager-retrieve-success.jpg` | Người đọc được ảnh có thể dùng khóa để tạo QR giả có chữ ký hợp lệ; rotation đang Disabled theo ảnh `22-secrets-manager-rotation-status.jpg` | Hạn chế quyền truy cập evidence; thay/thu hồi khóa theo quy trình được duyệt; không đưa giá trị vào bản báo cáo |
| HIGH | API không khai báo authorizer; CORS origin `*` | `infra/week2_deploy.sh` | Endpoint có thể truy cập công khai, phụ thuộc kiểm soát khác ngoài source | Thiết kế authn/authz, giới hạn CORS và quyền theo vai trò |
| HIGH | Counter capacity được tăng trước khi ticket được ghi | `lambdas/register/lambda_function.py` | Ghi ticket lỗi có thể làm mất capacity và sai số liệu | Dùng transaction/idempotency hoặc cơ chế bù trừ |
| HIGH | Ảnh evidence lộ email/unsubscribe URL và QR URL ký | `evidence/week2/04-sns-notification/W2-08-email-ve.jpg`, `evidence/week2/03-qr-generation/W2-06-anh-qr.jpg`, `evidence/week2/07-dynamodb/W2-11-dynamodb-ticket-after-checkin.jpg` | Rò rỉ thông tin cá nhân/link có quyền truy cập | Giữ bản gốc có kiểm soát; tạo bản redacted cho chia sẻ theo quy trình được duyệt |
| HIGH | Ticket update và event counter update không atomic | `lambdas/checkin/lambda_function.py` | `checkedInCount` có thể khác số ticket thực tế | Reconcile hoặc thiết kế update idempotent/transactional |
| MEDIUM | Thiếu idempotency và duplicate registration guard | `lambdas/register/lambda_function.py` | Retry có thể tạo nhiều ticket cho cùng người tham dự | Thêm khóa idempotency/định danh đăng ký theo yêu cầu nghiệp vụ |
| MEDIUM | QR/S3/ticket/SNS là các side effect tách rời | `lambdas/generate_qr/lambda_function.py` | Retry có thể lặp publish hoặc để object/ticket metadata lệch | Thiết kế trạng thái tác vụ, retry có kiểm soát và xử lý bù |
| MEDIUM | Stats query GSI eventual consistency, counters có thể drift | `lambdas/stats/lambda_function.py` | Kết quả ngay sau update có thể trễ/khác counters | Ghi rõ semantics, đối soát theo ticket records |
| MEDIUM | Log groups hiển thị retention `None`; không thấy alarm/dashboard | Evidence CloudWatch, workspace config | Log lưu không thời hạn cấu hình và thiếu cảnh báo chủ động | Chọn retention phù hợp, triển khai metric filters/alarms |
| LOW | Script concurrent chỉ in output, không assert | `scripts/loadtest/double_checkin.sh` | Kết quả PASS/FAIL phụ thuộc đọc thủ công | Thêm assert trên status/body khi xây dựng test automation |
| INFO | Worklog ghi Duration 334.93 ms nhưng hai ảnh REPORT check-in hiển thị 315.12 ms | `docs/week2/worklog.md`, ảnh `W2-16`, `W2-16b` | Chênh lệch ghi chép giữa worklog và ảnh | Giữ nguồn tách biệt; chỉ cập nhật số khi có output gốc tương ứng |
| MEDIUM | Sơ đồ kiến trúc có Lambda revoke/rotate-key và CloudWatch→SNS alarm không có trong source/deploy Week 2 | `architecture.jpg`, `lambdas/`, `infra/week2_deploy.sh` | Có thể bị hiểu nhầm là tính năng đã triển khai | Ghi rõ đây là kiến trúc mục tiêu; chỉ cập nhật sơ đồ khi cấu hình được triển khai |
| INFO | Ghi chú Week 1 Secret field `hmacKey` khác schema `kid`/`key` nhìn thấy trong ảnh Secret và được source Week 2 đọc | `notes/secrets-manager.txt`, `evidence/07-testing/13-secrets-manager-retrieve-success.jpg`, `lambdas/common/eventqr_common.py` | Ghi chú cũ không phản ánh schema của ảnh triển khai | Cập nhật mô tả schema mà không đưa giá trị khóa vào tài liệu |

## 14. Kết luận

Week 2 đã hoàn thành các yêu cầu nghiệp vụ và triển khai được ghi trong scope: tạo event/đăng ký HTTP 201, QR và S3, email SNS, check-in đồng thời một HTTP 200/một HTTP 409, cập nhật ticket và stats HTTP 200. Conditional write trên ticket bảo vệ chống check-in trùng ở cấp item. Đánh giá cũng ghi nhận các cơ hội cải thiện về bảo vệ API, nhất quán counter/idempotency, thao tác bất đồng bộ và monitoring; chúng là định hướng phát triển chứ không phủ định kết quả Week 2. Ảnh Week 1 chứa giá trị khóa HMAC là vấn đề bảo vệ dữ liệu cần xử lý theo quy trình quản trị.

Các thành phần có thể tái sử dụng cho giai đoạn kế tiếp gồm bốn Lambda, module chung, API base URL, các bảng/event/ticket và kịch bản concurrency. Định hướng sau Week 2: bảo vệ evidence/khóa HMAC, bổ sung authn/authz, tăng tính idempotent và nhất quán counter, tự động hóa assertions, rồi hoàn thiện retention/metrics/alarms nếu cần theo yêu cầu vận hành.
