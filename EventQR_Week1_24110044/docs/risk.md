# Sổ đăng ký rủi ro EventQR

> **Phạm vi:** Đây là hồ sơ rủi ro nền tảng ở Week 1. Các yêu cầu nghiệp vụ Week 2 đã được thực hiện; rủi ro hiện tại và hướng cải thiện kỹ thuật được cập nhật riêng trong [risk register Week 2](week2/risk.md). Các mô tả lịch sử dưới đây không phải điều kiện còn thiếu để hoàn thành Week 2.

## Mục đích và phạm vi

Tài liệu ghi nhận rủi ro dựa trên notes/evidence hiện có và các rủi ro thiết kế khi phát triển EventQR. Đây là đánh giá định tính, không phải kết quả kiểm thử bảo mật hay xác minh trực tiếp AWS. Mức độ ảnh hưởng và khả năng xảy ra là đánh giá tương đối.

## Danh sách rủi ro

| ID | Rủi ro | Hiện trạng/biện pháp đã ghi nhận | Rủi ro còn lại và ưu tiên |
|---|---|---|---|
| R01 | Lộ HMAC Secret hoặc thông tin nhạy cảm | Secret được lưu trong Secrets Manager; không đưa giá trị vào tài liệu. | Có ảnh evidence truy xuất Secret Value và ảnh khác có thể chứa email, Account ID, ARN hoặc URL. Không chia sẻ ảnh chưa che; cân nhắc thay Secret nếu ảnh đã công khai. **Cao** |
| R02 | Quyền IAM quá rộng hoặc thiếu quyền | Có LabRole trong VocLabs; quyền Lambda chưa được xác minh đầy đủ. | Chưa xác nhận policy/trust relationship và quyền thực tế theo từng tài nguyên. Chỉ cấp quyền tối thiểu trong giới hạn lab. **Cao** |
| R03 | Truy cập S3 ngoài dự kiến | Notes/evidence ghi nhận Block all public access bật, Bucket owner enforced, ACL disabled và SSE-S3. | Presigned URL cho phép truy cập tạm thời cho người sở hữu URL; không chia sẻ URL còn hiệu lực và dùng thời hạn/quyền tối thiểu. Chưa xác minh cấu hình live. **Trung bình-Cao** |
| R04 | Check-in trùng hoặc QR giả mạo | Chưa có triển khai nghiệp vụ check-in/HMAC được xác nhận. | Nếu triển khai mà thiếu xác minh chữ ký, kiểm tra trạng thái và ghi nhận nguyên tử, vé có thể bị giả mạo hoặc dùng lặp. Đây là rủi ro thiết kế chưa được xử lý bằng code. **Cao** |
| R05 | Mất dữ liệu hoặc không khôi phục được | PITR của `eventqr-tickets` được ghi nhận bật với thời gian khôi phục 35 ngày. | Chưa có restore drill; chưa có bằng chứng PITR cho `eventqr-events` và `eventqr-blocklist`. Cần xác định backup/khôi phục phù hợp và kiểm thử trước khi phụ thuộc dữ liệu. **Cao** |
| R06 | Hạn chế quyền và thời gian tồn tại của VocLabs | Notes ghi nhận môi trường AWS Academy VocLabs và LabRole. | Quyền có thể bị giới hạn; tài nguyên/phạm vi sử dụng phụ thuộc môi trường lab. Không giả định có thể chỉnh IAM hoặc tài nguyên ngoài quyền được cấp. **Trung bình-Cao** |
| R07 | TTL được hiểu là xóa tức thời | TTL `expiresAt` được ghi nhận bật trên Blocklist. | DynamoDB TTL xóa theo tiến trình nền. Ứng dụng phải tự kiểm tra thời hạn; chưa có xử lý nghiệp vụ được xác nhận. **Trung bình** |
| R08 | Email SNS không đến người nhận | Email Subscription hiện được ghi nhận `Confirmed`; evidence/notes ghi nhận Publish thủ công và nhận email thử. | Không có tích hợp Lambda; việc Publish thành công không chứng minh mọi email nghiệp vụ sẽ được giao. Cần xác nhận subscription và kiểm tra nhận thư khi triển khai. **Trung bình** |
| R09 | Secret không đọc được hoặc không thể xoay vòng | Secret `eventqr/hmac-key` có bằng chứng truy xuất bằng Console; Rotation đang `Disabled`. | Chưa xác nhận Lambda retrieval/HMAC. Sai khác tên field giữa notes và ảnh cần đối chiếu; chưa có quy trình đổi key. **Cao trước khi dùng nghiệp vụ** |
| R10 | Tài liệu/evidence không phản ánh cùng thời điểm | Có ảnh cũ hiển thị chưa có S3 Tags; notes/thông tin cập nhật ghi nhận Tags đã bổ sung. | Không thể suy ra trạng thái AWS live hiện tại chỉ từ ảnh; cần ghi thời điểm và đối chiếu trước khi công bố kết luận. **Trung bình** |

