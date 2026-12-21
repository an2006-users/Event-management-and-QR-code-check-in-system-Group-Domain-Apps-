# Sổ đăng ký rủi ro EventQR — Week 3

> Đánh giá dựa trên source, sáu ảnh smoke test, ảnh tài khoản/deploy và thông tin kết quả được cung cấp ngày 21/12/2026. Đây là risk register, không phải xác nhận đã xử lý các rủi ro.

## Mục lục

1. [Phạm vi và cách đánh giá](#1-phạm-vi-và-cách-đánh-giá)
2. [Danh sách rủi ro](#2-danh-sách-rủi-ro)
3. [Theo dõi xử lý](#3-theo-dõi-xử-lý)
4. [Liên kết tài liệu](#4-liên-kết-tài-liệu)

## 1. Phạm vi và cách đánh giá

Phạm vi gồm API và Lambda hiện có, HMAC secret, QR/S3, email SNS, dữ liệu ticket, quyền AWS và bằng chứng. Lệnh triển khai dùng execution role `LabRole`; ảnh caller identity hiển thị assumed role `voclabs`. Mức độ được đánh giá theo ảnh hưởng nếu rủi ro xảy ra. Biện pháp đề xuất không đồng nghĩa đã được cấu hình.

## 2. Danh sách rủi ro

| ID | Rủi ro | Nguyên nhân/điều kiện | Mức độ | Biện pháp giảm thiểu | Trạng thái ghi nhận |
|---|---|---|---|---|---|
| W3-R01 | Lộ khóa HMAC từ ảnh evidence | Ảnh Week 1 `13-secrets-manager-retrieve-success.jpg` hiển thị Secret Value | Nghiêm trọng | Hạn chế quyền truy cập/phát hành ảnh; thực hiện quy trình thu hồi/thay khóa được phê duyệt; không đưa key material vào tài liệu | Rủi ro đã được nhận diện; chưa xoay khóa trong lần kiểm tra này |
| W3-R02 | Không xác minh được QR cũ sau key rotation | Kết quả version list chỉ có `AWSCURRENT`; chưa có `AWSPREVIOUS` | Cao | Thực hiện rotation theo quy trình; kiểm thử QR mới và QR cũ; giữ khóa cũ trong thời gian tương thích theo thiết kế | Chưa xoay khóa; tương thích QR cũ chưa được kiểm thử |
| W3-R03 | Khóa trong Lambda cache sau khi Secret thay đổi | `eventqr_common.py` cache key trong 300 giây mỗi execution environment | Cao | Thiết kế rotation chấp nhận độ trễ cache; kiểm thử cả container reuse và thời điểm refresh; tránh xóa khóa cũ quá sớm | Cache 300 giây có trong source; chưa kiểm thử rotation |
| W3-R04 | Rò rỉ QR/link và dữ liệu cá nhân qua evidence | Email screenshot thể hiện recipient, QR link và unsubscribe URL | Cao | Hạn chế chia sẻ ảnh gốc; dùng bản che thông tin khi công bố; không ghi unsubscribe URL hoặc QR payload vào tài liệu | Ảnh đã được xem; báo cáo chỉ ghi email như dữ liệu đầu vào kiểm thử, không chép unsubscribe URL hoặc payload |
| W3-R05 | API nghiệp vụ chưa có authorizer theo deploy script | Route API được tạo không gắn authorizer; CORS API mới cho origin `*` | Cao | Bổ sung xác thực/ủy quyền và giới hạn CORS trước khi mở rộng sử dụng | Đặc điểm có trong `infra/week2_deploy.sh`; không thay đổi trong smoke test |
| W3-R06 | Counter ticket và trạng thái có thể lệch khi thao tác nhiều bước lỗi | Registration/check-in thực hiện update counter và ticket ở các thao tác riêng | Trung bình-Cao | Đánh giá transaction/idempotency/reconciliation; giám sát sai lệch | Giới hạn được mô tả trong source Week 2; smoke test thành công không loại trừ lỗi từng bước |
| W3-R07 | Thiếu quan sát và cảnh báo chủ động | Không có evidence về CloudWatch Alarms, SNS alarm actions hoặc dashboard trong đợt này | Trung bình-Cao | Tạo và kiểm thử alarms cho bốn Lambda; xác nhận SNS delivery; thiết lập dashboard theo dõi Invocations, Errors, Duration và API requests | Chưa có kết quả cấu hình/kiểm thử các mục này trong phạm vi ngày 21/12 |
| W3-R08 | Log lưu lâu hơn chính sách dự kiến | Chưa có minh chứng đặt retention 14 ngày cho bốn log group | Trung bình | Cấu hình và kiểm tra retention từng log group | Hạng mục chưa thực hiện theo kết quả được cung cấp |
| W3-R09 | Smoke test phụ thuộc thao tác thủ công | `tests/smoke_test.sh` không có trong repository; request chạy thủ công | Trung bình | Viết test thực thi được, kiểm tra status/body và dọn dữ liệu test an toàn | Smoke test ngày 21/12 chạy thủ công |
| W3-R10 | Endpoint thu hồi vé chưa được tích hợp | `POST /tickets/{id}/revoke` không có trong routes của deploy script được rà soát | Trung bình-Cao | Tích hợp endpoint và kiểm thử trạng thái vé/revoke trước khi sử dụng | Không có kết quả tích hợp trong ngày 21/12 |
| W3-R11 | Chưa có bằng chứng kiểm thử GitHub Pages/mobile | Không có ảnh hoặc kết quả kiểm thử trang và check-in trên điện thoại trong bộ evidence Week 3 | Trung bình | Kiểm tra luồng trình duyệt/điện thoại và ghi nhận kết quả thực tế | Chưa có kết quả trong phạm vi được rà soát |
| W3-R12 | Quyền IAM có thể rộng hơn nhu cầu nghiệp vụ | Sử dụng Learner Lab `LabRole` cho Lambda; chưa có policy detail trong evidence smoke test để đánh giá least privilege | Cao | Đối chiếu policy với các thao tác cần thiết của từng Lambda; thu hẹp quyền nếu policy thực tế rộng hơn nhu cầu | Chưa thể kết luận policy quá rộng từ evidence hiện có |

## 3. Theo dõi xử lý

| ID rủi ro | Người phụ trách/phối hợp | Hành động thực tế | Ngày cập nhật | Trạng thái/kết quả |
|---|---|---|---|---|
| W3-R01–R03 | Phát; phối hợp khi triển khai rotation | Chưa có thao tác rotation ghi nhận | 21/12/2026 | Cần xử lý theo quy trình quản lý khóa |
| W3-R04 | Phát | Không chép unsubscribe URL hoặc QR payload vào báo cáo | 21/12/2026 | Hạn chế phát hành evidence |
| W3-R05–R12 | Theo phạm vi từng hạng mục | Không có thay đổi cấu hình ngoài triển khai source và smoke test được ghi nhận | 21/12/2026 | Các biện pháp giảm thiểu vẫn là khuyến nghị |

## 4. Liên kết tài liệu

- [Threat model](threat-model.md)
- [Báo cáo Week 3](report-week3.md)
- [Thiết kế Week 3](design.md)
- [Worklog Week 3](worklog.md)
