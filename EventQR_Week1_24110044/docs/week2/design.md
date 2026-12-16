# Thiết kế kỹ thuật EventQR — Week 2

## 1. Tổng quan

EventQR là một hệ thống duy nhất được phát triển qua nhiều giai đoạn. Week 1 chuẩn bị các tài nguyên nền tảng AWS; Week 2 đã hoàn thành và ghi nhận luồng tạo sự kiện, đăng ký người tham dự, phát hành vé, tạo QR, gửi email, check-in và thống kê.

Tài liệu này mô tả kiến trúc đã triển khai dựa trên source Week 2 trong `lambdas/`, `infra/week2_deploy.sh`, Worklog và ảnh kết quả. Các giới hạn kỹ thuật và đề xuất nâng cao được phân biệt với các mục tiêu Week 2 đã hoàn thành. Đường dẫn ảnh và bảng kết quả chi tiết nằm trong [báo cáo tổng kết](./report-week2.md).

## 2. Mục tiêu Week 2

- Tạo sự kiện và giới hạn số vé theo sức chứa.
- Đăng ký người tham dự và phát hành Ticket ID.
- Ký nội dung vé bằng HMAC, tạo ảnh QR và lưu ảnh trong S3.
- Gửi email chứa liên kết xem QR qua SNS.
- Xác thực QR khi check-in và ngăn sử dụng vé lặp bằng DynamoDB conditional write.
- Cung cấp thống kê đăng ký và check-in theo sự kiện.
- Dùng chung module cho cấu hình AWS, truy cập DynamoDB, đọc khóa HMAC và định dạng HTTP response.

## 3. Kiến trúc tổng thể

```mermaid
flowchart LR
    U[Người tổ chức / người tham dự / nhân viên cổng]
    API[API Gateway HTTP API<br/>eventqr-api]
    REG[Lambda eventqr-register]
    QR[Lambda eventqr-generate-qr]
    CHECK[Lambda eventqr-checkin]
    STATS[Lambda eventqr-stats]
    HELLO[Lambda eventqr-hello-fn<br/>kiểm tra Week 1]
    EVENTS[(DynamoDB<br/>eventqr-events)]
    TICKETS[(DynamoDB<br/>eventqr-tickets)]
    BLOCK[(DynamoDB<br/>eventqr-blocklist)]
    S3[(S3<br/>QR_BUCKET)]
    SNS[SNS<br/>TOPIC_ARN]
    SM[Secrets Manager<br/>SECRET_ID]
    CW[CloudWatch Logs]

    U --> API
    API -->|POST /events| REG
    API -->|POST /register| REG
    API -->|GET /tickets/{id}/qr| QR
    API -->|POST /checkin| CHECK
    API -->|GET /stats| STATS
    API -. Week 1 route nếu còn được giữ .-> HELLO

    REG -->|đọc event, reserve capacity| EVENTS
    REG -->|ghi ticket ISSUED| TICKETS
    REG -. invoke bất đồng bộ .-> QR
    QR -->|đọc / cập nhật QR metadata| TICKETS
    QR -->|ghi PNG| S3
    QR -->|publish email| SNS
    QR -->|đọc khóa hiện hành| SM
    CHECK -->|đọc blocklist| BLOCK
    CHECK -->|conditional update trạng thái vé| TICKETS
    CHECK -->|tăng checkedInCount| EVENTS
    CHECK -->|đọc khóa theo kid| SM
    STATS -->|đọc event| EVENTS
    STATS -->|query GSI eventId-index| TICKETS
    REG --> CW
    QR --> CW
    CHECK --> CW
    STATS --> CW
```

`CloudWatch Logs` là nơi AWS Lambda ghi stdout/stderr theo runtime; source có một số `print` trong luồng QR, không tự cấu hình alarm/dashboard. `infra/week2_deploy.sh` tạo các route và integration nếu chưa có; script không cập nhật integration của route đã tồn tại và không thêm authorizer vào các route mới.

Sơ đồ tổng quan trong [architecture.jpg](../../architecture.jpg) là sơ đồ kiến trúc mục tiêu, không phải inventory triển khai Week 2: hình có thêm Lambda/route revoke, Lambda rotate-key và luồng CloudWatch alarm sang SNS. Các thành phần này không có trong bộ Lambda hoặc `infra/week2_deploy.sh` được kiểm tra. API `eventqr-http-api` với route `/hello` trên sơ đồ/evidence thuộc Week 1, khác API nghiệp vụ Week 2 `eventqr-api`.

