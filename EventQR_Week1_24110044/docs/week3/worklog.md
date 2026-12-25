# Nhật ký công việc cá nhân EventQR – Week 3

## 1. Nhật ký công việc

| STT | Ngày thực hiện | Thành viên | Công việc | Kết quả | Thời gian | Trạng thái |
|---:|---|---|---|---|---:|---|
| 1 | 21/12/2026 | Vạn Thành Phát | Triển khai EventQR trên AWS Academy Learner Lab, kiểm thử các chức năng chính, rà soát bảo mật HMAC và hoàn thiện tài liệu, minh chứng Week 3. | Triển khai và kiểm thử thành công các chức năng chính của hệ thống; hoàn thành rà soát, cập nhật tài liệu và minh chứng Week 3. | 1 giờ 15 phút | Hoàn thành |
| 2 | 22/12/2026 | Vạn Thành Phát | Xây dựng script kiểm tra, triển khai 8 CloudWatch Alarms theo dõi Errors và Throttles, kiểm thử SNS notification. | Tạo và xác minh 8 CloudWatch Alarms cho bốn Lambda; xác nhận email cảnh báo SNS qua bài kiểm thử có kiểm soát bằng mô phỏng trạng thái alarm và đưa alarm kiểm thử trở lại trạng thái OK. | 1 giờ 30 phút | Hoàn thành |
| 3 | 23/12/2026 | Vạn Thành Phát | Cấu hình CloudWatch Dashboard, log retention 14 ngày cho sáu Lambda log groups và kiểm thử chức năng thu hồi vé. | Tạo dashboard `EventQR-Week3`; xác minh retention 14 ngày cho sáu Lambda log groups; kiểm thử `POST /tickets/{id}/revoke` và xác minh kết quả trong DynamoDB. | 2 giờ 30 phút | Hoàn thành |
| 4 | 23/12/2026 | Vạn Thành Phát | Kiểm tra và xoay khóa HMAC; xác minh khóa cũ và khóa mới sau rotation. | Ghi nhận `v1` ở `AWSPREVIOUS`, `v2` ở `AWSCURRENT`; theo kết quả kiểm thử được cung cấp, vé dùng `kid=v1` và `kid=v2` đều check-in thành công. | 1 giờ 30 phút | Hoàn thành |
| 5 | 24/12/2026 | Vạn Thành Phát | Kiểm tra GitHub Pages trên điện thoại, hoàn thiện Threat Model, chạy smoke test và xác minh inventory AWS cuối kỳ. | Giao diện ghi nhận HTTP 200 và HTTP 409; tổng kết smoke test được cung cấp là 18 PASS, 0 FAIL; hoàn thiện `docs/week3/threat-model.md`; evidence cuối kỳ ghi nhận 6 Lambda, 8 alarms và Dashboard. | 3 giờ | Hoàn thành |
| 6 | 25/12/2026 | Vạn Thành Phát | Rà soát source code, tài liệu và minh chứng Week 3. | Kiểm tra, chỉnh sửa và cập nhật dự án lên GitHub. | 1 giờ | Hoàn thành |

### 4. Tổng thời gian cá nhân

| Thành viên | Tổng thời gian |
|---|---:|
| Vạn Thành Phát | **10 giờ 45 phút** |

## 2. Sử dụng công cụ AI hỗ trợ thực hiện dự án

**Công cụ AI sử dụng:** ChatGPT.

### 2.1. Nội dung sử dụng AI hỗ trợ

Trong Week 3, em sử dụng ChatGPT với mục đích tham khảo hướng dẫn kỹ thuật và hỗ trợ kiểm tra, đối chiếu thiết kế, cấu hình trong quá trình thực hiện dự án, cụ thể:

- Tham khảo hướng dẫn cấu hình và kiểm tra CloudWatch Alarms, CloudWatch Dashboard và log retention.
- Tham khảo cách kiểm tra SNS notification khi CloudWatch Alarm thay đổi trạng thái.
- Tham khảo cách kiểm tra HMAC key rotation và ý nghĩa của hai version stage `AWSCURRENT`, `AWSPREVIOUS`.
- Tham khảo các trường hợp cần kiểm tra đối với chức năng thu hồi vé (Ticket Revocation).
- Đối chiếu thiết kế và cấu hình kỹ thuật để phát hiện những điểm có thể chưa chính xác hoặc cần điều chỉnh.

ChatGPT chỉ được sử dụng như công cụ hướng dẫn tham khảo và hỗ trợ đối chiếu kỹ thuật. Em trực tiếp thực hiện các thao tác triển khai, cấu hình, chạy lệnh, kiểm thử và xác minh kết quả trên AWS.

