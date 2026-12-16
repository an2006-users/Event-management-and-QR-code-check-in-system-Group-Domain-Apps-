# Sổ đăng ký rủi ro EventQR — Week 2

## 1. Mục tiêu và cách đánh giá

Week 2 đã hoàn thành các mục tiêu nghiệp vụ và kết quả được ghi nhận trong source, Worklog và evidence. Tài liệu này đánh giá rủi ro vận hành/kỹ thuật còn lại và các hướng cải thiện sau khi hoàn thành; các rủi ro không phải điều kiện nghiệm thu còn thiếu. Mức độ **Cao/Trung bình/Thấp** là đánh giá định tính theo ảnh hưởng tiềm tàng và khả năng xảy ra.

## 2. Danh sách rủi ro

| ID | Rủi ro / nguyên nhân | Ảnh hưởng | Mức độ | Phòng tránh / cách xử lý | Hiện trạng |
|---|---|---|---|---|---|
| W2-R01 | AWS Academy Learner Lab có credential, quyền và vòng đời lab giới hạn. | Deploy, invoke hoặc truy cập dịch vụ có thể thất bại khi session/role hết hạn; tài nguyên có thể không bền vững. | Trung bình-Cao | Dùng role/CloudShell được cấp; không lưu credential trong repository; lưu thông tin region và resource cần thiết. | Worklog/evidence ghi nhận Learner Lab; script triển khai tham chiếu `LabRole`. |
| W2-R02 | Workspace không chứa IAM policy export cho các Lambda. | Lambda có thể thiếu quyền DynamoDB/S3/SNS/Secrets Manager hoặc có quyền quá rộng. | Cao | Cấp quyền theo nguyên tắc least privilege và tài nguyên cụ thể khi hoàn thiện cấu hình IAM. | Script khai báo role `LabRole`; policy chi tiết không nằm trong workspace. |
| W2-R03 | Các biến `QR_BUCKET`, `TOPIC_ARN` và package Lambda tác động trực tiếp tới QR/email. | Thiếu biến hoặc dependency gây lỗi import, upload, publish hoặc cold start. | Cao | Quản lý biến môi trường và package nhất quán với source; ghi lỗi import/dịch vụ trong CloudWatch khi phát sinh. | Source và deploy script khai báo các biến và cách đóng gói. |
| W2-R04 | `infra/week2_deploy.sh` tạo route mới không khai báo authorizer; API mới dùng CORS `AllowOrigins=["*"]`; route có sẵn không được reconcile đầy đủ. | API có thể được gọi không xác thực; route drift có thể trỏ sai Lambda. | Cao | Khi đưa ra ngoài lab, giới hạn CORS và cấu hình xác thực phù hợp; quản lý route theo cấu hình tập trung. | Đây là hành vi trong source deploy. |
| W2-R05 | `registeredCount` tăng trước khi ghi ticket. Nếu `put_item` ticket lỗi sau reserve, counter có thể vượt số vé thực tế. | Capacity bị giảm không đúng và thống kê counter lệch. | Trung bình-Cao | Dùng transaction hoặc cơ chế bù trừ/idempotency trong lần cải tiến được phê duyệt; đối chiếu counter với ticket records. | Thứ tự thao tác này có trong register source. |
| W2-R06 | Stats đếm qua GSI `eventId-index`; GSI có eventual consistency và query dùng filter/phân trang. | Kết quả có thể trễ sau cập nhật; cấu hình index sai hoặc dữ liệu nhiều trang ảnh hưởng truy vấn. | Trung bình | Giữ xử lý pagination; diễn giải đúng eventual consistency; so sánh ticket count với event counters. | Stats source xử lý pagination; GSI được tham chiếu trong source. |
| W2-R07 | Check-in update ticket và tăng event counter là hai thao tác riêng. | Ticket có thể đã `CHECKED_IN` nhưng `checkedInCount` chưa tăng nếu bước sau lỗi. | Cao | Dùng transaction/outbox hoặc cơ chế reconcile/idempotent counter trong lần cải tiến phù hợp. | Source thực hiện conditional update ticket rồi tăng counter riêng. |
| W2-R08 | Race check-in cần conditional write và ánh xạ lỗi DynamoDB chính xác. | Thiếu condition có thể cho phép dùng vé lặp; xử lý lỗi sai có thể trả status không đúng. | Cao | Giữ điều kiện `status=ISSUED` và `attribute_not_exists(checkedInAt)`; mở rộng test để script assert đúng status. | Worklog/evidence ghi nhận một HTTP 200 và một HTTP 409; script chỉ in status/body. |
| W2-R09 | QR payload, ảnh QR và presigned URL có thể được dùng như dữ liệu truy cập vé. | Người có ảnh/link có thể dùng ticket hoặc truy cập object trong thời hạn URL. | Cao | Không công khai QR/payload/URL; giữ bucket private; áp dụng TTL ngắn và quy trình xử lý vé bị lộ. | Source dùng HMAC và presigned URL mặc định 300 giây; em báo cáo QR được tạo. |
| W2-R10 | Source và ảnh Secrets Manager dùng schema `kid`/`key`, nhưng `notes/secrets-manager.txt` cũ mô tả `hmacKey`; cache khóa 300 giây và automatic rotation đang Disabled theo ảnh. | Tài liệu sai schema có thể gây cấu hình sai; thay khóa thủ công có thể làm quy trình rotation thiếu nhất quán. | Cao | Đồng bộ tài liệu với schema thực tế; giới hạn `GetSecretValue`; thiết kế quy trình thay/rotation khóa an toàn. | Ảnh `evidence/07-testing/13-secrets-manager-retrieve-success.jpg` thể hiện `kid`/`key`; `22-secrets-manager-rotation-status.jpg` thể hiện rotation Disabled. |
| W2-R11 | S3 QR bucket/key/presigned URL phụ thuộc `QR_BUCKET`, quyền role và thời hạn ký. | Lỗi upload/redirect hoặc chia sẻ object ngoài ý muốn. | Cao | Giữ bucket private, cấp quyền tối thiểu, giới hạn thời hạn URL và tránh lưu URL đầy đủ trong tài liệu. | Worklog/evidence ghi nhận object QR đã lưu tại bucket nêu trong tài liệu; source dùng key `qr/{eventId}/{ticketId}.png`. |
| W2-R12 | SNS topic/subscription và delivery phụ thuộc ARN, quyền và trạng thái subscription. | Publish có thể lỗi hoặc email không đến; email có thể vào spam. | Trung bình | Quản lý ARN/subscription và phân biệt HTTP đăng ký với kết quả gửi email bất đồng bộ. | Source publish qua `TOPIC_ARN`; em báo cáo đã nhận email. |
| W2-R13 | Logging nghiệp vụ trong source còn hạn chế; ảnh log group hiển thị `retentionInDays=None`; workspace không có cấu hình alarm/dashboard. | Khó chẩn đoán lỗi bất đồng bộ, thống kê, quyền; log không có thời hạn lưu được cấu hình trong ảnh. | Trung bình-Cao | Bổ sung log có cấu trúc, không ghi PII/QR/Secret; cấu hình retention, metrics và alarm phù hợp. | Ảnh hiển thị log groups/streams và REPORT values; source không cấu hình alarm/dashboard. |
| W2-R14 | Evidence có thể chứa định danh, email, URL unsubscribe, QR hoặc presigned URL. | Lộ thông tin cá nhân hoặc link truy cập tạm thời khi chia sẻ. | Cao | Giữ ảnh gốc; dùng bản đã che theo quy trình được duyệt khi phát hành ra ngoài; không chép Secret vào tài liệu. | 20 file JPG Week 2 nằm trong `evidence/week2/`; ảnh Week 1 cũng có dữ liệu định danh và URL truy cập. |
| W2-R15 | Tên ảnh QR/S3/SNS từng bị gán nhầm trong nội dung trước đó. | Người đọc có thể liên kết nhầm ảnh với chức năng. | Thấp | Dùng đúng đường dẫn inventory: QR `W2-06-anh-qr.jpg`, S3 `W2-07-s3-qr.jpg`, email `W2-08-email-ve.jpg`. | Các đường dẫn notes/report đã được đối chiếu với inventory. |
| W2-R16 | `/stats` từng trả HTTP 400; source trả 400 khi thiếu/rỗng `eventId`. | Không xác định được nguyên nhân request cũ từ thông tin worklog hiện có. | Trung bình | Ghi query parameter và response cùng request ID trong log an toàn ở các lần test tiếp theo. | Worklog ghi nhận lỗi 400 và một kết quả 200; nguyên nhân lần 400 không có trong worklog. |
| W2-R17 | `infra/week2_teardown.sh` xóa bốn Lambda/API và `.api_url`; deploy script có thể ghi đè `.api_url`. | Mất tài nguyên hoặc URL local nếu chạy nhầm môi trường. | Cao | Review phạm vi teardown, target account/Region và file `.api_url` trước thao tác được duyệt. | Phạm vi tác động được khai báo trong teardown script. |
| W2-R18 | `evidence/07-testing/13-secrets-manager-retrieve-success.jpg` hiển thị Secret Value của khóa HMAC ở dạng đọc được. | Người có quyền đọc ảnh có thể ký QR giả hợp lệ; đây là lộ khóa mật mã, không chỉ lộ metadata. | Rất cao | Hạn chế quyền truy cập ảnh; thay/thu hồi khóa và đánh giá phạm vi phát hành theo quy trình quản trị; không công khai ảnh chứa value. | Ảnh đã được xem; automatic rotation Disabled theo `22-secrets-manager-rotation-status.jpg`. |
| W2-R19 | `architecture.jpg` thể hiện revoke/rotate-key và CloudWatch alarm→SNS như thành phần kiến trúc. | Người đọc có thể nhầm chức năng thiết kế với chức năng đã triển khai trong Week 2. | Trung bình | Ghi rõ sơ đồ là kiến trúc mục tiêu; chỉ mô tả là đã triển khai khi có source/config tương ứng. | Không có Lambda/route revoke, rotate-key hoặc cấu hình alarm/dashboard trong source/deploy Week 2. |

