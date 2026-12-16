# Nhật ký công việc cá nhân EventQR – Week 2

## 1. Nhật ký công việc

| STT | Ngày thực hiện | Thành viên | Công việc | Kết quả | Thời gian | Trạng thái |
|---:|---|---|---|---|---:|---|
| 1 | 16/12/2026 | Vạn Thành Phát | Khởi động AWS Academy Learner Lab, mở AWS Console và CloudShell, chuẩn bị môi trường làm việc tại Region `us-east-1`. | Đã chuẩn bị môi trường Learner Lab và CloudShell. Thực hiện kiểm tra danh tính bằng lệnh `aws sts get-caller-identity` để xác nhận môi trường làm việc. | 1 giờ | Hoàn thành |
| 2 | 16/12/2026 | Vạn Thành Phát | Triển khai và kiểm tra các Lambda nghiệp vụ, đồng thời kiểm tra API Gateway. | Ghi nhận các Lambda `eventqr-register`, `eventqr-generate-qr`, `eventqr-checkin`, `eventqr-stats` và API `eventqr-api`. Các function sử dụng Python 3.12. | 1 giờ 30 phút | Hoàn thành |
| 3 | 16/12/2026 | Vạn Thành Phát | Gửi request tạo sự kiện thông qua API. | Ghi nhận request `POST /events` trả HTTP 201. Sự kiện được tạo có Event ID `eve00f46839a`, tên `Hoi thao Cloud`, địa điểm `Hoi truong A`, thời gian bắt đầu `2026-12-20T08:00:00+07:00` và sức chứa 100 người. | 1 giờ | Hoàn thành |
| 4 | 16/12/2026 | Vạn Thành Phát | Gửi request đăng ký người tham dự vào sự kiện đã tạo. | Ghi nhận request `POST /register` trả HTTP 201. Ticket ID được cấp là `tk0088151e0d3f4734`; response có trường `qrUrl`. | 1 giờ 30 phút | Hoàn thành |
| 5 | 16/12/2026 | Vạn Thành Phát | Kiểm tra quá trình tạo QR, lưu QR lên Amazon S3 và gửi thông báo qua Amazon SNS. | QR được tạo và hiển thị, object được lưu trên S3 và email thông báo đã được nhận. Đường dẫn object S3: `qr/eve00f46839a/tk0088151e0d3f4734.png`. | 2 giờ | Hoàn thành |
| 6 | 16/12/2026 | Vạn Thành Phát | Chuẩn bị thông tin và môi trường CloudShell để thực hiện kiểm thử chức năng check-in. | Đã chuẩn bị các biến `API`, `EVENT`, `TICKET` phục vụ quá trình kiểm thử check-in. | 1 giờ | Hoàn thành |
| 7 | 16/12/2026 | Vạn Thành Phát | Kiểm thử hai request check-in đồng thời cho cùng một vé bằng script `double_checkin.sh`. | Ghi nhận một request trả HTTP 200 tại `gate-B` và request còn lại trả HTTP 409 với mã `ALREADY_CHECKED_IN` tại `gate-A`. Kết quả cho thấy chỉ có một request check-in thành công trong lần kiểm thử được ghi nhận. | 1 giờ | Hoàn thành |
| 8 | 16/12/2026 | Vạn Thành Phát | Truy vấn item vé trong Amazon DynamoDB để kiểm tra trạng thái sau check-in. | Ghi nhận item của vé trong bảng `eventqr-tickets` có trường `checkedInAt` và `gateId=gate-B`, phù hợp với kết quả kiểm thử check-in. | 1 giờ 30 phút | Hoàn thành |
| 9 | 16/12/2026 | Vạn Thành Phát | Kiểm tra thống kê sự kiện thông qua API stats. | Kết quả `/stats?eventId=eve00f46839a` trả HTTP 200, với `registered=1`, `checkedIn=1`, `checkInRate=1.0`, `counters.registeredCount=1` và `counters.checkedInCount=1`. | 1 giờ | Hoàn thành |
| 10 | 16/12/2026 | Vạn Thành Phát | Theo dõi CloudWatch Logs và thông tin thực thi Lambda để ghi nhận hoạt động của hệ thống. | Đã theo dõi log groups, log của Lambda check-in, log của Lambda stats, log streams và báo cáo thực thi. Hai kết quả REPORT của `eventqr-checkin` ghi nhận Duration lần lượt 315.12 ms và 334.93 ms; Max Memory Used 91 MB; Memory Size 256 MB. | 1 giờ | Hoàn thành |

