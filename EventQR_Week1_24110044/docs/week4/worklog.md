# Nhật ký công việc cá nhân EventQR – Week 4

## 1. Nhật ký công việc

| STT | Ngày thực hiện | Người thực hiện | Công việc | Kết quả | Thời gian | Trạng thái |
|---:|---|---|---|---|---:|---|
| 1 | 31/12/2026 | Vạn Thành Phát | Kiểm thử tổng thể các chức năng EventQR trên giao diện local: đăng ký vé, QR, check-in, thống kê và thu hồi vé. | Em kiểm tra các luồng chính; đăng ký và QR hiển thị, check-in hợp lệ HTTP 200, check-in lặp HTTP 409, revoke vé test HTTP 200 `REVOKED`. | 50 phút | Hoàn thành |
| 2 | 31/12/2026 | Vạn Thành Phát | Kiểm tra cấu hình Admin Authentication và các route quản trị. | Em xác minh Authorizer `CUSTOM`; các ca kiểm thử ghi nhận HTTP 401, 200, 400 và 404. Em không khẳng định đã kiểm thử đầy đủ ma trận xác thực cho cả ba route. | 45 phút | Hoàn thành |
| 3 | 31/12/2026 | Vạn Thành Phát | Kiểm thử quy tắc Email Uniqueness và unit tests module đăng ký. | Em ghi nhận lần đăng ký đầu HTTP 201, email trùng HTTP 409 `EMAIL_ALREADY_REGISTERED`; 3 unit tests PASS. | 35 phút | Hoàn thành |
| 4 | 31/12/2026 | Vạn Thành Phát | Kiểm thử hai yêu cầu check-in đồng thời cho cùng một vé. | Em ghi nhận một yêu cầu HTTP 200 và yêu cầu còn lại HTTP 409 `ALREADY_CHECKED_IN`. | 40 phút | Hoàn thành |
| 5 | 31/12/2026 | Vạn Thành Phát | Chuẩn bị dữ liệu và chạy load test `POST /checkin` trong AWS CloudShell với 5 workers; kiểm tra kết quả. | Em ghi nhận 500 HTTP 200, 0 HTTP 409, 0 lỗi; thời gian 7.62 giây; throughput 65.64 req/s; P50 63.35 ms; P95 83.95 ms. Đây là 500 request với 5 workers, không phải 500 người dùng đồng thời. | 1 giờ 15 phút | Hoàn thành |
| 6 | 31/12/2026 | Vạn Thành Phát | Kiểm tra PITR của `eventqr-tickets`, khôi phục sang bảng mới và xác minh dữ liệu. | Em xác minh `eventqr-tickets-restore-w4` ở trạng thái `ACTIVE`; dữ liệu thực tế đã được kiểm tra, scan evidence có 27 items. | 55 phút | Hoàn thành |
| 7 | 31/12/2026 | Vạn Thành Phát | Đối chiếu AWS Pricing Calculator/Cost Explorer và kiểm tra cấu hình tối ưu chi phí. | Em ghi nhận Calculator khoảng USD 1.20/tháng; Cost Explorer MTD khoảng USD 1.24 ở cấp tài khoản, không quy toàn bộ cho EventQR. Em xác minh 4 bảng DynamoDB `PAY_PER_REQUEST` và 7 Lambda log groups retention 14 ngày. | 55 phút | Hoàn thành |
| 8 | 31/12/2026 | Vạn Thành Phát | Kiểm kê tài nguyên AWS EventQR và rà soát retention, tài nguyên cần giữ. | Em ghi nhận 8 CloudWatch alarms được giữ; S3 có 26 objects, khoảng 13.9 KiB; em giữ các tài nguyên cần thiết và không xóa tài nguyên AWS. | 1 giờ 5 phút | Hoàn thành |
| 9 | 31/12/2026 | Vạn Thành Phát | Chạy Final Demo local, thao tác giao diện và chụp ảnh minh chứng. | Em chạy Python 3.12.10 tại `http://127.0.0.1:8765/` và lưu 5 ảnh demo trong [evidence/week4/09-final-demo/](../../evidence/week4/09-final-demo/). | 45 phút | Hoàn thành |
| 10 | 31/12/2026 | Vạn Thành Phát | Đối chiếu và hoàn thiện tài liệu Week 4 với kết quả, số liệu và minh chứng đã xác nhận. | Em đồng bộ nội dung tài liệu báo cáo, kiểm thử, chi phí, cleanup, demo và ghi chú; không sửa mã nguồn hoặc triển khai AWS trong quá trình hoàn thiện tài liệu. | 1 giờ 59 phút | Hoàn thành |
| 11 | 01/01/2027 | Vạn Thành Phát | Quay video demo EventQR và kiểm tra lại nội dung, thao tác, kết quả hiển thị trong video. | Em trực tiếp quay video trình diễn hệ thống, kiểm tra lại các thao tác trên giao diện và bảo đảm nội dung demo thể hiện đúng hoạt động của EventQR. | 30 phút | Hoàn thành |
|  |  | **Tổng** | **11 hạng mục công việc** | **Tổng thời gian thực hiện trong hai ngày 31/12/2026 và 01/01/2027.** | **10 giờ 14 phút** | **Hoàn thành** |

## 2. Sử dụng công cụ AI hỗ trợ thực hiện dự án