## Biện pháp kiểm soát và hành động

### Secret và thông tin định danh

- Không ghi Secret Value, credentials, session token hoặc Presigned URL đầy đủ vào tài liệu, mã nguồn, log hay Git.
- Ảnh truy xuất Secret cần được che trong bản dùng để chia sẻ; không sửa/xóa ảnh evidence gốc trong phạm vi tài liệu này.
- Nếu ảnh chứa Secret đã được chia sẻ ra ngoài phạm vi kiểm soát, chủ sở hữu cần đánh giá việc thay Secret qua quy trình được phép. Không tự thay đổi Secret trong nhiệm vụ tài liệu.
- Rà soát và che email, Account ID, ARN, URL và các dữ liệu định danh khác trước khi đưa project lên nơi công khai.

### IAM, S3 và môi trường VocLabs

- Xác minh quyền Lambda và LabRole theo đúng tài nguyên/thao tác cần thiết; không dùng quyền rộng để né lỗi.
- Giữ Block all public access, Bucket owner enforced, ACL disabled và mã hóa S3 theo cấu hình được ghi nhận; cần kiểm tra trực tiếp nếu cần xác nhận trạng thái hiện tại.
- Cấp Presigned URL theo quyền tối thiểu và thời hạn ngắn phù hợp; không đưa URL còn hiệu lực vào evidence công khai.
- Khi gặp giới hạn VocLabs, ghi nhận lỗi và giới hạn môi trường; không tìm cách vượt quyền hoặc sửa LabRole trái phạm vi được cấp.

### Check-in, dữ liệu và vận hành

- Khi phát triển, xác minh HMAC ở backend, kiểm tra vé hết hạn/blocklist và ghi nhận check-in bằng cập nhật có điều kiện/nguyên tử để tránh xử lý đồng thời trùng lặp.
- Không dựa vào việc TTL đã xóa item để quyết định vé có hiệu lực.
- Xác định backup/khôi phục cho từng bảng cần thiết; kiểm thử phục hồi. PITR được ghi nhận cho Tickets không thay thế kiểm thử restore.
- Theo dõi SNS delivery và xác nhận email nhận thực tế; không xem Publish thành công là xác nhận người nhận đã nhận thư.
- Giữ tách biệt dữ liệu thử nghiệm và dữ liệu nghiệp vụ; không đưa dữ liệu kiểm thử vào báo cáo như dữ liệu thật.

## Trạng thái theo dõi

Rủi ro Secret, IAM và tích hợp nghiệp vụ còn tồn tại. S3 security controls, SNS subscription và các cấu hình DynamoDB được ghi nhận qua notes/evidence, nhưng trạng thái AWS hiện tại chưa được xác minh trực tiếp. Các kiểm soát chưa có bằng chứng thì không được xem là đã hoàn thành.