## 3. Rủi ro theo dịch vụ

### AWS Academy và IAM

LabRole/credentials của Learner Lab có giới hạn theo môi trường. Không lưu credential tạm trong source, notes hoặc Git. Khi gặp AccessDenied, xác định action/resource bị từ chối và giới hạn quyền theo yêu cầu của lab.

### Lambda, API Gateway và dependencies

Source dùng các biến môi trường, module `eventqr_common` và package `qrcode`. `infra/week2_deploy.sh` có quy trình đóng gói và cấu hình function. API mới được tạo với CORS `AllowOrigins=["*"]`, không khai báo authorizer; route đã tồn tại có thể không được script cập nhật. Những hành vi này tạo rủi ro cấu hình và drift khi chạy lại trên API cũ.

### DynamoDB và check-in

Conditional update bảo đảm một request thắng trạng thái vé theo source. Worklog/evidence ghi nhận một HTTP 200 và một HTTP 409. Event counter tăng sau đó là thao tác riêng và có thể lệch nếu bước sau lỗi. Registration cũng reserve counter trước khi put ticket. Transaction hoặc cơ chế reconcile/idempotency là các hướng cải tiến để giảm drift.

### QR, S3, SNS và Secrets Manager

QR và presigned URL là dữ liệu truy cập nhạy cảm. S3 bucket nên giữ private và role giới hạn quyền. Source và ảnh Secret cùng thể hiện schema `kid`/`key`; ghi chú Week 1 mô tả `hmacKey`. Ảnh Secret có value khóa HMAC đọc được, trong khi automatic rotation Disabled; khóa/evidence cần được quản lý theo quy trình an toàn. Source publish SNS sau khi tạo QR; Worklog/evidence ghi nhận đã nhận email.