**Công cụ AI sử dụng:** ChatGPT.

### 2.1. Nội dung sử dụng AI hỗ trợ

Em sử dụng ChatGPT để tham khảo hướng dẫn kỹ thuật và hỗ trợ kiểm tra, đối chiếu thiết kế/cấu hình. Cụ thể, em tham khảo ChatGPT để:

- Hướng dẫn kỹ thuật AWS CLI và PowerShell; giải thích cách cấu hình, kiểm tra và đối chiếu kết quả AWS.
- Hỗ trợ phân tích lỗi trong quá trình triển khai và kiểm thử; hướng dẫn đọc kết quả HTTP, log, CloudWatch, DynamoDB và dữ liệu load test.
- Hỗ trợ đọc, phân tích AWS Pricing Calculator và Cost Explorer; làm rõ phạm vi estimate và số liệu cấp tài khoản.

ChatGPT chỉ hỗ trợ tư vấn, giải thích, hướng dẫn, kiểm tra; ChatGPT không trực tiếp triển khai AWS hoặc chạy kiểm thử thay em.

### 2.2. Công việc cá nhân trực tiếp thực hiện

- Em trực tiếp thao tác PowerShell, AWS Console và AWS CloudShell để triển khai/cấu hình các phần việc Week 4, chạy kiểm thử, xác minh kết quả và chụp ảnh minh chứng.
- Em trực tiếp kiểm tra, cấu hình và xác minh API Gateway, Lambda, DynamoDB, S3, CloudWatch, SNS, Secrets Manager và các route/Authorizer liên quan.
- Em trực tiếp gửi kiểm thử đăng ký email trùng; chuẩn bị dữ liệu, chạy 500 request check-in và kiểm tra `summary.json` cùng `results.csv`.
- Em trực tiếp kiểm tra PITR, khôi phục bảng DynamoDB riêng và xác minh dữ liệu trên bảng phục hồi.
- Em trực tiếp mở AWS Pricing Calculator và Cost Explorer, đánh giá cấu hình chi phí, rà soát inventory và cập nhật/xác minh retention log.
- Em trực tiếp chạy local server, mở giao diện EventQR, kiểm tra response và chụp năm ảnh Final Demo.
- Em trực tiếp rà soát, hoàn thiện và lưu tài liệu Week 4.

## 3. Tổng kết công việc cá nhân – Week 4

### 3.1. Kết quả đạt được

- Em hoàn thành kiểm thử tổng thể các luồng EventQR gồm đăng ký vé, QR, check-in, thống kê, thu hồi vé và xử lý email trùng.
- Em kiểm tra cấu hình Admin Authentication cho `POST /events`, `POST /tickets/{id}/revoke` và `GET /stats`; em ghi nhận các response kiểm thử thực tế nhưng không khẳng định đã xác thực thành công đầy đủ cả ba route.
- Em xác minh Email Uniqueness: đăng ký lần đầu HTTP 201; đăng ký lại cùng email HTTP 409 `EMAIL_ALREADY_REGISTERED`.
- Em kiểm thử concurrent check-in cùng một vé: một yêu cầu HTTP 200, yêu cầu còn lại HTTP 409 `ALREADY_CHECKED_IN`.
- Em hoàn thành load test `POST /checkin` với 500 request và 5 workers: 500 HTTP 200, 0 HTTP 409, 0 lỗi; thời gian 7.62 giây; throughput 65.64 req/s; P50 63.35 ms; P95 83.95 ms. Đây không phải bài kiểm thử 500 người dùng đồng thời.
- Em diễn tập khôi phục DynamoDB PITR từ `eventqr-tickets` sang `eventqr-tickets-restore-w4`; bảng ở trạng thái `ACTIVE` và dữ liệu thực tế đã được kiểm tra.
- Em hoàn thành Cost Analysis và rà soát tối ưu cấu hình: Pricing Calculator khoảng USD 1.20/tháng; Cost Explorer MTD khoảng USD 1.24 ở cấp tài khoản, không quy toàn bộ cho EventQR. Em xác minh bốn bảng dùng `PAY_PER_REQUEST` và bảy Lambda log groups có retention 14 ngày.
- Em hoàn thành kiểm kê tài nguyên AWS và chuẩn hóa retention liên quan; em giữ các tài nguyên cần thiết và không xóa tài nguyên AWS.
- Em hoàn thành Final Demo local bằng Python 3.12.10 tại `http://127.0.0.1:8765/`; em lưu năm ảnh minh chứng trong [evidence/week4/09-final-demo/](../../evidence/week4/09-final-demo/).
- Em hoàn thiện tài liệu và ghi chú Week 4 dựa trên kết quả, số liệu và minh chứng đã xác nhận.

### 3.2. Công việc dự kiến tiếp theo

Em không còn hạng mục Week 4 nào chưa hoàn thành trong phạm vi công việc đã ghi nhận. Nếu cần tiếp tục, em sẽ rà soát lại tài liệu và minh chứng trước khi nộp, đồng thời chuẩn bị trình bày các kết quả Week 4.

## 4. Tổng thời gian cá nhân

| Người thực hiện | Tổng thời gian |
|---|---:|
| Vạn Thành Phát | **10 giờ 14 phút (10,23 giờ) ** |