### 2.2. Công việc cá nhân trực tiếp thực hiện

- Trực tiếp thao tác trên AWS Academy Learner Lab để cấu hình và kiểm tra CloudWatch Alarms, Dashboard và retention của các Lambda log groups.
- Trực tiếp kiểm thử luồng SNS notification bằng cách mô phỏng chuyển trạng thái alarm; thao tác này không tạo lỗi Lambda thực tế.
- Thực hiện kiểm tra HMAC rotation và đối chiếu version stages; theo kết quả kiểm thử được cung cấp, vé dùng khóa cũ và khóa mới đều check-in thành công.
- Kiểm tra chức năng revoke, giao diện GitHub Pages và kết quả check-in; rà soát inventory AWS cuối kỳ.
- Chạy smoke test, đối chiếu source code, notes và evidence; hoàn thiện Threat Model, báo cáo và Worklog Week 3.

## 3. Tổng kết công việc cá nhân – Week 3

### 3.1. Kết quả đạt được

- Tạo và kiểm tra CloudWatch Dashboard `EventQR-Week3`, gồm các widget Lambda Errors/Throttles và Lambda Invocations.
- Cấu hình và xác minh 8 CloudWatch Alarms theo dõi Errors và Throttles của bốn Lambda; kiểm tra email SNS notification. Chuyển trạng thái `OK → ALARM → OK` được mô phỏng bằng `set-alarm-state`, không phải do tạo lỗi Lambda thực tế.
- Xác minh retention 14 ngày cho sáu Lambda log groups.
- Kiểm thử `POST /tickets/{id}/revoke`: ticket hợp lệ được ghi nhận `REVOKED`, blocklist được cập nhật; kiểm tra ticket không tồn tại và thử check-in vé đã thu hồi. Hai cập nhật ticket và blocklist không được khẳng định là một transaction nguyên tử.
- Xoay khóa HMAC với `v1` ở `AWSPREVIOUS` và `v2` ở `AWSCURRENT`; theo kết quả kiểm thử được cung cấp, vé dùng `kid=v1` và `kid=v2` đều check-in thành công.
- Kiểm tra GitHub Pages trên điện thoại; evidence giao diện ghi nhận check-in thành công HTTP 200 và quét trùng HTTP 409.
- Hoàn thiện Threat Model Week 3; tổng kết smoke test được cung cấp là 18 PASS, 0 FAIL.
- Xác minh inventory cuối kỳ: 6/6 Lambda ở trạng thái `Active`, `LastUpdateStatus` là `Successful` trên Python 3.12; 8 alarms ở trạng thái `OK` và Dashboard `EventQR-Week3` tồn tại.

**Ghi chú về kết quả kiểm thử:** Kết quả smoke test 18 PASS, 0 FAIL là tổng kết được cung cấp. Repository không có automated test suite đầy đủ và output theo từng trường hợp để chạy lại toàn bộ bộ test.

### 3.2. Công việc dự kiến thực hiện trong Week 4

- **Kiểm thử tổng thể hệ thống:** Kiểm tra lại các chức năng chính của EventQR, bao gồm đăng ký sự kiện, đăng ký vé, tạo mã QR, check-in, thống kê và thu hồi vé; kiểm tra các trường hợp lỗi và khả năng xử lý khi phát sinh tình huống bất thường.
- **Tối ưu chi phí AWS:** Rà soát mức sử dụng tài nguyên, kiểm tra chi phí phát sinh và điều chỉnh cấu hình phù hợp với nhu cầu triển khai trong môi trường AWS Academy Learner Lab.
- **Dọn dẹp tài nguyên AWS:** Kiểm tra các tài nguyên không còn cần thiết sau quá trình kiểm thử; thực hiện xóa hoặc giải phóng tài nguyên phù hợp, đồng thời bảo đảm không ảnh hưởng đến các thành phần cần giữ lại cho báo cáo và demo.
- **Hoàn thiện báo cáo:** Tổng hợp kết quả triển khai, kiểm thử, giám sát, bảo mật và tối ưu chi phí; cập nhật tài liệu kỹ thuật cùng các hình ảnh minh chứng.
- **Chuẩn bị demo cuối kỳ:** Hoàn thiện kịch bản trình diễn, chuẩn bị dữ liệu kiểm thử và kiểm tra lại các chức năng cần trình bày để bảo đảm hệ thống hoạt động ổn định khi demo.

## 4. Tổng thời gian cá nhân

| Thành viên | Tổng thời gian |
|---|---:|
| Vạn Thành Phát | **10 giờ 45 phút** |