> Bảng trên giữ nguyên ngày, thời lượng và trạng thái của worklog hiện có. Kết quả triển khai/kiểm thử được ghi theo worklog và thông tin em cung cấp; các đường dẫn ảnh nằm trong `evidence/week2/`.

### Kiểm thử bổ sung do em báo cáo

| Tình huống | Kết quả em báo cáo | Minh chứng/trạng thái |
|---|---|---|
| QR bị chỉnh sửa | HTTP 401 | Kết quả do em báo cáo; source có nhánh xác minh HMAC. |
| Vé hết hạn | HTTP 410 | Kết quả do em báo cáo; source có nhánh xử lý thời hạn QR. |
| Vé bị thu hồi | HTTP 403 | Kết quả do em báo cáo; source kiểm tra blocklist và trạng thái `REVOKED`. |
| Event có `capacity=1`, đăng ký tiếp theo | HTTP 409 | Kết quả do em báo cáo; source dùng conditional update để giới hạn capacity. |

Ngày/giờ và thời lượng của các trường hợp trên không được ghi trong worklog; chúng không nằm trong tổng 12 giờ 30 phút ở cuối tài liệu. Nguyên nhân lần `/stats` HTTP 400 không được ghi trong worklog. Workspace không có cấu hình CloudWatch Metrics, alarms hoặc dashboard.

## 2. Sử dụng công cụ AI hỗ trợ thực hiện dự án

**Công cụ AI sử dụng:** ChatGPT.

### 2.1. Nội dung sử dụng AI hỗ trợ

Trong quá trình thực hiện dự án EventQR – Week 2, em sử dụng ChatGPT để hỗ trợ tìm hiểu kiến thức, giải thích các vấn đề kỹ thuật và tham khảo phương pháp triển khai các chức năng trên AWS. Cụ thể:

- Tìm hiểu cách triển khai và sử dụng AWS Lambda, API Gateway để xây dựng các chức năng nghiệp vụ của hệ thống.
- Tìm hiểu quy trình tạo sự kiện, đăng ký người tham dự và phát hành vé điện tử có mã QR.
- Tham khảo cách tích hợp Amazon S3 để lưu trữ mã QR và Amazon SNS để gửi email thông báo.
- Tìm hiểu quy trình check-in, cơ chế ngăn chặn check-in trùng và phương pháp kiểm thử nhiều request đồng thời cho cùng một vé.
- Tìm hiểu cách truy vấn, kiểm tra dữ liệu trong Amazon DynamoDB và đối chiếu kết quả thống kê của hệ thống.
- Tham khảo cách sử dụng CloudWatch Logs để theo dõi hoạt động và kiểm tra thông tin thực thi của Lambda.
- Hỗ trợ phân tích lỗi phát sinh, giải thích response API và đề xuất hướng kiểm tra khi kết quả chưa như mong đợi.

### 2.2. Công việc cá nhân trực tiếp thực hiện

Sau khi tìm hiểu kiến thức và tham khảo hướng dẫn, em chủ động thực hiện các công việc trên môi trường AWS Academy Learner Lab:

- Trực tiếp khởi động Learner Lab, sử dụng AWS Console và CloudShell tại Region `us-east-1`.
- Thực hiện triển khai, kiểm tra các Lambda nghiệp vụ và API Gateway.
- Chủ động gửi request API để tạo sự kiện, đăng ký người tham dự và kiểm tra response trả về.
- Kiểm tra quá trình tạo mã QR, xác nhận QR được lưu trữ trên Amazon S3 và email thông báo được gửi qua Amazon SNS.
- Trực tiếp thực hiện kiểm thử hai request check-in đồng thời cho cùng một vé, quan sát và đối chiếu kết quả HTTP 200 và HTTP 409.
- Truy vấn dữ liệu trong DynamoDB để kiểm tra trạng thái vé sau khi check-in.
- Gọi API thống kê và kiểm tra số lượng vé đăng ký, số lượng vé đã check-in.
- Truy cập CloudWatch Logs để theo dõi hoạt động Lambda, kiểm tra log và ghi nhận thông tin thực thi.
- Chụp, sắp xếp ảnh minh chứng và tổng hợp kết quả thực hiện vào tài liệu Week 2.

