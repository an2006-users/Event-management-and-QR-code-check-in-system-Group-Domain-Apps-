# Threat model – EventQR (tuần 4)

Phạm vi: hệ thống đăng ký sự kiện và check-in bằng mã QR chạy trên AWS Learner Lab (us-east-1) gồm HTTP API `eventqr-api`, 6 hàm Lambda (`register`, `generate-qr`, `checkin`, `stats`, `revoke`, `rotate-key`), 3 bảng DynamoDB, bucket S3 chứa ảnh QR, SNS topic, 2 secret (`eventqr/hmac-key`, `eventqr/admin-key`), và hai trang web tĩnh trên GitHub Pages.

Cập nhật tuần 4: T7 (thao tác quản trị) và T8 (một email nhiều vé) đã xử lý; thêm kết quả load test cho T2 và T9, alarm DynamoDB và SNS cho T10, và mối đe dọa mới T14 (mất dữ liệu) với diễn tập khôi phục PITR.

## 1. Tài sản cần bảo vệ

| Tài sản | Lý do bảo vệ |
|---|---|
| Khóa HMAC trong `eventqr/hmac-key` | Ai có khóa thì tự ký được vé QR hợp lệ |
| Khóa quản trị trong `eventqr/admin-key` | Ai có khóa thì tạo sự kiện, thu hồi vé, xem thống kê |
| Trạng thái vé trong bảng `eventqr-tickets` | Quyết định ai được vào cổng, chống dùng một vé hai lần |
| Bảng `eventqr-blocklist` | Danh sách vé bị thu hồi |
| Ảnh QR trong bucket S3 | Ai có ảnh QR thì dùng được vé |
| Họ tên, email người đăng ký | Thông tin cá nhân |
| Sức chứa sự kiện (`registeredCount`, `capacity`) | Bị chiếm chỗ thì người thật không đăng ký được |

## 2. Ranh giới tin cậy

```
Người tham dự / nhân viên cổng (trình duyệt, GitHub Pages, HTTPS)
        │  đăng ký, mở vé, check-in: không cần đăng nhập
        │  tạo sự kiện, thu hồi vé, thống kê: header x-admin-key
        ▼
HTTP API eventqr-api ──► Lambda (LabRole) ──► DynamoDB, S3, SNS, Secrets Manager
                                   ▲
                    Secrets Manager gọi rotate-key (lambda add-permission)
```

Mọi dữ liệu đi từ trình duyệt vào API đều coi là không tin cậy. Lambda tự kiểm tra khóa quản trị, chữ ký, hạn dùng và trạng thái vé, không tin vào trang web.

## 3. Các mối đe dọa

