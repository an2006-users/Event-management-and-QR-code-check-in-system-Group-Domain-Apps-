# Threat model – EventQR (tuần 3)

Phạm vi: hệ thống đăng ký sự kiện và check-in bằng mã QR chạy trên AWS Learner Lab (us-east-1) gồm HTTP API `eventqr-api`, 6 hàm Lambda (`register`, `generate-qr`, `checkin`, `stats`, `revoke`, `rotate-key`), 3 bảng DynamoDB, bucket S3 chứa ảnh QR, SNS topic, secret `eventqr/hmac-key`, và hai trang web tĩnh trên GitHub Pages.

## 1. Tài sản cần bảo vệ

| Tài sản | Lý do bảo vệ |
|---|---|
| Khóa HMAC trong `eventqr/hmac-key` | Ai có khóa thì tự ký được vé QR hợp lệ |
| Trạng thái vé trong bảng `eventqr-tickets` | Quyết định ai được vào cổng, chống dùng một vé hai lần |
| Bảng `eventqr-blocklist` | Danh sách vé bị thu hồi |
| Ảnh QR trong bucket S3 | Ai có ảnh QR thì dùng được vé |
| Họ tên, email người đăng ký | Thông tin cá nhân |
| Sức chứa sự kiện (`registeredCount`, `capacity`) | Bị chiếm chỗ thì người thật không đăng ký được |

## 2. Ranh giới tin cậy

```
Người dùng / nhân viên cổng (trình duyệt, GitHub Pages, HTTPS)
        │  không xác thực
        ▼
HTTP API eventqr-api ──► Lambda (LabRole) ──► DynamoDB, S3, SNS, Secrets Manager
                                   ▲
                    Secrets Manager gọi rotate-key (lambda add-permission)
```

Mọi dữ liệu đi từ trình duyệt vào API đều coi là không tin cậy. Lambda tự kiểm tra chữ ký, hạn dùng và trạng thái vé, không tin vào trang web.

## 3. Các mối đe dọa

|  | Mối đe dọa | Cách tấn công | Ảnh hưởng | Biện pháp  | Minh chứng | Rủi ro / hướng cải thiện |
|---|---|---|---|---|---|---|
| T1 | Làm giả hoặc sửa vé QR | Tự tạo chuỗi `ticketId.eventId.exp.kid.sig` hoặc sửa `exp`, `ticketId` trong QR thật | Vào cổng không có vé | Chữ ký HMAC-SHA256 trên toàn bộ nội dung, so sánh bằng `hmac.compare_digest`; sai chữ ký hoặc sai định dạng trả **401** | `W2-10`, smoke test ca "QR bị sửa chữ ký", "QR sai định dạng" | Thấp, khi khóa còn bí mật |
| T2 | Dùng một vé nhiều lần | Chụp ảnh QR gửi bạn bè; hai cổng quét cùng lúc | Vượt sức chứa, sai số liệu | Ghi có điều kiện `status = ISSUED AND attribute_not_exists(checkedInAt)`; lần sau trả **409** kèm giờ và cổng đã check-in | `W2-09`, `W2-14` (2 cổng cùng lúc: một 200, một 409), `W3-12` → `W3-15` | Thấp. Người đến trước được vào, nhân viên đối chiếu khi có tranh chấp |
| T3 | Dùng vé đã hết hạn | Giữ vé của sự kiện cũ | Vào sai sự kiện | `exp` nằm trong phần được ký nên không sửa được; quá hạn trả **410** | `W2-11`, smoke test ca "Vé hết hạn" | Thấp |
| T4 | Vé đã thu hồi vẫn dùng được | Người bị hủy vé vẫn giữ QR | Người không còn quyền vẫn vào | `POST /tickets/{id}/revoke` đổi vé sang REVOKED và ghi Blocklist; `checkin` kiểm tra Blocklist trả **403** | `W3-02`, `W3-03` (4 ca thu hồi) | Thấp |
| T5 | Lộ khóa HMAC | Khóa lọt qua mã nguồn, ảnh chụp, log | Làm giả được mọi vé | Khóa chỉ nằm trong Secrets Manager (mã hóa KMS), không có trong code hay biến môi trường; `.gitignore` chặn file bí mật; xoay khóa bằng `rotate-key`, vé cũ vẫn hợp lệ nhờ `kid` và AWSPREVIOUS | `W3-08`, `W3-09` (kid v1 → v2, vé cũ vẫn 200) | Trung bình: xoay khóa hiện vẫn chạy thủ công. Hướng cải thiện: bật rotation tự động 30 ngày, không chụp màn hình giá trị secret, rà ảnh trước khi commit |
| T6 | Lộ ảnh QR hoặc truy cập trái phép bucket S3 | Đoán đường dẫn ảnh, dùng lại link cũ | Lấy được vé của người khác | Bucket private, Block Public Access, mã hóa SSE-S3; ảnh chỉ mở qua presigned URL hết hạn sau 300 giây, mỗi lần mở link vé tạo URL mới | Tuần 1: `Hinh05`, `Hinh06`, `Hinh17a`–`d` | Trung bình: ai biết `ticketId` thì mở được `GET /tickets/{id}/qr`. Hướng cải thiện: thêm mã bí mật riêng vào link gửi qua email |
| T7 | Endpoint quản trị không xác thực | Gọi thẳng `POST /events`, `POST /tickets/{id}/revoke`, `GET /stats` | Tạo sự kiện rác, thu hồi vé người khác, xem số liệu | Chưa có. Hiện chỉ dựa vào việc địa chỉ API không công khai | – | **Cao, chưa xử lý.** Hướng cải thiện: JWT authorizer của HTTP API, hoặc khóa quản trị lưu trong Secrets Manager mà Lambda kiểm tra trước khi xử lý |
| T8 | Spam đăng ký, chiếm chỗ | Gửi hàng loạt `POST /register`; một email đăng ký nhiều lần | Hết chỗ cho người thật | Ghi có điều kiện `registeredCount < capacity` nên không bao giờ vượt sức chứa (hết chỗ trả 409) | Smoke test ca "Sự kiện hết chỗ" | **Trung bình.** Chưa giới hạn số vé theo email và chưa giới hạn tốc độ. Hướng cải thiện: kiểm tra cặp (eventId, email) trước khi phát vé, bật throttling cho route `POST /register` |
| T9 | Dò vé hoặc làm quá tải API | Gửi liên tục QR ngẫu nhiên, gọi API dồn dập | Tốn chi phí, chậm hệ thống | Alarm Throttles cho từng hàm Lambda, alarm 5xx cho API; dashboard theo dõi số request và lỗi 4xx | `W3-04` – `W3-07` | Trung bình: chưa có alarm riêng khi lỗi 401 tăng đột biến. Hướng cải thiện: alarm theo ngưỡng 4xx |
| T10 | Lỗi hệ thống không ai biết | Lambda lỗi do sai cấu hình hoặc code | Người dùng đăng ký hoặc check-in thất bại mà không ai phát hiện | 13 alarm Errors, Throttles và 5xx gửi email qua SNS; log lưu 14 ngày | `W3-05`, `W3-06` (alarm chuyển ALARM và gửi email) | Thấp |
| T11 | Quyền IAM quá rộng | Một hàm bị khai thác dùng LabRole truy cập tài nguyên khác | Lan rộng sang toàn bộ tài khoản | Không có lựa chọn khác: Learner Lab chỉ cho dùng LabRole | – | **Chấp nhận** do giới hạn môi trường. Trên AWS thật: mỗi hàm một role chỉ có đúng quyền cần dùng |
| T12 | Nghe lén đường truyền | Bắt gói tin giữa trình duyệt và API | Lộ QR, email | API Gateway và GitHub Pages chỉ dùng HTTPS | – | Thấp |
| T13 | Lộ thông tin cá nhân | Lấy họ tên, email từ QR hoặc log | Vi phạm quyền riêng tư | QR không chứa họ tên hay email; DynamoDB mã hóa dữ liệu khi lưu; log chỉ ghi `ticketId` | Định dạng QR trong `W2-09` | Thấp |