Trong quá trình thực hiện, em chủ động thao tác, quan sát và kiểm tra kết quả thực tế trên AWS. Những nội dung do ChatGPT đề xuất được sử dụng để tham khảo, sau đó em lựa chọn hướng xử lý phù hợp và đối chiếu với kết quả thực tế trước khi ghi nhận vào báo cáo.

## 3. Tổng kết công việc cá nhân – Week 2

### 3.1. Kết quả đạt được

Trong Week 2, em tập trung triển khai và kiểm tra các chức năng nghiệp vụ cốt lõi của dự án EventQR trên nền tảng AWS, chuyển từ giai đoạn chuẩn bị cơ sở hạ tầng ở Week 1 sang thực hiện các chức năng chính của hệ thống.

Các kết quả đạt được:

- Chuẩn bị môi trường AWS Academy Learner Lab và CloudShell tại Region `us-east-1`.
- Triển khai và kiểm tra các Lambda phục vụ đăng ký, tạo QR, check-in và thống kê.
- Kiểm tra API Gateway phục vụ các chức năng của hệ thống.
- Tạo sự kiện thông qua API và nhận response HTTP 201.
- Đăng ký người tham dự, nhận Ticket ID và đường dẫn QR.
- Tạo QR, lưu trữ trên Amazon S3 và nhận email thông báo qua Amazon SNS.
- Kiểm thử hai request check-in đồng thời cho cùng một vé, ghi nhận một response HTTP 200 và một response HTTP 409 `ALREADY_CHECKED_IN`.
- Kiểm tra dữ liệu vé trong DynamoDB sau khi check-in.
- Kiểm tra thống kê sự kiện thông qua API stats.
- Theo dõi CloudWatch Logs và ghi nhận thông tin thực thi của Lambda.
- Lưu ảnh minh chứng theo các thư mục chức năng trong `evidence/week2/`.

Nhìn chung, Week 2 đã thực hiện và ghi nhận được luồng nghiệp vụ chính của EventQR, từ tạo sự kiện, đăng ký người tham dự, phát hành QR, gửi thông báo, check-in, lưu trạng thái vé đến thống kê và theo dõi hoạt động hệ thống.

### 3.2. Công việc cần tiếp tục

Theo kế hoạch triển khai dự án trong 4 tuần, các công việc tiếp theo được phân chia như sau:

**Week 3 – Tích hợp, bảo mật và giám sát hệ thống**

- Tích hợp và kiểm tra hoạt động liên kết giữa các dịch vụ AWS trong toàn bộ luồng nghiệp vụ EventQR.
- Rà soát và hoàn thiện các thiết lập bảo mật, quyền truy cập IAM và cách quản lý thông tin cấu hình, bí mật.
- Triển khai và hoàn thiện giám sát hệ thống bằng CloudWatch Logs, Metrics và alarms phù hợp.
- Tìm hiểu và áp dụng tự động hóa hoặc Infrastructure as Code (IaC) nếu phù hợp với phạm vi bài thực hành.
- Kiểm tra lại hoạt động của các chức năng sau khi tích hợp.

**Week 4 – Kiểm thử tổng thể và hoàn thiện báo cáo**

- Thực hiện kiểm thử tổng thể toàn bộ luồng nghiệp vụ từ tạo sự kiện đến đăng ký, phát hành QR, check-in và thống kê.
- Kiểm tra tính ổn định và xử lý các lỗi phát sinh trong quá trình kiểm thử.
- Rà soát và tối ưu chi phí sử dụng các dịch vụ AWS.
- Dọn dẹp các tài nguyên AWS không còn cần thiết theo yêu cầu bài thực hành.
- Hoàn thiện báo cáo, sắp xếp ảnh minh chứng và chuẩn bị nội dung demo dự án.

## 4. Tổng thời gian cá nhân

| Thành viên | Tổng thời gian |
|---|---:|
| Vạn Thành Phát | **12 giờ 30 phút** |