## 4. Dịch vụ AWS và trách nhiệm

| Thành phần | Vai trò trong Week 2 | Căn cứ / điều kiện |
|---|---|---|
| API Gateway HTTP API | Nhận các route HTTP và chuyển event đến Lambda tương ứng. | Source deploy khai báo API `eventqr-api` và routes bên dưới; em báo cáo API đã triển khai. |
| AWS Lambda | Chạy handler tạo sự kiện/đăng ký, sinh QR/gửi SNS, check-in, thống kê. | Source nằm trong `lambdas/*/lambda_function.py`; script deploy cấu hình Python 3.12 và timeout/memory; cấu hình thực tế phụ thuộc deployment. |
| DynamoDB | Lưu events, tickets và blocklist. | Tên bảng mặc định ở `lambdas/common/eventqr_common.py`; bảng Tickets có GSI `eventId-index` theo source stats. |
| Amazon S3 | Lưu PNG QR theo event/ticket và cấp truy cập tạm thời qua presigned URL. | Source lấy bucket từ `QR_BUCKET`; em cung cấp bucket `eventqr-24110044-851725565467-2026`; object key trong `generate_qr/lambda_function.py`. |
| Amazon SNS | Phát thông báo email cho subscriber của topic. | Source đọc ARN từ `TOPIC_ARN`; topic được ghi nhận trong Week 1 là `eventqr-ticket-notify`. Code publish sau khi tạo ảnh và cập nhật metadata QR; em báo cáo đã nhận email. |
| AWS Secrets Manager | Cấp khóa HMAC cho việc ký/xác minh QR. | `SECRET_ID` mặc định `eventqr/hmac-key`; source yêu cầu JSON có trường `kid` và `key`. Ảnh Secret cho thấy schema này và automatic rotation Disabled; giá trị khóa không được chép vào tài liệu. |
| CloudWatch Logs | Lưu log do Lambda runtime thu thập. | Ảnh hiển thị hai log streams cho check-in/stats và các REPORT values; `retentionInDays` hiển thị `None`. Workspace không có cấu hình alarm/dashboard. |
| AWS Academy Learner Lab | Môi trường thực hành với thông tin xác thực/role tạm thời và giới hạn quyền. | Worklog/evidence ghi nhận sử dụng Learner Lab/CloudShell; deploy script tham chiếu `LabRole`. |

## 5. API và Lambda

`infra/week2_deploy.sh` khai báo route mapping sau; ảnh deploy và Worklog ghi nhận API đã triển khai:

| Method và route | Lambda tích hợp theo source/deploy | Mục đích |
|---|---|---|
| `POST /events` | `eventqr-register` | Tạo event. |
| `POST /register` | `eventqr-register` | Đăng ký và phát hành vé. |
| `GET /tickets/{id}/qr` | `eventqr-generate-qr` | Tạo presigned URL mới và trả redirect `302`. |
| `POST /checkin` | `eventqr-checkin` | Xác minh QR và cập nhật check-in. |
| `GET /stats` | `eventqr-stats` | Trả thống kê; cần query parameter `eventId`. |

Source Week 1 còn có `eventqr-hello-fn`; `infra/week2_deploy.sh` không khai báo route `/hello`.

## 6. Mô hình dữ liệu

| Bảng | Khóa được source sử dụng | Thuộc tính nghiệp vụ đọc/ghi trong source |
|---|---|---|
| `eventqr-events` | Partition key `eventId` | `name`, `venue`, `startAt`, `startEpoch`, `capacity`, `registeredCount`, `checkedInCount`, `createdAt`. |
| `eventqr-tickets` | Partition key `ticketId` | `eventId`, `email`, `fullName`, `status`, `issuedAt`, `expiresAt`, `qrKey`, `kid`, `qrPayload`, `checkedInAt`, `gateId`. |
| `eventqr-blocklist` | Partition key `ticketId` | Được check-in Lambda đọc để từ chối vé bị thu hồi. |
| GSI `eventId-index` | Partition key `eventId` trên `eventqr-tickets` | Dùng để đếm vé theo event trong Lambda stats. |