### CloudWatch và bằng chứng

Ảnh CloudWatch hiển thị hai log streams và các REPORT values; log groups được liệt kê có `retentionInDays=None`. Workspace không có cấu hình CloudWatch Metrics, alarms hoặc dashboard. Evidence Week 2 có email, URL unsubscribe, QR hoặc URL ký; evidence Week 1 còn có ảnh Secret Value. Việc chia sẻ evidence cần giới hạn quyền, không phát hành ảnh chứa Secret Value.

## 4. Đánh giá sau khi hoàn thành Week 2

- **Rủi ro được xử lý trong source:** conditional check-in, chữ ký HMAC, kiểm tra blocklist và capacity condition.
- **Kết quả được ghi nhận:** QR/S3, email SNS, một HTTP 200/một HTTP 409 cho concurrent check-in, stats HTTP 200 và CloudWatch REPORT.
- **Hướng cải thiện kỹ thuật:** bảo vệ ảnh Secret Value; tăng tính nhất quán các thao tác counter/ticket; thêm idempotency; giới hạn CORS và bổ sung authorizer phù hợp; hoàn thiện log retention/metrics; phân biệt sơ đồ mục tiêu với source Week 2. Các nội dung này không làm thay đổi việc Week 2 đã hoàn thành các luồng nghiệp vụ đã kiểm thử.
- **Thông tin kết quả được ghi trong worklog:** HTTP 401 cho QR bị chỉnh sửa, HTTP 410 cho vé hết hạn, HTTP 403 cho vé bị thu hồi và HTTP 409 khi event capacity bằng 1; nguyên nhân lần `/stats` HTTP 400 không được ghi lại.
