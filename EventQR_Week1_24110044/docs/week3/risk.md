# Sổ đăng ký rủi ro EventQR — Week 3

> Đánh giá dựa trên source, evidence và kết quả Week 3 ngày 21–24/12/2026. Đây là risk register; biện pháp đề xuất không đồng nghĩa mọi rủi ro đã được xử lý.

## Mục lục

- [Sổ đăng ký rủi ro EventQR — Week 3](#sổ-đăng-ký-rủi-ro-eventqr--week-3)
  - [Mục lục](#mục-lục)
  - [1. Phạm vi và cách đánh giá](#1-phạm-vi-và-cách-đánh-giá)
  - [2. Danh sách rủi ro](#2-danh-sách-rủi-ro)
  - [3. Theo dõi xử lý](#3-theo-dõi-xử-lý)
  - [4. Liên kết tài liệu](#4-liên-kết-tài-liệu)

## 1. Phạm vi và cách đánh giá

Phạm vi gồm API và Lambda hiện có, HMAC secret, QR/S3, email SNS, dữ liệu ticket, quyền AWS và bằng chứng. Môi trường là AWS Academy Learner Lab; lệnh triển khai dùng execution role `LabRole`, còn ảnh caller identity hiển thị assumed role `voclabs`. Mức độ được đánh giá theo ảnh hưởng nếu rủi ro xảy ra. Biện pháp đề xuất không đồng nghĩa đã được cấu hình.

## 2. Danh sách rủi ro

| ID | Rủi ro | Nguyên nhân/điều kiện | Mức độ | Biện pháp giảm thiểu | Trạng thái ghi nhận |
|---|---|---|---|---|---|
| W3-R01 | Lộ khóa HMAC từ ảnh evidence | Ảnh Week 1 `13-secrets-manager-retrieve-success.jpg` hiển thị Secret Value | Nghiêm trọng | Hạn chế quyền truy cập/phát hành ảnh; đánh giá việc thu hồi khóa đã lộ theo quy trình được phê duyệt; không đưa key material vào tài liệu | Đã rotation từ `v1` sang `v2`; không có bằng chứng secret bị khai thác. Khóa cũ vẫn được giữ ở `AWSPREVIOUS` để hỗ trợ vé hiện hữu |
| W3-R02 | Thời gian chấp nhận khóa cũ sau rotation | `AWSPREVIOUS` tiếp tục được dùng để xác minh QR có `kid=v1` | Cao | Xác định và tuân thủ thời hạn giữ khóa cũ; khi không còn cần tương thích, loại bỏ khóa cũ theo quy trình | Check-in vé `v1` và `v2` sau rotation được báo cáo thành công; kiểm soát thời điểm loại bỏ `AWSPREVIOUS` vẫn cần quản lý |
| W3-R03 | Độ trễ làm mới HMAC key cache | `eventqr_common.py` cache key trong 300 giây mỗi execution environment | Trung bình | Xem xét TTL khi lập kế hoạch thay đổi khóa; kiểm tra hành vi sau thời gian cache | TTL 300 giây có trong source; kiểm thử rotation được báo cáo thành công |
| W3-R04 | Rò rỉ QR/link và dữ liệu cá nhân qua evidence | Email screenshot thể hiện recipient, QR link và unsubscribe URL | Cao | Hạn chế chia sẻ ảnh gốc; dùng bản che thông tin khi công bố; không ghi unsubscribe URL hoặc QR payload vào tài liệu | Ảnh đã được xem; báo cáo chỉ ghi email như dữ liệu đầu vào kiểm thử, không chép unsubscribe URL hoặc payload |
| W3-R05 | API nghiệp vụ chưa có authorizer theo deploy script | Route API được tạo không gắn authorizer; CORS API mới cho origin `*` | Cao | Bổ sung xác thực/ủy quyền và giới hạn CORS trước khi mở rộng sử dụng | Đặc điểm có trong `infra/week2_deploy.sh`; không thay đổi trong smoke test |
| W3-R06 | Counter ticket và trạng thái có thể lệch khi thao tác nhiều bước lỗi | Registration/check-in thực hiện update counter và ticket ở các thao tác riêng | Trung bình-Cao | Đánh giá transaction/idempotency/reconciliation; giám sát sai lệch | Giới hạn được mô tả trong source Week 2; smoke test thành công không loại trừ lỗi từng bước |
| W3-R07 | Các tín hiệu vận hành tổng quát không phát hiện trực tiếp từng mối đe dọa | Dashboard `EventQR-Week3` hiển thị Invocations, Errors và Throttles; 8 alarms theo dõi Errors/Throttles của 4 Lambda | Trung bình | Duy trì kiểm tra alarms/dashboard và xác minh SNS action khi cấu hình thay đổi; bổ sung metric chuyên biệt theo nhu cầu | 8 alarms có SNS action tới `eventqr-ticket-notify`; email đã nhận; `OK → ALARM → OK` được mô phỏng bằng `set-alarm-state`; cả 8 alarm ở trạng thái `OK` ngày 24/12/2026. Alarm không trực tiếp phát hiện QR giả, quét trùng, spam, Secret exposure hoặc IAM `AccessDenied` |
| W3-R08 | Cần duy trì chính sách lưu log phù hợp | Sáu log groups hiện có retention 14 ngày | Thấp | Rà soát retention khi thêm Lambda hoặc thay đổi yêu cầu lưu trữ | Evidence ngày 23/12 xác nhận retention 14 ngày cho sáu log groups |
| W3-R09 | Kết quả smoke test chưa thể chạy lại độc lập từ repository | Tổng kết được cung cấp ghi nhận 18 PASS, 0 FAIL; workspace không có thư mục `tests/` hoặc suite 18 test case | Trung bình | Lưu test runner và output có thể tái lập; kiểm tra status/body và dọn dữ liệu test an toàn | Kết quả tổng hợp 18/18 được ghi trong report; một số luồng có ảnh evidence; `scripts/loadtest/double_checkin.sh` là script riêng cho check-in đồng thời, không phải suite 18 test |
| W3-R10 | Cập nhật trạng thái ticket và blocklist có thể không đồng bộ nếu một thao tác thất bại | Revoke ghi trạng thái `REVOKED` trong `eventqr-tickets` và thông tin thu hồi vào `eventqr-blocklist` | Cao | Theo dõi lỗi từng thao tác; có quy trình đối soát để phát hiện và xử lý trạng thái không nhất quán | Route đã được kiểm thử; không mô tả hai cập nhật là transaction nguyên tử |
| W3-R11 | Chưa có kết quả kiểm thử trên nhiều thiết bị/trình duyệt | GitHub Pages check-in được kiểm tra; thông tin thiết bị, OS và browser không có trong ghi nhận hiện tại | Trung bình | Bổ sung kiểm thử trên các thiết bị/trình duyệt mục tiêu và ghi lại môi trường | Evidence ghi nhận check-in HTTP 200 và lần quét lại HTTP 409; không suy rộng thành kết quả mobile hoặc browser matrix |
| W3-R12 | Quyền IAM có thể rộng hơn nhu cầu nghiệp vụ | Sử dụng Learner Lab `LabRole` cho Lambda; chưa có policy detail trong evidence smoke test để đánh giá least privilege | Cao | Đối chiếu policy với các thao tác cần thiết của từng Lambda; thu hẹp quyền nếu policy thực tế rộng hơn nhu cầu | Chưa thể kết luận policy quá rộng từ evidence hiện có |
| W3-R13 | Gián đoạn dịch vụ AWS làm gián đoạn đăng ký, tạo QR hoặc check-in | Phụ thuộc API Gateway, Lambda, DynamoDB, S3, SNS và Secrets Manager | Cao | Duy trì quy trình vận hành và khôi phục phù hợp; rà soát phụ thuộc và yêu cầu sẵn sàng của từng dịch vụ | Không có kiểm thử sự cố dịch vụ thực tế được ghi nhận; Lambda Errors/Throttles là tín hiệu vận hành chung, không thay thế theo dõi sức khỏe/tính sẵn sàng từng dịch vụ |

## 3. Theo dõi xử lý

| ID rủi ro  | Người thực hiện | Hành động thực tế                                                                                                        | Ngày cập nhật | Trạng thái/kết quả                                                                              |
| ---------- | --------------- | ------------------------------------------------------------------------------------------------------------------------ | ------------- | ----------------------------------------------------------------------------------------------- |
| W3-R01–R03 | Vạn Thành Phát | Rà soát cơ chế HMAC, rotation và khả năng xác minh QR cũ/mới. | Week 3 | `v1` được gắn `AWSPREVIOUS`, `v2` được gắn `AWSCURRENT`; check-in hai vé thành công theo kết quả được cung cấp; automatic rotation Disabled. |
| W3-R04     | Vạn Thành Phát  | Kiểm soát nội dung evidence, không đưa unsubscribe URL hoặc QR payload vào báo cáo.                                      | 21/12/2026    | Đã áp dụng khi tổng hợp minh chứng.                                                             |
| W3-R05–R13 | Vạn Thành Phát | Triển khai, kiểm tra monitoring, dashboard, log retention, revoke ticket và các luồng smoke test trong Week 3. | Week 3 | Alarms/SNS, dashboard, retention 14 ngày, revoke và GitHub Pages check-in có kết quả tương ứng trong evidence Week 3. |

## 4. Liên kết tài liệu

- [Threat model](threat-model.md)
- [Báo cáo Week 3](report-week3.md)
- [Thiết kế Week 3](design.md)
- [Worklog Week 3](worklog.md)