Trong source đã kiểm tra, không có truy vấn sử dụng sort key; không có sort key nào được mô tả. `infra/week1_setup.sh`/hồ sơ Week 1 ghi TTL `expiresAt` cho blocklist và PITR 35 ngày cho tickets; không có căn cứ rằng bảng tickets có TTL. Thuộc tính ticket `expiresAt` được dùng bởi logic ứng dụng, không tự động xác nhận cấu hình DynamoDB TTL. Check-in Lambda tự so sánh `exp` trong QR với thời gian hiện tại.

## 7. Luồng tạo sự kiện

1. Client gửi `POST /events` với `name`, `startAt`, `venue`, `capacity`.
2. Register Lambda kiểm tra trường bắt buộc, parse `startAt` bằng ISO 8601, chuyển thời gian không có timezone sang UTC và yêu cầu `capacity` là số nguyên dương.
3. Lambda sinh `eventId`, lưu event vào `eventqr-events` với hai bộ đếm bằng 0.
4. Handler trả HTTP 201 cùng `eventId`.

Source: [register Lambda](../../lambdas/register/lambda_function.py), hàm `create_event`.

## 8. Luồng đăng ký và tạo vé

1. Client gửi `POST /register` gồm `eventId`, `email`, `fullName`.
2. Register Lambda đọc event từ `eventqr-events`; nếu không tìm thấy thì trả 404.
3. Lambda tăng `registeredCount` bằng `UpdateItem` với điều kiện `registeredCount < capacity`. Khi điều kiện thất bại, trả 409.
4. Lambda sinh `ticketId`, ghi vé trạng thái `ISSUED` vào `eventqr-tickets`. `expiresAt` được đặt thành `startEpoch + 24 giờ`.
5. Lambda tạo URL `/tickets/{ticketId}/qr`, gọi generate-QR Lambda bất đồng bộ và trả 201 với `ticketId`, `qrUrl`.

Do invocation bất đồng bộ, HTTP 201 chỉ xác nhận request đăng ký đã đi qua phần xử lý đồng bộ; nó không tự chứng minh tác vụ QR/SNS phía sau đã hoàn thành.

## 9. Luồng QR, S3 và SNS

1. Generate-QR Lambda đọc ticket bằng `ticketId`.
2. Module chung đọc Secret version `AWSCURRENT` (và `AWSPREVIOUS` nếu có), lấy `kid` và `key`.
3. Payload ký là `ticketId.eventId.expiresAt.kid`; chữ ký HMAC-SHA256 được mã hóa base64url và nối thành QR text.
4. Lambda tạo ảnh PNG, ghi vào S3 theo key `qr/{eventId}/{ticketId}.png`.
5. Lambda cập nhật `qrKey`, `kid`, `qrPayload` trong item vé.
6. Lambda publish email qua SNS, gồm tên event, Ticket ID và link API xem QR.
7. Khi gọi `GET /tickets/{id}/qr`, Lambda đọc `qrKey`, tạo presigned URL mới (mặc định 300 giây) và trả redirect 302.

Các lỗi giữa các thao tác S3, DynamoDB và SNS không nằm trong một transaction chung. Cần quan sát log và trạng thái ticket/object khi một bước lỗi; source không triển khai bù trừ hoặc retry nghiệp vụ rõ ràng.

## 10. Luồng check-in và chống trùng

1. Client gửi `POST /checkin` với `qrPayload`, tùy chọn `gateId`.
2. Check-in Lambda yêu cầu QR có cấu trúc 5 phần; xác minh HMAC bằng khóa tương ứng `kid`.
3. Lambda từ chối chữ ký/QR không hợp lệ (401), QR hết hạn (410), hoặc ticket bị blocklist/đã ở trạng thái `REVOKED` (403).
4. Lambda cập nhật `eventqr-tickets` từ `ISSUED` sang `CHECKED_IN` đồng thời ghi `checkedInAt` và `gateId`, chỉ khi `status=ISSUED` và chưa có `checkedInAt`.
5. Request thắng điều kiện trả 200; request cạnh tranh gặp `ConditionalCheckFailedException` và trả 409 `ALREADY_CHECKED_IN`.
6. Sau khi cập nhật vé thành công, Lambda tăng `checkedInCount` trên event và trả kết quả.