|  | Mối đe dọa | Cách tấn công | Ảnh hưởng | Biện pháp | Minh chứng | Rủi ro / hướng cải thiện |
|---|---|---|---|---|---|---|
| T1 | Làm giả hoặc sửa vé QR | Tự tạo chuỗi `ticketId.eventId.exp.kid.sig` hoặc sửa `exp`, `ticketId` trong QR thật | Vào cổng không có vé | Chữ ký HMAC-SHA256 trên toàn bộ nội dung, so sánh bằng `hmac.compare_digest`; sai chữ ký hoặc sai định dạng trả **401** | `W2-10`, smoke test ca "QR bị sửa chữ ký", "QR sai định dạng" | Thấp, khi khóa còn bí mật |
| T2 | Dùng một vé nhiều lần | Chụp ảnh QR gửi bạn bè; hai cổng quét cùng lúc | Vượt sức chứa, sai số liệu | Ghi có điều kiện `status = ISSUED AND attribute_not_exists(checkedInAt)`; lần sau trả **409** kèm giờ và cổng đã check-in | `W2-14`, `W3-12` → `W3-15`; load test `W4-05c`: 500 vé, mỗi vé quét 2 lần cùng lúc từ 2 cổng (500 luồng), 500 lượt 200 + 500 lượt 409, **0 check-in trùng** | Thấp |
| T3 | Dùng vé đã hết hạn | Giữ vé của sự kiện cũ | Vào sai sự kiện | `exp` nằm trong phần được ký nên không sửa được; quá hạn trả **410** | `W2-11`, smoke test ca "Vé hết hạn" | Thấp |
| T4 | Vé đã thu hồi vẫn dùng được | Người bị hủy vé vẫn giữ QR | Người không còn quyền vẫn vào | `POST /tickets/{id}/revoke` đổi vé sang REVOKED và ghi Blocklist; `checkin` kiểm tra Blocklist trả **403** | `W3-02`, `W3-03` (4 ca thu hồi) | Thấp |
| T5 | Lộ khóa HMAC | Khóa lọt qua mã nguồn, ảnh chụp, log | Làm giả được mọi vé | Khóa chỉ nằm trong Secrets Manager (mã hóa KMS), không có trong code hay biến môi trường; `.gitignore` chặn file bí mật; xoay khóa bằng `rotate-key`, vé cũ vẫn hợp lệ nhờ `kid` và AWSPREVIOUS | `W3-08`, `W3-09`, `W4-03` (rotation test 4 PASS, kid v2 → v3) | Trung bình: xoay khóa hiện vẫn chạy thủ công. Hướng cải thiện: bật rotation tự động 30 ngày |
| T6 | Lộ ảnh QR hoặc truy cập trái phép bucket S3 | Đoán đường dẫn ảnh, dùng lại link cũ | Lấy được vé của người khác | Bucket private, Block Public Access, mã hóa SSE-S3; ảnh chỉ mở qua presigned URL hết hạn sau 300 giây, mỗi lần mở link vé tạo URL mới | Tuần 1: `Hinh05`, `Hinh06`, `Hinh17a`–`d` | Trung bình: ai biết `ticketId` thì mở được `GET /tickets/{id}/qr`. Hướng cải thiện: thêm mã bí mật riêng vào link gửi qua email |
| T7 | Gọi thao tác quản trị khi không có quyền | Gọi thẳng `POST /events`, `POST /tickets/{id}/revoke`, `GET /stats` | Tạo sự kiện rác, thu hồi vé người khác, xem số liệu | **Đã xử lý tuần 4:** các thao tác này yêu cầu header `x-admin-key`; Lambda đọc khóa từ Secrets Manager (`eventqr/admin-key`, tạo ngẫu nhiên, không in ra), so sánh bằng `hmac.compare_digest`; thiếu hoặc sai khóa trả **401**. Trang đăng ký có ô nhập khóa, không lưu khóa trên trình duyệt | `W4-01`, smoke test ca "Tạo sự kiện / thu hồi / thống kê không có khóa hoặc sai khóa" | Trung bình: một khóa dùng chung cho cả ban tổ chức, không biết ai thao tác. Hướng cải thiện: đăng nhập từng người bằng JWT authorizer của HTTP API |
| T8 | Spam đăng ký, chiếm chỗ | Gửi hàng loạt `POST /register`; một email đăng ký nhiều lần | Hết chỗ cho người thật | Ghi có điều kiện `registeredCount < capacity` (hết chỗ trả 409). **Tuần 4:** mỗi email một vé cho mỗi sự kiện, dùng giao dịch DynamoDB vừa ghi bản ghi `REG#<sự kiện>#<email>` vừa giữ chỗ; trùng email (kể cả khác chữ hoa) trả **409**; giao dịch xung đột khi nhiều người đăng ký cùng lúc thì thử lại | `W4-02` (smoke test 23 PASS); load test `W4-05`: 500/500 lượt đăng ký đồng thời | Thấp: kẻ tấn công vẫn dùng được nhiều email khác nhau. Hướng cải thiện: giới hạn tốc độ route `POST /register`, xác nhận email trước khi phát vé |
| T9 | Dò vé hoặc làm quá tải API | Gửi liên tục QR ngẫu nhiên, gọi API dồn dập | Tốn chi phí, chậm hệ thống, cổng không check-in được | Alarm Throttles cho từng hàm Lambda, alarm 5xx cho API; dashboard theo dõi lượt đăng ký, check-in mỗi phút và lỗi 4xx | `W3-04` – `W3-07`; load test `W4-05b`: 500 luồng cùng lúc làm Lambda chạy 400 bản đồng thời, 9 lượt bị Throttle (503), không mất dữ liệu | Trung bình: Learner Lab giới hạn số lượt chạy đồng thời của cả tài khoản; chưa có alarm riêng khi lỗi 401 tăng đột biến. Hướng cải thiện: reserved concurrency cho `eventqr-checkin`, throttling ở API Gateway, alarm theo ngưỡng 4xx |
| T10 | Lỗi hệ thống không ai biết | Lambda lỗi, DynamoDB bị giới hạn, SNS không gửi được email | Đăng ký hoặc check-in thất bại, người tham dự không nhận vé mà không ai phát hiện | **17 alarm** gửi email qua SNS: Errors và Throttles của 6 hàm, 5xx của API, throttle đọc/ghi của 3 bảng DynamoDB (tuần 4), SNS gửi thất bại (tuần 4); log lưu 14 ngày | `W3-05`, `W3-06` (alarm chuyển ALARM và gửi email); script `infra/week4_monitoring.sh` | Thấp. Nếu chính SNS hỏng thì email cảnh báo cũng có thể không tới: theo dõi thêm trên dashboard |
| T11 | Quyền IAM quá rộng | Một hàm bị khai thác dùng LabRole truy cập tài nguyên khác | Lan rộng sang toàn bộ tài khoản | Không có lựa chọn khác: Learner Lab chỉ cho dùng LabRole | – | **Chấp nhận** do giới hạn môi trường. Trên AWS thật: mỗi hàm một role chỉ có đúng quyền cần dùng |
| T12 | Nghe lén đường truyền | Bắt gói tin giữa trình duyệt và API | Lộ QR, email, khóa quản trị | API Gateway và GitHub Pages chỉ dùng HTTPS | – | Thấp |
| T13 | Lộ thông tin cá nhân | Lấy họ tên, email từ QR hoặc log | Vi phạm quyền riêng tư | QR không chứa họ tên hay email; DynamoDB mã hóa dữ liệu khi lưu; log chỉ ghi `ticketId` | Định dạng QR trong `W2-09` | Thấp |
| T14 | Mất hoặc hỏng dữ liệu vé | Xóa nhầm, script lỗi ghi sai, thao tác nhầm trên bảng | Mất danh sách vé, không check-in được | Bảng Tickets bật PITR (khôi phục về bất kỳ giây nào trong 35 ngày); script diễn tập `infra/week4_pitr_drill.sh` | `W4-04`, `docs/dr-drill.md`: khôi phục thành công, **RTO 3 phút 51 giây, RPO khoảng 5 phút** | Thấp. Bảng Events và Blocklist chưa bật PITR; bảng khôi phục không mang theo PITR, TTL, tag |