## 4. Tóm tắt

| Mức rủi ro | Mối đe dọa |
|---|---|
| Cao | T7 (endpoint quản trị không xác thực) |
| Trung bình | T5, T6, T8, T9 |
| Thấp | T1, T2, T3, T4, T10, T12, T13 |
| Chấp nhận do giới hạn Learner Lab | T11 |

Ưu tiên cho tuần 4: thêm xác thực cho các endpoint quản trị (T7), giới hạn số vé theo email và tốc độ đăng ký (T8), alarm khi lỗi 401 tăng đột biến (T9), bật xoay khóa tự động định kỳ (T5).

## 5. Giám sát phát hiện mối đe dọa

| Mối đe dọa | Dấu hiệu trên CloudWatch | Alarm / chỉ số | Hành động khi phát hiện |
|---|---|---|---|
| T1 Làm giả QR, T9 dò vé | Số lỗi 4xx của API tăng vọt trong thời gian ngắn | Biểu đồ "HTTP API: so request, loi 4xx, 5xx" trên dashboard EventQR | Xem log `/aws/lambda/eventqr-checkin` để biết cổng và thời điểm; nếu cần thì giảm giới hạn tốc độ của route `POST /checkin` |
| T2 Quét trùng | Nhiều phản hồi 409 cho cùng một `ticketId` | Log của `eventqr-checkin` (kết quả ALREADY_CHECKED_IN kèm `gateId`) | Nhân viên cổng đối chiếu giờ và cổng check-in trước đó |
| T8 Spam đăng ký | Số lần gọi `eventqr-register` tăng bất thường, `registeredCount` tăng nhanh | Biểu đồ "Luot dang ky va check-in" | Tạm ngừng đăng ký sự kiện, kiểm tra email trùng trong bảng Tickets |
| T9 Quá tải | Lambda bị giới hạn chạy đồng thời | Alarm `eventqr-<hàm>-throttles` gửi email | Kiểm tra nguồn request, bật throttling ở API Gateway |
| T10 Lỗi hệ thống | Hàm Lambda báo lỗi hoặc API trả 5xx | Alarm `eventqr-<hàm>-errors` và `eventqr-api-5xx` gửi email | Đọc log CloudWatch của hàm đó, sửa và deploy lại; chạy `tests/smoke_test.sh` để xác nhận |
| T5 Xoay khóa thất bại | Hàm xoay khóa báo lỗi | Alarm `eventqr-rotate-key-errors` | Kiểm tra quyền `lambda add-permission` và log của `eventqr-rotate-key`; khóa hiện hành vẫn dùng được cho tới khi xoay thành công |

Đã kiểm chứng: gọi `eventqr-generate-qr` với dữ liệu rỗng 3 lần thì alarm `eventqr-generate-qr-errors` chuyển sang ALARM và gửi email cảnh báo (`W3-05`, `W3-06`). Chưa có alarm riêng cho lỗi 401 tăng đột biến; đây là việc cải thiện ở tuần 4.