Conditional update DynamoDB là điểm bảo vệ nguyên tử chống check-in trùng. Việc tăng counter event là thao tác riêng sau cập nhật ticket, nên lỗi ở bước sau có thể làm counter khác số vé thực tế.

## 11. Thống kê

Client gọi `GET /stats?eventId=<eventId>`. Stats Lambda chỉ đọc `eventId` trong `queryStringParameters`; thiếu/rỗng giá trị trả 400. Lambda đọc event theo PK `eventId`, sau đó query GSI `eventId-index` để đếm tổng vé và vé có `status=CHECKED_IN`, có xử lý phân trang qua `LastEvaluatedKey`.

Response gồm `eventId`, `name`, `capacity`, `registered`, `checkedIn`, `checkInRate` và các counter đã lưu trên event. Kết quả được ghi nhận cho `eve00f46839a` là HTTP 200, `registered=1`, `checkedIn=1`, `checkInRate=1.0`, counters bằng 1. `registered`/`checkedIn` được tính từ Tickets; `counters` được đọc từ Events nên hai nhóm số liệu có thể lệch nếu các thao tác cập nhật nhiều bước không hoàn tất đồng bộ.

## 12. Module dùng chung, cấu hình và dependencies

- `eventqr_common.py` tạo DynamoDB resource và Secrets Manager client; cung cấp table handles, HMAC, `resp`, `parse_body`, `api_base`.
- `infra/week2_deploy.sh` sao chép `eventqr_common.py` vào từng package; với `eventqr-generate-qr`, cài `qrcode==7.4.2` và `pypng==0.20220715.0`.
- Biến môi trường được đọc trong source: `AWS_REGION` (mặc định `us-east-1`), `EVENTS_TABLE`, `TICKETS_TABLE`, `BLOCKLIST_TABLE`, `SECRET_ID`, `GENERATE_QR_FN`, `QR_BUCKET`, `TOPIC_ARN`, `PRESIGN_SECONDS`.
- Script deploy cấu hình Python 3.12; `eventqr-register`, `eventqr-checkin` và `eventqr-stats` có timeout 10 giây/256 MB, `eventqr-generate-qr` 30 giây/256 MB.
- Lambda runtime cung cấp AWS SDK theo môi trường thực thi; package bổ sung `qrcode`/`pypng` được cài bởi script. Không có dependency manifest độc lập trong workspace.
- `parse_body` xử lý JSON body và `isBase64Encoded`; stats không dùng body mà lấy query string.

## 13. Giả định và điều kiện kỹ thuật

- API Gateway là HTTP API và event Lambda có `routeKey`, `requestContext`, `queryStringParameters`, `pathParameters` theo cấu trúc mà source sử dụng.
- API base URL được dựng từ `requestContext.domainName`; URL trả về trong kết quả đăng ký dựa trên domain của request.
- Tên bảng, GSI, key schema, environment variables, Lambda names, SNS ARN, S3 bucket và Secret ID phải khớp deployment thực tế.
- Script deploy tạo API mới với stage `$default` auto-deploy và CORS `AllowOrigins=["*"]`; không cấu hình authorizer cho routes được tạo. Route/API có sẵn có thể không được script cập nhật.
- IAM role của Lambda cần quyền tối thiểu phù hợp với từng dịch vụ; workspace không chứa policy để xác minh.
- Secret phải có cấu trúc tương thích với `kid`/`key` mà source đọc. Ảnh `evidence/07-testing/13-secrets-manager-retrieve-success.jpg` chứa Secret Value hiển thị; ảnh cần được giới hạn quyền đọc và không được phát hành công khai. Không ghi Secret Value vào log hoặc tài liệu.
- Ảnh `evidence/07-testing/22-secrets-manager-rotation-status.jpg` cho thấy automatic rotation Disabled. Sơ đồ `architecture.jpg` vẽ thêm tính năng rotate-key/revoke và alarm notification nhưng source/deploy Week 2 không triển khai các thành phần này.
- AWS Academy Learner Lab có thể giới hạn quyền, thời gian tồn tại và credential; không giả định tài nguyên tồn tại vĩnh viễn.
- Kết quả triển khai/kiểm thử trong báo cáo được phân biệt theo source, worklog và thông tin em cung cấp.