## 4. Tóm tắt

| Mức rủi ro | Mối đe dọa |
|---|---|
| Cao | Không còn (T7 đã xử lý ở tuần 4) |
| Trung bình | T5, T6, T7 (khóa dùng chung), T9 |
| Thấp | T1, T2, T3, T4, T8, T10, T12, T13, T14 |
| Chấp nhận do giới hạn Learner Lab | T11 |

Hướng phát triển: đăng nhập từng người cho ban tổ chức bằng JWT (T7), bật xoay khóa HMAC tự động (T5), reserved concurrency cho hàm check-in và giới hạn tốc độ đăng ký (T8, T9), alarm khi lỗi 401 tăng đột biến (T1, T9), bật PITR cho bảng Events và Blocklist (T14).

## 5. Giám sát phát hiện mối đe dọa

| Mối đe dọa | Dấu hiệu trên CloudWatch | Alarm / chỉ số | Hành động khi phát hiện |
|---|---|---|---|
| T1 Làm giả QR, T9 dò vé | Số lỗi 4xx của API tăng vọt trong thời gian ngắn | Biểu đồ "HTTP API: so request, loi 4xx, 5xx" trên dashboard EventQR | Xem log `/aws/lambda/eventqr-checkin` để biết cổng và thời điểm; nếu cần thì giảm giới hạn tốc độ của route `POST /checkin` |
| T2 Quét trùng | Nhiều phản hồi 409 cho cùng một `ticketId` | Log của `eventqr-checkin` (kết quả ALREADY_CHECKED_IN kèm `gateId`) | Nhân viên cổng đối chiếu giờ và cổng check-in trước đó |
| T7 Gọi thao tác quản trị trái phép | Log "Tu choi thao tac quan tri" trong các hàm register, revoke, stats | Log CloudWatch của 3 hàm | Đổi giá trị `eventqr/admin-key` nếu nghi khóa bị lộ |
| T8 Spam đăng ký | Lượt đăng ký mỗi phút tăng bất thường | Biểu đồ "Luot dang ky va check-in moi phut" | Tạm ngừng đăng ký sự kiện, kiểm tra các bản ghi `REG#` trong bảng Events |
| T9 Quá tải | Lambda bị giới hạn chạy đồng thời; độ trễ check-in p99 tăng | Alarm `eventqr-<hàm>-throttles`; biểu đồ "Do tre check-in" (p95, p99, số lượt chạy đồng thời) | Kiểm tra nguồn request, bật throttling ở API Gateway, đặt reserved concurrency cho check-in |
| T10 Lỗi hệ thống | Lambda báo lỗi, API trả 5xx, bảng DynamoDB bị throttle, SNS gửi thất bại | Alarm `eventqr-<hàm>-errors`, `eventqr-api-5xx`, `eventqr-<bảng>-throttle`, `eventqr-sns-failed` | Đọc log của thành phần đó, sửa và deploy lại; chạy `tests/smoke_test.sh` để xác nhận |
| T5 Xoay khóa thất bại | Hàm xoay khóa báo lỗi | Alarm `eventqr-rotate-key-errors` | Kiểm tra quyền `lambda add-permission` và log của `eventqr-rotate-key`; khóa hiện hành vẫn dùng được cho tới khi xoay thành công |

Đã kiểm chứng:
- Gọi `eventqr-generate-qr` với dữ liệu rỗng 3 lần thì alarm `eventqr-generate-qr-errors` chuyển sang ALARM và gửi email cảnh báo (`W3-05`, `W3-06`).
- Load test 500 luồng cùng lúc ngày 1/1/2027: CloudWatch ghi nhận 9 Throttles của `eventqr-checkin`, đúng chỉ số mà alarm `eventqr-checkin-throttles` theo dõi (`W4-05b`).
