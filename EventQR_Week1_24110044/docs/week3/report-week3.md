# Báo cáo tổng kết EventQR — Week 3

## Mục lục

- [Báo cáo tổng kết EventQR — Week 3](#báo-cáo-tổng-kết-eventqr--week-3)
  - [Mục lục](#mục-lục)
  - [1. Mục tiêu và phạm vi](#1-mục-tiêu-và-phạm-vi)
  - [2. Môi trường và tài nguyên AWS](#2-môi-trường-và-tài-nguyên-aws)
  - [3. Triển khai](#3-triển-khai)
  - [4. Quy trình smoke test](#4-quy-trình-smoke-test)
  - [5. Kết quả kiểm thử](#5-kết-quả-kiểm-thử)
    - [Kết quả smoke test tổng hợp](#kết-quả-smoke-test-tổng-hợp)
  - [6. Rà soát bảo mật HMAC](#6-rà-soát-bảo-mật-hmac)
  - [7. Minh chứng](#7-minh-chứng)
  - [8. Kết quả theo ngày](#8-kết-quả-theo-ngày)
    - [8.1. Ngày 21/12/2026](#81-ngày-21122026)
    - [8.2. Ngày 22/12/2026](#82-ngày-22122026)
    - [8.3. Ngày 23/12/2026](#83-ngày-23122026)
    - [8.4. Ngày 24/12/2026](#84-ngày-24122026)
  - [9. Kết luận](#9-kết-luận)
  - [10. Tài liệu liên quan](#10-tài-liệu-liên-quan)

## 1. Mục tiêu và phạm vi

Week 3 kiểm tra các luồng nghiệp vụ EventQR, bổ sung giám sát và vận hành, rồi xác minh trạng thái AWS ở lần kiểm tra cuối ngày 24/12/2026. Môi trường là AWS Academy Learner Lab, Region `us-east-1`; không phải AWS account cá nhân.

Kết quả tổng hợp smoke test do em cung cấp là 18 PASS, 0 FAIL. Các bằng chứng hiện có được dẫn theo từng luồng bên dưới. Repository không có thư mục `tests/` hoặc test runner chứa đủ 18 trường hợp; vì vậy báo cáo phân biệt kết quả tổng hợp được cung cấp với những response/evidence có thể đối chiếu trực tiếp trong workspace. Worklog giữ nguyên các thời lượng đã ghi.

## 2. Môi trường và tài nguyên AWS

| Thành phần | Giá trị |
|---|---|
| Sinh viên | Vạn Thành Phát |
| MSSV | `24110044` |
| AWS Account ID | `851725565467` |
| AWS Region | `us-east-1` (US East/N. Virginia) |
| Môi trường | AWS Academy Learner Lab |
| IAM role | Execution role theo deploy script: `LabRole`; caller assumed role trong ảnh: `voclabs` |
| API | `eventqr-api` |
| API ID | `b0y8may98a` |
| API endpoint | `https://b0y8may98a.execute-api.us-east-1.amazonaws.com` |
| S3 bucket | `eventqr-24110044-851725565467-2026` |
| Secrets Manager secret ID | `eventqr/hmac-key` |
| SNS topic | `eventqr-ticket-notify` |
| Event kiểm thử | `EventQR Week 3 - Phat Test`, ID `ev3d3c1a05ee`, bắt đầu `2026-12-22T08:00:00+07:00`, địa điểm `Hoi truong A`, capacity `20` |
| Ticket kiểm thử | `tkc4dd8e843acc4ec6`, người đăng ký `Van Thanh Phat`, `kid=v1` |


Tại lần xác minh ngày 24/12/2026, 6/6 Lambda có State `Active`, LastUpdateStatus `Successful` và runtime Python 3.12: `eventqr-register`, `eventqr-generate-qr`, `eventqr-checkin`, `eventqr-stats`, `eventqr-revoke` và `eventqr-hello-fn`. Xem [W3-12 final AWS verification](../../evidence/week3/09-final-verification/W3-12-final-aws-verification.jpg).

## 3. Triển khai

Trong AWS CloudShell, đã chuẩn bị thư mục và biến môi trường rồi triển khai:

```bash
cd ~/eventqr
export AWS_DEFAULT_REGION=us-east-1
export AWS_PAGER=""
bash infra/week2_deploy.sh 24110044 eventqr-24110044-851725565467-2026
```

Ảnh triển khai hiển thị script hoàn tất, API endpoint và năm route. Script cập nhật bốn Lambda Python 3.12 và API HTTP API `eventqr-api` (ID `b0y8may98a`). Đây là cập nhật source Week 2 ngày 21/12; các hạng mục CloudWatch, revoke ticket và HMAC rotation được ghi ở phần kết quả các ngày tương ứng.

| Lambda | Vai trò trong source |
|---|---|
| `eventqr-register` | Tạo event và đăng ký ticket |
| `eventqr-generate-qr` | Ký/tạo QR, lưu S3, publish SNS; phục vụ redirect URL QR |
| `eventqr-checkin` | Xác minh QR và cập nhật trạng thái check-in |
| `eventqr-stats` | Trả số đăng ký, check-in và counters |
| `eventqr-revoke` | Thu hồi ticket; được xác minh qua evidence và kiểm thử API Week 3 |
| `eventqr-hello-fn` | Lambda hiện diện trong inventory AWS cuối kỳ; không nằm trong 4 Lambda nghiệp vụ chính của API ở bảng route |

Routes được hiển thị trong ảnh deploy:

| Method | Route |
|---|---|
| `POST` | `/events` |
| `POST` | `/register` |
| `POST` | `/checkin` |
| `GET` | `/tickets/{id}/qr` |
| `GET` | `/stats` |
| `POST` | `/tickets/{id}/revoke` |

Năm route đầu được hiển thị trong ảnh triển khai `infra/week2_deploy.sh`. Route revoke được bổ sung/xác minh riêng trong Week 3; không quy route này cho script triển khai Week 2. 

## 4. Quy trình smoke test

Các luồng nghiệp vụ được kiểm tra qua API và AWS CloudShell. Không tìm thấy `tests/smoke_test.sh` hoặc suite 18 trường hợp trong repository.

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
| Đăng ký vé | HTTP 201; ticket `tkc4dd8e843acc4ec6`; email subscription nhận thông báo; người đăng ký `Van Thanh Phat`; trạng thái ban đầu `ISSUED`, `kid=v1`; QR truy cập qua `GET /tickets/{id}/qr` | `W3-02-register-ticket.jpg` hiển thị request và HTTP/2 201; ID/trạng thái theo kết quả được cung cấp |
| QR trên S3 | `qr/ev3d3c1a05ee/tkc4dd8e843acc4ec6.png`, `image/png`, 566 bytes; `head-object` trả metadata, `AES256` | `W3-03-verify-qr-s3.jpg` |
| SNS email | Email thông báo vé đã được nhận tại subscription đã xác nhận | `W3-04-sns-email.jpg`; ảnh hiển thị thông tin người nhận và unsubscribe URL |
| Check-in | API HTTP 200; DynamoDB: `status=CHECKED_IN`, `gateId=gate-A`, có `checkedInAt` | `W3-05-checkin-success.jpg` hiển thị request và HTTP/2 200; các trường DynamoDB theo kết quả kiểm tra được cung cấp |
| Statistics | HTTP 200; `capacity=20`, `registered=1`, `checkedIn=1`, `checkInRate=1.0`, `registeredCount=1`, `checkedInCount=1` | `W3-06-event-statistics.jpg` hiển thị response JSON |

### Kết quả smoke test tổng hợp

Danh sách dưới đây trình bày từng trường hợp trong kết quả tổng hợp được cung cấp. PASS/HTTP của các trường hợp không có response riêng được ghi nhận theo tổng kết đó; source code chỉ được dùng để mô tả hành vi được lập trình, không thay thế bằng chứng chạy test. Khi không có command nguyên văn, báo cáo nêu rõ thay vì dựng lại lệnh.

#### 1. Tạo sự kiện
**Mục đích:** Kiểm tra API tạo một sự kiện với dữ liệu hợp lệ.

**Lệnh thực hiện:** Lệnh được ghi nguyên văn trong CloudShell:

```bash
API="https://b0y8may98a.execute-api.us-east-1.amazonaws.com"
curl -i -X POST "$API/events" \
  -H "Content-Type: application/json" \
  -d '{"name":"EventQR Week 3 - Phat Test","startAt":"2026-12-22T08:00:00+07:00","venue":"Hoi truong A","capacity":20}'
```

**Kết quả:** PASS — HTTP 201.

**Bằng chứng:** [W3-01 — tạo sự kiện](../../evidence/week3/02-smoke-test/W3-01-create-event.jpg).

**Nhận xét:** Ảnh thể hiện request và HTTP 201. Source lưu sự kiện cùng capacity và các bộ đếm ban đầu.

#### 2. Thiếu dữ liệu sự kiện
**Mục đích:** Kiểm tra từ chối yêu cầu tạo sự kiện thiếu trường bắt buộc.

**Lệnh thực hiện:** Lệnh chi tiết không được lưu trong ghi chú hiện có.

**Kết quả:** PASS — HTTP 400 theo tổng kết kiểm thử được cung cấp. Source trả 400 khi thiếu trường bắt buộc hoặc dữ liệu không hợp lệ.

**Nhận xét:** Kết quả phù hợp với nhánh kiểm tra dữ liệu đầu vào trong [Lambda register](../../lambdas/register/lambda_function.py); source không tự xác nhận lần chạy test.

#### 3. Đăng ký vé thành công
**Mục đích:** Kiểm tra đăng ký người tham dự và phát hành ticket.

**Lệnh thực hiện:** Lệnh `curl` nguyên văn được lưu trong [ghi chú smoke test](../../notes/week3/01-preparation-and-smoke-test.txt). Không sao chép request body có thông tin định danh người đăng ký vào báo cáo.

**Kết quả:** PASS — HTTP 201.

**Bằng chứng:** [W3-02 — đăng ký vé](../../evidence/week3/02-smoke-test/W3-02-register-ticket.jpg).

**Nhận xét:** Ảnh thể hiện request và HTTP 201. Source tạo ticket ở trạng thái `ISSUED`, sau đó gọi Lambda tạo QR bất đồng bộ.

#### 4. Đăng ký vào sự kiện không tồn tại
**Mục đích:** Kiểm tra API từ chối đăng ký với `eventId` không có trong DynamoDB.

**Lệnh thực hiện:** Lệnh chi tiết không được lưu trong ghi chú hiện có.

**Kết quả:** PASS — HTTP 404 theo tổng kết kiểm thử được cung cấp. Source `eventqr-register` trả 404 khi không tìm thấy event.

**Nhận xét:** Kết quả được tổng hợp từ kiểm thử; không có response riêng để đối chiếu trong workspace.

#### 5. Lấy QR và chuyển hướng tới S3
**Mục đích:** Kiểm tra endpoint lấy QR trả chuyển hướng tới object QR trên S3.

**Lệnh thực hiện:** Lệnh thực tế không được lưu nguyên văn. Lệnh dưới đây được ghi trong [ghi chú QR/S3 Week 2](../../notes/week2/04-qr-s3.txt) dưới dạng mẫu; đây là lệnh minh họa, không phải bản sao nguyên văn lệnh đã chạy:
```bash
API="https://b0y8may98a.execute-api.us-east-1.amazonaws.com"
TICKET="TICKET_ID_DUOC_PHEP_KIEM_TRA"
curl -sS -o /dev/null -w 'HTTP %{http_code}\n' "$API/tickets/$TICKET/qr"
```
Source của [Lambda generate-qr](../../lambdas/generate_qr/lambda_function.py) cho thấy handler tạo presigned URL và trả HTTP 302; đây là căn cứ source, không phải response của lần chạy.

**Kết quả:** PASS — HTTP 302 theo tổng kết kiểm thử được cung cấp.

**Nhận xét:** Không đưa presigned URL vào báo cáo vì URL chứa thông tin ký có thời hạn.

#### 6. Check-in thành công
**Mục đích:** Kiểm tra QR hợp lệ được chấp nhận và ticket được ghi nhận check-in.

**Lệnh thực hiện:** Lệnh CloudShell đầy đủ được lưu trong [ghi chú smoke test](../../notes/week3/01-preparation-and-smoke-test.txt). QR payload chỉ được giữ trong biến shell, không được sao chép vào báo cáo.

**Kết quả:** PASS — HTTP 200.

**Bằng chứng:** [W3-05 — check-in thành công](../../evidence/week3/02-smoke-test/W3-05-checkin-success.jpg).

**Nhận xét:** Ảnh thể hiện request và HTTP 200. Các thuộc tính DynamoDB sau cập nhật được ghi nhận riêng trong notes, không hiển thị trực tiếp trong ảnh này.

#### 7. Check-in trùng
**Mục đích:** Kiểm tra lần quét lại ticket đã check-in bị từ chối.

**Lệnh thực hiện:** Thao tác thủ công trên giao diện GitHub Pages; lệnh chi tiết không được lưu trong ghi chú hiện có.

**Kết quả:** PASS — HTTP 409.

**Bằng chứng:** [W3-10 — giao diện trả HTTP 409](../../evidence/week3/08-github-pages/W3-10-trang-checkin-409.jpg).

**Nhận xét:** Ảnh thể hiện `ALREADY_CHECKED_IN`. Đây là lần gửi lại QR; không phải bằng chứng của hai request đồng thời.

#### 8. Chữ ký QR bị chỉnh sửa
**Mục đích:** Kiểm tra chữ ký HMAC không hợp lệ bị từ chối.

**Lệnh thực hiện:** Lệnh chi tiết không được lưu trong ghi chú hiện có.

**Kết quả:** PASS — HTTP 401 theo tổng kết kiểm thử được cung cấp. Source check-in so sánh chữ ký HMAC và trả lỗi khi chữ ký không hợp lệ.

**Nhận xét:** Mã HTTP phù hợp với nhánh xác minh trong [Lambda check-in](../../lambdas/checkin/lambda_function.py); không có output riêng để xác minh lần chạy.

#### 9. QR sai định dạng
**Mục đích:** Kiểm tra payload QR không đúng cấu trúc bị từ chối.

**Lệnh thực hiện:** Lệnh chi tiết không được lưu trong ghi chú hiện có.

**Kết quả:** PASS — HTTP 401 theo tổng kết kiểm thử được cung cấp.

**Nhận xét:** Source check-in yêu cầu QR có đủ năm thành phần; source không thay thế bằng chứng của lần chạy.

#### 10. Vé hết hạn
**Mục đích:** Kiểm tra vé quá thời hạn không thể check-in.

**Lệnh thực hiện:** Lệnh chi tiết không được lưu trong ghi chú hiện có.

**Kết quả:** PASS — HTTP 410 theo tổng kết kiểm thử được cung cấp.

**Nhận xét:** Source check-in trả 410 khi thời hạn trong QR đã hết; kết quả lần chạy được ghi theo tổng kết kiểm thử được cung cấp.

#### 11. Vé đã bị thu hồi
**Mục đích:** Kiểm tra check-in ticket có trong blocklist bị từ chối.

**Lệnh thực hiện:** Ảnh ghi nhận thao tác CloudShell lấy QR vào biến shell rồi gửi `POST /checkin`; lệnh chi tiết không được lưu trong ghi chú hiện có. Không sao chép QR payload hoặc dữ liệu của ticket vào báo cáo.

**Kết quả:** PASS — HTTP 403.

**Nhận xét:** Source check-in cũng kiểm tra blocklist trước khi cập nhật trạng thái ticket.

#### 12. Sự kiện hết chỗ
**Mục đích:** Kiểm tra đăng ký mới bị từ chối khi capacity đã đạt giới hạn.

**Lệnh thực hiện:** Lệnh chi tiết không được lưu trong ghi chú hiện có.

**Kết quả:** PASS — HTTP 409 theo tổng kết kiểm thử được cung cấp. Ghi chú Week 2 cũng ghi nhận lượt đăng ký tiếp theo sau khi đặt capacity bằng 1 trả HTTP 409.

**Nhận xét:** Source dùng conditional update `registeredCount < capacity`; phần source xác nhận cơ chế, không xác nhận lần chạy Week 3.

#### 13. Hai request check-in đồng thời
**Mục đích:** Kiểm tra hai request cùng dùng một ticket không thể cùng được chấp nhận.

**Lệnh thực hiện:** Lệnh chi tiết không được lưu trong ghi chú hiện có cho lần chạy thuộc tổng kết 18 test. Script [double_checkin.sh](../../scripts/loadtest/double_checkin.sh) chứa cách gửi hai request đồng thời, nhưng không có output lần chạy này trong workspace; không dùng script làm bằng chứng kết quả.

**Kết quả:** PASS — một HTTP 200 và một HTTP 409 theo tổng kết kiểm thử được cung cấp.

**Nhận xét:** Script thực hiện hai `curl` chạy nền nhưng không tự assert kết quả; PASS được ghi theo tổng kết kiểm thử được cung cấp.

#### 14. Thu hồi vé qua API
**Mục đích:** Kiểm tra API revoke cập nhật trạng thái ticket.

**Lệnh thực hiện:** Lệnh chi tiết không được lưu trong ghi chú hiện có; lệnh `curl` nguyên văn và request body không được ghi lại.

**Kết quả:** PASS — HTTP 200 theo tổng kết kiểm thử được cung cấp.

**Bằng chứng:** [W3-10d — trạng thái ticket trong DynamoDB](../../evidence/week3/06-revoke-ticket/W3-10d-revoke-ticket-dynamodb.jpg) xác nhận ticket có trạng thái `REVOKED`; ảnh này không thể hiện HTTP 200.

**Nhận xét:** Kết quả HTTP 200 được ghi theo tổng kết; evidence hiện có xác nhận trạng thái sau revoke, không xác nhận response của request.

#### 15. Check-in vé đã thu hồi
**Mục đích:** Kiểm tra ticket sau khi revoke không thể check-in.

**Lệnh thực hiện:** Lệnh chi tiết không được lưu trong ghi chú hiện có; thao tác và response được thể hiện trong ảnh.

**Kết quả:** PASS — HTTP 403 theo tổng kết kiểm thử được cung cấp.

**Bằng chứng:** [W3-10c — check-in vé đã thu hồi bị từ chối](../../evidence/week3/06-revoke-ticket/W3-10c-revoke-checkin-denied.jpg).

**Nhận xét:** Trường hợp này có cùng hành vi với trường hợp 11; workspace không có output riêng chứng minh đây là hai lần chạy độc lập.

#### 16. Thu hồi vé đã bị thu hồi
**Mục đích:** Kiểm tra xử lý yêu cầu revoke ticket đã ở trạng thái `REVOKED`.

**Lệnh thực hiện:** Lệnh chi tiết không được lưu trong ghi chú hiện có.

**Kết quả:** PASS theo tổng kết kiểm thử được cung cấp. Không gán mã HTTP vì không có response riêng được ghi nhận.

**Nhận xét:** Source Lambda `eventqr-revoke` không có trong workspace; không thể đối chiếu hành vi hoặc mã HTTP từ source.

#### 17. Thu hồi vé không tồn tại
**Mục đích:** Kiểm tra API revoke xử lý ticket ID không tồn tại.

**Lệnh thực hiện:** Ảnh ghi nhận request `POST` tới route revoke; lệnh chi tiết không được lưu trong ghi chú hiện có.

**Kết quả:** PASS — HTTP 404.

**Bằng chứng:** [W3-10b — revoke ticket không tồn tại](../../evidence/week3/06-revoke-ticket/W3-10b-revoke-not-found.jpg).

**Nhận xét:** Ảnh thể hiện request và HTTP 404.

#### 18. Thống kê sự kiện
**Mục đích:** Kiểm tra API trả số đăng ký, check-in và tỷ lệ check-in của event.

**Lệnh thực hiện:** Lệnh được ghi nguyên văn trong CloudShell:

```bash
curl -i "$API/stats?eventId=ev3d3c1a05ee"
```

**Kết quả:** PASS — HTTP 200.

**Bằng chứng:** [W3-06 — thống kê sự kiện](../../evidence/week3/02-smoke-test/W3-06-event-statistics.jpg).

**Nhận xét:** Response trong ảnh thể hiện `registered=1`, `checkedIn=1` và `checkInRate=1.0`.

### Tổng kết smoke test

| Chỉ số | Kết quả |
|---|---:|
| Tổng số test | 18 |
| PASS | 18 |
| FAIL | 0 |
| Tỷ lệ PASS | 100% |

Đây là tổng kết kiểm thử được cung cấp, không đồng nghĩa repository có automated test suite đầy đủ để chạy lại toàn bộ 18 trường hợp. Workspace không có runner và output thực thi theo từng ca cho bộ 18 test; các command không được lưu nguyên văn đã được đánh dấu riêng ở trên.

## 6. Rà soát bảo mật HMAC

Đã đọc `lambdas/common/eventqr_common.py`. Source:

- Đọc các version stage `AWSCURRENT` và `AWSPREVIOUS`; dùng `kid` để định danh khóa.
- Cache khóa trong biến toàn cục của execution environment Lambda với TTL 300 giây.
- Dùng `AWSCURRENT` để ký QR mới và `kid` trong payload để tìm khóa xác minh.

Sau rotation, version list của secret ghi nhận khóa cũ `v1` ở stage `AWSPREVIOUS` và khóa mới `v2` ở stage `AWSCURRENT`. Hai Lambda `eventqr-generate-qr` và `eventqr-checkin` đọc các stage này; cache khóa trong Lambda có TTL 300 giây. Theo kết quả kiểm thử được cung cấp, vé mới với `kid=v2` và vé cũ với `kid=v1` đều check-in thành công sau rotation; cả hai ticket có trạng thái cuối `CHECKED_IN`.

Automatic rotation của Secrets Manager đang Disabled vì chưa triển khai rotation Lambda. Ảnh Week 1 `evidence/07-testing/13-secrets-manager-retrieve-success.jpg` hiển thị Secret Value; đây vẫn là rủi ro cần giới hạn quyền truy cập ảnh. Báo cáo không chép Secret Value, HMAC key hoặc QR payload.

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
| `evidence/week3/04-cloudwatch-dashboard/W3-08a-dashboard.jpg` | Dashboard `EventQR-Week3`, các widget Errors/Throttles và Lambda Invocations |
| `evidence/week3/05-log-retention/W3-09a-log-retention-14-days.jpg` | Sáu Lambda log groups, mỗi group retention 14 ngày |
| `evidence/week3/06-revoke-ticket/W3-10a-revoke-route.jpg` | Lambda `eventqr-revoke` Active và route `POST /tickets/{id}/revoke` |
| `evidence/week3/06-revoke-ticket/W3-10b-revoke-not-found.jpg` | Request revoke ticket không tồn tại, HTTP 404 |
| `evidence/week3/06-revoke-ticket/W3-10c-revoke-checkin-denied.jpg` | Check-in ticket đã revoke bị từ chối, HTTP 403 |
| `evidence/week3/06-revoke-ticket/W3-10d-revoke-ticket-dynamodb.jpg` | DynamoDB `eventqr-tickets` ghi trạng thái `REVOKED` |
| `evidence/week3/06-revoke-ticket/W3-10e-revoke-blocklist.jpg` | DynamoDB `eventqr-blocklist` có thông tin thu hồi |
| `evidence/week3/07-hmac-key-rotation/W3-11a-hmac-secret-versions.jpg` | Version list Secrets Manager trước khi rotation |
| `evidence/week3/07-hmac-key-rotation/W3-11b-hmac-secret-overview.jpg` | Trang overview của secret `eventqr/hmac-key`; không ghi Secret Value |
| `evidence/week3/07-hmac-key-rotation/W3-11c-hmac-secret-version-details.jpg` | Chi tiết version trước rotation, stage `AWSCURRENT` |
| `evidence/week3/07-hmac-key-rotation/W3-11d-hmac-rotation-settings.jpg` | Trạng thái automatic rotation Disabled |
| `evidence/week3/07-hmac-key-rotation/W3-11e-hmac-previous-key-support.jpg` | Source Lambda hỗ trợ đọc khóa cũ theo `kid` |
| `evidence/week3/07-hmac-key-rotation/W3-11f-hmac-current-key-support.jpg` | Source Lambda dùng khóa hiện hành để ký ticket mới |
| `evidence/week3/07-hmac-key-rotation/W3-11g-hmac-rotation-verified.jpg` | Version list ghi nhận các stage `AWSPREVIOUS` và `AWSCURRENT` |
| `evidence/week3/08-github-pages/W3-09-trang-checkin-ok.jpg` | GitHub Pages hiển thị check-in thành công HTTP 200 |
| `evidence/week3/08-github-pages/W3-10-trang-checkin-409.jpg` | GitHub Pages hiển thị lần quét lại bị từ chối HTTP 409 |
| `evidence/week3/09-final-verification/W3-12-final-aws-verification.jpg` | Xác minh inventory Lambda, trạng thái alarms và Dashboard cuối kỳ |

Ảnh `W3-05` cho thấy request check-in thành công nhưng không hiển thị trực tiếp item DynamoDB sau cập nhật; các thuộc tính ticket trong bảng kết quả theo thông tin kiểm tra DynamoDB được cung cấp. Các ảnh được giữ nguyên, không chỉnh sửa hoặc tạo ảnh mới.

## 8. Kết quả theo ngày

### 8.1. Ngày 21/12/2026

Kết quả ngày 21/12 tập trung vào triển khai source hiện có và smoke test các API nghiệp vụ như các mục trên. CloudWatch Alarms được triển khai riêng ngày 22/12. Worklog ghi nhận 1 giờ 15 phút cho ngày này.

### 8.2. Ngày 22/12/2026

Đã triển khai 8 CloudWatch Alarms theo dõi `Errors` và `Throttles` cho `eventqr-register`, `eventqr-checkin`, `eventqr-generate-qr` và `eventqr-stats`. Cả 8 alarm được cấu hình SNS action tới `eventqr-ticket-notify`. Đã kiểm tra cấu hình alarm và nhận email cảnh báo qua email subscription đã xác nhận.

Đã kiểm thử luồng thông báo bằng `aws cloudwatch set-alarm-state`, mô phỏng chuyển trạng thái `OK → ALARM → OK`. Đây là kiểm thử chuyển trạng thái alarm có kiểm soát; không tạo lỗi Lambda thực tế. Worklog ghi nhận thời lượng ngày 22/12 là 1 giờ 30 phút.

### 8.3. Ngày 23/12/2026

Đã tạo dashboard `EventQR-Week3` theo dõi Lambda Errors/Throttles và Invocations; cấu hình retention 14 ngày cho sáu Lambda log groups; tích hợp và kiểm thử luồng thu hồi vé qua `POST /tickets/{id}/revoke`. Trong ngày này cũng kiểm tra và xoay khóa HMAC: `v1` được gắn `AWSPREVIOUS`, `v2` được gắn `AWSCURRENT`; theo kết quả được cung cấp, vé ký bằng khóa cũ và khóa mới đều check-in thành công. Các kết quả và ảnh được liệt kê trong mục minh chứng. Worklog giữ nguyên dòng 1 giờ đã ghi cho dashboard, log retention và revoke ticket; HMAC rotation được ghi thành dòng bổ sung không gán thời lượng riêng.

### 8.4. Ngày 24/12/2026

Đã kiểm tra GitHub Pages và giao diện check-in bằng điện thoại; evidence giao diện ghi nhận check-in thành công HTTP 200 và quét trùng HTTP 409. Ảnh xác nhận kết quả trên giao diện nhưng không ghi thông tin mẫu điện thoại, OS hoặc browser.

Đã hoàn thiện [Threat Model Week 3](threat-model.md) và chạy smoke test; tổng kết được cung cấp là 18 PASS, 0 FAIL. Workspace không có test runner 18 trường hợp hoặc output riêng đầy đủ để chạy lại từng ca, như đã nêu tại mục 5.

Evidence cuối kỳ [W3-12](../../evidence/week3/09-final-verification/W3-12-final-aws-verification.jpg) ghi nhận 6/6 Lambda ở trạng thái `Active`, LastUpdateStatus `Successful`, runtime Python 3.12; cả 8 CloudWatch Alarms ở trạng thái `OK`; Dashboard `EventQR-Week3` tồn tại. Đây là kiểm tra trạng thái tài nguyên, không phải kiểm thử tạo lỗi Lambda. Worklog ghi các công việc ngày 24/12 nhưng không gán thời lượng riêng. Các kiểm thử revoke có evidence ngày 23/12 và vẫn được ghi tại mốc ngày 23/12.

## 9. Kết luận

Kết quả tổng hợp smoke test được cung cấp là 18/18 PASS, 0 FAIL; các evidence hiện có trực tiếp xác nhận một số luồng và trạng thái tài nguyên được dẫn trong báo cáo. Ngày 21/12/2026, source hiện có được triển khai và các luồng event → register → QR/S3/SNS → check-in → statistics được kiểm tra. Ngày 22/12/2026, 8 CloudWatch Alarms theo dõi Errors/Throttles, SNS action và email cảnh báo được kiểm thử bằng mô phỏng trạng thái. Ngày 23/12/2026, ngoài dashboard `EventQR-Week3`, retention 14 ngày và ticket revoke, khóa HMAC được xoay và kiểm tra khả năng dùng khóa cũ/mới. Ngày 24/12/2026, GitHub Pages và giao diện check-in được kiểm tra, Threat Model được hoàn thiện, tổng kết smoke test 18/18 được ghi nhận, và evidence xác nhận trạng thái cuối của 6 Lambda, 8 alarms cùng Dashboard.

HMAC rotation chuyển `v1` sang `AWSPREVIOUS` và `v2` sang `AWSCURRENT`; theo kết quả kiểm thử được cung cấp, vé mới và vé cũ đều check-in thành công sau rotation. Automatic rotation vẫn Disabled do chưa có rotation Lambda. Ảnh Secret Value Week 1 vẫn là rủi ro bảo mật; không có key material hoặc QR payload nào được đưa vào báo cáo. Kết quả 18/18 chưa có suite và log theo từng test case trong workspace để chạy lại độc lập.

## 10. Tài liệu liên quan

- [Thiết kế Week 3](design.md)
- [Risk register Week 3](risk.md)
- [Threat model Week 3](threat-model.md)
- [Worklog Week 3](worklog.md)
- [Ghi chú chuẩn bị và smoke test](../../notes/week3/01-preparation-and-smoke-test.txt)
- [Báo cáo Week 2](../week2/report-week2.md)
