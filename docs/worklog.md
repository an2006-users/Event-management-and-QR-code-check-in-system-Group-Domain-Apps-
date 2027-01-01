# Worklog

## Tuần 1 (08/12 – 11/12/2026)
## Thời gian làm chung
| Ngày | Hình thức | Nội dung | Kết quả | Số giờ |
|:---|:---|:---|:---|:---|
| 08/12 | Làm chung (cả nhóm) | Tìm hiểu đề tài, thống nhất phân chia công việc, quy ước cách đặt tên và tag; chốt kiến trúc cho bài, data model; mỗi người dựng hạ tầng trên tài khoản Learner Lab của mình và đối chiếu kết quả | Quy ước, hạ tầng nền trên 2 tài khoản | 2.0 |
| 09–10/12 | Làm chung (cả nhóm) | Cùng viết báo cáo tuần 1: lý thuyết dịch vụ, thiết kế, hạ tầng, kiểm tra giới hạn Learner Lab, rủi ro, chi phí, khai báo AI; ghép ảnh bằng chứng | docs/Bao_cao_cuoi_ki_tuan_1.pdf | 4.0 |
| 11/12 | Làm chung (cả nhóm) | Kiểm tra lại báo cáo, repo, worklog; chụp chi phí cuối tuần; nộp bài | Nộp báo cáo tuần 1 | 1.0 |

## Thời gian thực hiện công việc được phân chia và tìm hiểu:
## Sinh viên: Trương Hưởng Ân - MSSV: 24110005
| Date | Task performed | Hours | AWS services / resources | Evidence (link / file) | Problems & how solved |
|---|---|---|---|---|---|
| 08/12 | Kiểm tra tài khoản Learner Lab; tạo S3 bucket (private, SSE-S3, Block Public Access), gắn tag | 1.0 | S3 (eventqr-24110005-qr), CloudShell | evidence/week1/Hinh04-tai-khoan-cloudshell.png, evidence/week1/Hinh05-s3-ma-hoa-sse-s3.png, evidence/week1/Hinh06-s3-chan-public.png, evidence/week1/Hinh07-s3-tags.png | `aws configure get region` trả rỗng → dùng `echo $AWS_REGION`. Gõ sai MSSV tạo bucket eventqr-2411005-qr → xóa, tạo lại đúng tên |
| 08/12 | Tạo 3 bảng DynamoDB, bật PITR (tickets) và TTL (blocklist) | 1.0 | DynamoDB (eventqr-events, eventqr-tickets, eventqr-blocklist) | evidence/week1/Hinh08-dynamodb-3-bang.png, evidence/week1/Hinh09-tickets-pitr.png | Bị kẹt trong trình xem `less` nên lệnh tạo bảng blocklist không chạy → đặt `AWS_PAGER=""`, tạo bổ sung |
| 08/12 | Tạo SNS topic + subscription email; tạo secret khóa HMAC; kiểm tra tag | 1.0 | SNS (eventqr-ticket-notify), Secrets Manager (eventqr/hmac-key) |  evidence/week1/Hinh10-sns-confirmed.jpeg, evidence/week1/Hinh11-sns-email-test.png, evidence/week1/Hinh12-secret-tags.png, evidence/week1/Hinh15-kiem-tra-tag.png | Tag Editor không trả kết quả → dùng `aws resourcegroupstaggingapi get-resources` |
| 09/12 | Tạo Lambda eventqr-hello-fn + HTTP API, kiểm thử gọi API | 1.0 | Lambda (Python 3.12, LabRole), API Gateway (HTTP API) |  evidence/week1/Hinh13-lambda-labrole.png, evidence/week1/Hinh14-api-hello.png, lambdas/hello/lambda_function.py | Console mặc định tạo role mới (Learner Lab không cho) → bật Custom execution role, chọn LabRole |
| 09/12 | Thử bật rotation cho secret | 0.5 | Secrets Manager, Lambda | evidence/week1/Hinh16-rotation-loi-quyen.png | Secrets Manager không gọi được Lambda (thiếu quyền) → ghi nhận, kế hoạch cấp quyền bằng `lambda add-permission` ở tuần 3; bỏ tick "Rotate immediately" để không làm hỏng secret |
| 09/12 | Vẽ sơ đồ kiến trúc (draw.io) và 2 biểu đồ tuần tự (PlantUML) | 2.0 | – | docs/architecture.drawio, docs/Sequence_CheckIn.png, docs/Sequence_DangKy.png | - |
| 09/12 | Thử presigned URL thời hạn 120 giây | 0.5 | S3 |  evidence/week1/Hinh17a-presign-tao-url.png, evidence/week1/Hinh17b-presign-truy-cap.png, evidence/week1/Hinh17c-presign-het-han.png, evidence/week1/Hinh17d-tep-goc-con.png  | – |
| 10/12 | Chuẩn bị repo GitHub, README, worklog; đồng bộ sơ đồ kiến trúc với báo cáo | 1.5 | – | README.md | - |
| Total  | | **8.5** | | | |


## Sinh viên: Vạn Thành Phát - MSSV: 24110044
| STT | Ngày thực hiện | Thành viên | Công việc | Kết quả | Thời gian | Trạng thái |
|---:|---|---|---|---|---|---|
| 1 | 10-12-2026 | Vạn Thành Phát | Chuẩn bị tài khoản AWS Academy VocLabs, môi trường AWS và xác định Region `us-east-1`. | Đã ghi nhận môi trường AWS Academy VocLabs và truy cập AWS Console/CloudShell. Không lưu Account ID, ARN hoặc thông tin xác thực trong worklog. | 1 giờ | Hoàn thành |
| 2 | 10-12-2026 | Vạn Thành Phát | Tạo và cấu hình Amazon S3: bảo mật bucket, mã hóa, Tags, upload/download và Presigned URL. | Bucket được cấu hình theo ghi chú evidence; Block all public access bật, Object Ownership là Bucket owner enforced, ACL disabled và mã hóa SSE-S3. Đã thử upload/download file mẫu và Presigned URL. Tags S3 đã được bổ sung theo thông tin cập nhật; chưa lưu QR Code từ ứng dụng. | 1 giờ | Hoàn thành |
| 3 | 10-12-2026 | Vạn Thành Phát | Tạo ba bảng Amazon DynamoDB: `eventqr-events`, `eventqr-tickets`, `eventqr-blocklist`; cấu hình khóa chính, GSI, TTL, PITR và Tags. | Đã ghi nhận `eventqr-events` với PK `eventId`, `eventqr-tickets` với PK `ticketId` và GSI `eventId-index`, cùng `eventqr-blocklist` với PK `ticketId` và TTL `expiresAt`. PITR được ghi nhận bật cho bảng Tickets; Tags đã bổ sung cho cả ba bảng theo thông tin cập nhật. Các item kiểm thử và truy vấn cơ bản đã được ghi nhận, nhưng chưa có code ứng dụng. | 1 giờ | Hoàn thành |
| 4 | 10-12-2026 | Vạn Thành Phát | Tạo Amazon SNS Topic `eventqr-ticket-notify`, cấu hình Email Subscription, xác nhận subscription và thử gửi email; ghi nhận Tags. | Email Subscription có trạng thái `Confirmed`; đã thử Publish thông báo thủ công và ghi nhận email thử nghiệm được nhận. Tags SNS đã được bổ sung theo thông tin cập nhật. Việc gửi email chỉ là kiểm thử thủ công, chưa tích hợp AWS Lambda. | 1 giờ 30 phút | Hoàn thành |
| 5 | 10-12-2026 | Vạn Thành Phát | Tạo Secret `eventqr/hmac-key`, kiểm tra truy xuất bằng AWS Console và trạng thái Automatic Rotation. | Secret được ghi nhận tồn tại; truy xuất bằng Console đã được kiểm tra và Automatic Rotation đang `Disabled`. Không ghi Secret Value, mật khẩu hoặc credentials trong worklog. Chưa có bằng chứng Lambda đọc Secret hoặc ký/xác minh HMAC. | 1 giờ | Hoàn thành |
| 6 | 10-12-2026 | Vạn Thành Phát | Tạo AWS Lambda `eventqr-hello-fn` bằng Python 3.12 và kiểm thử function. | Lambda test ghi nhận thực thi thành công và trả dữ liệu mẫu. Đây là function kiểm tra kết nối, chưa phải logic nghiệp vụ EventQR. | 1 giờ | Hoàn thành |
| 7 | 10-12-2026 | Vạn Thành Phát | Tạo Amazon API Gateway HTTP API `eventqr-http-api`, cấu hình route `GET /hello` và kiểm tra phản hồi. | Đã ghi nhận HTTP API, route `GET /hello`, stage `$default` và phản hồi HTTP 200. Đây là kiểm thử kết nối API Gateway–Lambda, không phải API nghiệp vụ hoàn chỉnh. | 1 giờ | Hoàn thành |
| 8 | 10-12-2026 | Vạn Thành Phát | Kiểm thử độc lập DynamoDB, S3, SNS, Secrets Manager, Lambda, API Gateway và CloudWatch; lưu bằng chứng theo thư mục evidence. | Đã ghi nhận truy vấn DynamoDB, upload/download S3, Presigned URL, Publish SNS, truy xuất Secret bằng Console, Lambda test, API HTTP 200 và CloudWatch log. Các kiểm thử là độc lập hoặc ở mức kết nối cơ bản; chưa kiểm thử luồng ứng dụng đầu-cuối. | 1 giờ 30 phút | Hoàn thành |
| 9 | Chưa xác định | Chưa xác định | Nghiệp vụ EventQR như quản lý sự kiện, phát hành vé, tạo QR/HMAC và check-in vẫn chưa triển khai. | Chưa có source code hoặc bằng chứng tích hợp cho đăng ký sự kiện, phát hành vé, ký/xác minh HMAC, chống check-in trùng và thống kê. | Chưa ghi nhận | Chưa thực hiện |


### Tổng hợp
| Thành viên | Làm chung | Làm riêng | Tổng |
|---|---|---|---|
| Trương Hưởng Ân | 6.0 | 8.5 | 14.5 |
| Vạn Thành Phát | 6.0 | 9 | 15 |

Mỗi sinh viên tối thiểu 8 giờ/tuần.

## Tuần 2 (14/12 – 18/12/2026)

### Thời gian làm chung

| Ngày | Hình thức | Nội dung | Kết quả | Số giờ |
|---|---|---|---|---|
| 15/12 | Làm chung (cả nhóm) | Cùng tìm hiểu cách hoạt động của luồng đăng ký và check-in: gọi Lambda bất đồng bộ, ký HMAC cho QR, ghi có điều kiện trên DynamoDB, presigned URL; thống nhất chức năng, API route và phân chia việc tuần 2 | Danh sách task tuần 2 | 2 |
| 18/12 | Làm chung (cả nhóm) | Kiểm tra lại repo, worklog, báo cáo; nộp báo cáo tuần 2 | Nộp tuần 2 | 0.5 |

### Sinh viên: Trương Hưởng Ân – MSSV: 24110005

| Date | Task performed | Hours | AWS services / resources | Evidence | Problems & how solved |
|---|---|---|---|---|---|
| 16/12 | Viết 4 hàm Lambda (register, generate-qr, checkin, stats) và đưa lên GitHub | 2.0 | Lambda, DynamoDB, S3, SNS, Secrets Manager | `22729c7`, `e90d5b2`, `fb191d6`, `d75a82e`, `a64c89a` | – |
| 16/12 | Viết script deploy/teardown, trang đăng ký, trang check-in, script test đồng thời, đưa lên GitHub | 1.0 | Lambda, API Gateway | `1ac4dc6`, `b601ac9`, `310dd75`, `689646e`, `e075189` | – |
| 16/12 | Deploy 4 Lambda và HTTP API eventqr-api (5 route) | 0.5 | Lambda, API Gateway, CloudShell | [W2-01](../evidence/week2/W2-01-deploy.png) – [W2-03](../evidence/week2/W2-03-api-routes.png) | Script báo `invalid option name: pipefail` do xuống dòng CRLF → `sed -i 's/\r$//'` |
| 16/12 | Test tạo sự kiện, đăng ký, ảnh QR trong S3, email SNS | 1.0 | API Gateway, Lambda, DynamoDB, S3, SNS | [W2-04](../evidence/week2/W2-04-post-events.png) – [W2-08](../evidence/week2/W2-08-email-ve.png) | `POST /register` trả 500, log báo `reserved keyword: capacity` -> dùng `ExpressionAttributeNames` (#cap), deploy lại (`40c2552`) |
| 16/12 | Test check-in 200/409, 401, 410, 403, sự kiện hết chỗ 409 | 1.0 | Lambda, DynamoDB | [W2-09](../evidence/week2/W2-09-checkin-200-409.png) – [W2-13](../evidence/week2/W2-13-register-het-cho.png) | Tab CloudShell mới mất biến `API` -> mỗi khối lệnh tự đọc lại `.api_url` |
| 16/12 | Test 2 cổng quét cùng lúc, thống kê, log CloudWatch | 0.5 | Lambda, DynamoDB, CloudWatch | [W2-14](../evidence/week2/W2-14-checkin-dong-thoi.png) – [W2-16b](../evidence/week2/W2-16b-cloudwatch-report.png) | 2 log stream cùng lúc (Lambda chạy song song), chỉ 1 request check-in thành công |
| 16/12 | Sửa lỗi hàm register khi đăng ký vé trả 500, deploy lại | 0.5 | Lambda, DynamoDB, CloudWatch | `40c2552` | Log CloudWatch báo `ValidationException: reserved keyword: capacity` -> dùng `ExpressionAttributeNames` (`#cap`) thay cho tên thuộc tính trong `ConditionExpression`, chạy lại script deploy |
| 16/12 | Upload ảnh bằng chứng tuần 2 lên GitHub | 0.5 | – | `3a9c0de`, `c4b7c98`, `eda2dc2`, `dff366d`, `76eb856` | – |
| 17/12 | Đối chiếu lại phần của thành viên nhóm| 0.5 | Secrets Manager | – | –  |
| 17/12 | Viết worklog, chuẩn bị báo cáo tuần 2 | 1.0 | – | docs/worklog.md | – |
| | **Tổng** | 8.5 | | | |

### Tổng hợp
| Thành viên | Làm chung | Làm riêng | Tổng |
|---|---|---|---|
| Trương Hưởng Ân | 2.5 | 8.5 | 11 |

## Tuần 3 (21/12 – 25/12/2026)
### Thời gian làm chung

| Ngày | Hình thức | Nội dung | Kết quả | Số giờ |
|---|---|---|---|---|
| 21/12 | Làm chung (cả nhóm) | Lên kế hoạch tuần 3, chia việc: Ân làm thu hồi vé, xoay khóa, GitHub Pages, threat model; Phát làm alarm, dashboard, chạy kiểm thử trên tài khoản thứ hai | Kế hoạch tuần 3 | 0.5 |
| 25/12 | Làm chung (cả nhóm) | Kiểm tra lại repo, worklog, báo cáo; nộp báo cáo tuần 3 | Nộp tuần 3 | 1.0 |

### Sinh viên: Trương Hưởng Ân – MSSV: 24110005
| Date | Task performed | Hours | AWS services / resources | Evidence | Problems & how solved |
|---|---|---|---|---|---|
| 21/12 | Đưa script kiểm thử tự động tests/smoke_test.sh (14 ca) lên repo, chạy sau khi deploy: 14 PASS, 0 FAIL | 0.5 | API Gateway, Lambda, DynamoDB, CloudShell | [W3-01](../evidence/week3/W3-01-smoke-test.png) | – |
| 22/12 | Viết hàm thu hồi vé POST /tickets/{id}/revoke (đổi vé sang REVOKED, ghi Blocklist), thêm hàm và route vào script deploy, deploy lại | 0.5 | Lambda, API Gateway, DynamoDB | [W3-02](../evidence/week3/W3-02-deploy-revoke.png) | `git pull` bị lỗi do file trên CloudShell đã bị sửa → bỏ thay đổi cục bộ bằng `git checkout` rồi pull lại |
| 22/12 | Thêm 4 ca thu hồi vé vào smoke test, chạy: 18 PASS, 0 FAIL | 0.5 | Lambda, DynamoDB, CloudShell | [W3-03a](../evidence/week3/W3-03a-smoke-test-loi-thong-ke.png), [W3-03](../evidence/week3/W3-03-smoke-test-18-ca.png) | Ca thống kê FAIL do script còn số vé mong đợi cũ (`registeredCount==3`) → sửa thành 4 |
| 22/12 | Soạn bản đầu script giám sát CloudWatch | 0.5 | CloudWatch | – | Đưa nhầm file vào thư mục EventQR_Week1_24110044 của Phát → xóa khỏi repo; theo kế hoạch phần giám sát do Phát phụ trách, Phát tạo lại ở infra/ |
| 23/12 | Đưa script giám sát lên đúng thư mục infra/, chạy trên tài khoản 9923-8242-0471: 11 alarm (Errors, Throttles từng hàm Lambda, lỗi 5xx của API) gửi về SNS, dashboard EventQR, lưu log 14 ngày | 0.5 | CloudWatch, SNS, Lambda, API Gateway | [W3-04](../evidence/week3/W3-04-monitoring-script.png) | Alarm mới tạo ở trạng thái INSUFFICIENT_DATA → chờ vài phút tự chuyển OK |
| 23/12 | Thử alarm: gọi generate-qr với dữ liệu rỗng 3 lần, alarm chuyển ALARM và nhận email cảnh báo; chạy smoke test và kiểm tra dashboard (0 lỗi 5xx) | 0.5 | CloudWatch, SNS, Lambda | [W3-05a](../evidence/week3/W3-05a-goi-ham-loi.png), [W3-05](../evidence/week3/W3-05-alarm-trigger.png), [W3-06](../evidence/week3/W3-06-email-alarm.png), [W3-07](../evidence/week3/W3-07-dashboard.png) | Email đầu tiên nhận được là email OK của các alarm mới, không phải ALARM → lọc Gmail theo tên alarm để tìm đúng email cảnh báo |
| 23/12 | Viết hàm rotate-key (4 bước createSecret, setSecret, testSecret, finishSecret), cấp quyền cho Secrets Manager gọi hàm, deploy | 1.0 | Lambda, Secrets Manager | [W3-08](../evidence/week3/W3-08-deploy-rotate-key.png) | Script deploy báo không tìm thấy lambdas/rotate_key/lambda_function.py do file tải lên giữ tên gốc → đổi tên đúng quy ước rồi deploy lại |
| 23/12 | Viết và chạy tests/rotation_test.sh: khóa xoay từ kid v1 sang v2, vé cũ (v1) vẫn check-in được nhờ AWSPREVIOUS; smoke test sau khi xoay vẫn 18 PASS | 1.0 | Secrets Manager, Lambda, DynamoDB | [W3-09](../evidence/week3/W3-09-rotation-test.png), [W3-10](../evidence/week3/W3-10-smoke-test-sau-xoay.png) | Lỗi quyền gọi Lambda ở tuần 1 đã xử lý bằng lambda add-permission; vé phát ngay sau khi xoay vẫn ký bằng v1 do generate-qr giữ khóa tối đa 5 phút, vé vẫn hợp lệ |
| 23/12 | Bật GitHub Pages; tạo sự kiện, đăng ký vé trên trang register; quét QR trên trang checkin bằng camera sau điện thoại và webcam laptop: lần đầu hợp lệ (200), lần quét lại báo vé đã dùng (409) | 1.5 | API Gateway, Lambda, S3, GitHub Pages | [W3-11a](../evidence/week3/W3-11a-trang-dang-ky-tao-su-kien.png), [W3-11b](../evidence/week3/W3-11b-trang-dang-ky-ve-qr.png), [W3-12](../evidence/week3/W3-12-quet-qr-ok.png), [W3-13](../evidence/week3/W3-13-quet-qr-409.png), [W3-14](../evidence/week3/W3-14-dien-thoai-quet-ok.png), [W3-15](../evidence/week3/W3-15-dien-thoai-quet-409.png) | Camera quét liên tục nên kết quả 200 bị ghi đè bởi lần quét sau (409) → đăng ký vé mới, rút camera ra ngay khi thấy kết quả; lần đầu quét nhầm vé của script kiểm thử |
| 24/12 | Viết threat model docs/threat-model.md: 6 tài sản cần bảo vệ, ranh giới tin cậy, 13 mối đe dọa (cách tấn công, biện pháp, minh chứng, rủi ro còn lại), tóm tắt mức rủi ro và phần giám sát bằng CloudWatch | 1.5 | Secrets Manager, S3, DynamoDB, API Gateway, CloudWatch | [threat-model.md](threat-model.md) | Đối chiếu từng biện pháp với ảnh bằng chứng tuần 2, tuần 3; phát hiện endpoint quản trị chưa xác thực (T7) và chưa giới hạn số vé theo email (T8) → ghi vào rủi ro còn lại, đưa vào kế hoạch tuần 4 |
| 25/12 | Rà soát lại bài trước khi nộp, kiểm tra còn thiếu gì: bổ sung ảnh W3-05a còn thiếu. | 1.0 | – | [W3-05a](../evidence/week3/W3-05a-goi-ham-loi.png) | Link ảnh W3-05a trong worklog bị thiếu do quên upload → up bổ sung |

## Tuần 4 (30/12/2026 – 1/1/2027)
### Thời gian làm chung

| Ngày | Hình thức | Nội dung | Kết quả | Số giờ |
|---|---|---|---|---|
| 30/12 | Làm chung (cả nhóm) | Lập kế hoạch tuần 4: Ân làm xác thực quản trị (T7), một email một vé (T8), diễn tập PITR; Phát làm load test 500 lượt, phân tích chi phí; cả hai làm kịch bản demo và báo cáo cuối; chạy kiểm thử trên tài khoản thứ hai| Kế hoạch tuần 4 | 2.0 |
| 1/1 | Làm chung (cả nhóm) | Rà soát repo, worklog, link minh chứng và báo cáo cuối; nộp báo cáo tuần 4 | Báo cáo cuối | 1.0 |


### Sinh viên: Trương Hưởng Ân – MSSV: 24110005
| Date | Task performed | Hours | AWS services / resources | Evidence | Problems & how solved |
|---|---|---|---|---|---|
| 30/12 | T7: thêm khóa quản trị lưu trong Secrets Manager (eventqr/admin-key); tạo sự kiện, thu hồi vé, xem thống kê thiếu hoặc sai khóa trả 401; trang đăng ký thêm ô nhập khóa; smoke test thêm 3 ca, chạy 21 PASS | 1.0 | Secrets Manager, Lambda, API Gateway | [W4-01](../evidence/Week4/W4-01-smoke-test-t7.png) |CORS cũ chỉ cho phép header content-type, trang đăng ký sẽ không gửi được x-admin-key → cập nhật CORS trong script deploy cho cả API đã có |
| 30/12 | T8: mỗi email một vé cho mỗi sự kiện, dùng giao dịch DynamoDB vừa chống trùng email vừa giữ chỗ; đăng ký lại trả 409; smoke test thêm 2 ca, chạy 23 PASS; rotation test 4 PASS | 1.0 | DynamoDB, Lambda, Secrets Manager | [W4-02](../evidence/Week4/W4-02-smoke-test-t8.png), [W4-03](../evidence/Week4/W4-03-rotation-test.png) | Script kiểm thử cũ dùng chung một email cho nhiều vé → đổi thành mỗi vé một email riêng |
| 31/12 | Diễn tập khôi phục PITR: viết script infra/week4_pitr_drill.sh (tạo vé thử, giả lập xóa nhầm, khôi phục bảng Tickets về thời điểm trước sự cố sang bảng mới, chép vé về bảng gốc, xóa bảng khôi phục); chạy thành công, RTO 3 phút 51 giây, RPO khoảng 5 phút; ghi kết quả vào docs/dr-drill.md | 1.5 | DynamoDB (PITR), Lambda, API Gateway | [W4-04](../evidence/Week4/W4-04-pitr-dien-tap.png), [dr-drill.md](dr-drill.md) | Mốc khôi phục mới nhất của PITR chậm hơn hiện tại khoảng 5 phút → script chờ đến khi mốc khôi phục vượt qua thời điểm tạo vé rồi mới giả lập sự cố |
| 31/12 | Load test 500 lượt: script loadtest/checkin_500_lan.py tạo sự kiện 500 chỗ, đăng ký 500 vé, gửi 500 check-in song song (50 luồng); lần 1 chỉ 380/500 đăng ký thành công; sửa hàm register thử lại khi xung đột giao dịch; lần 2: 500/500 đăng ký, 500/500 check-in, 0 lỗi, 0 Throttles; ghi kết quả vào docs/load-test.md | 1.0 | Lambda, API Gateway, DynamoDB, SNS, CloudWatch | [W4-05a](../evidence/Week4/W4-05a-load-test-loi-dang-ky.png), [W4-05](../evidence/Week4/W4-05-load-test-500.png), [load-test.md](load-test.md) | 120 lượt đăng ký bị báo nhầm hết chỗ do TransactionConflict khi nhiều người đăng ký cùng lúc → phân biệt lý do hủy giao dịch, thử lại tối đa 8 lần; lần chạy đầu gửi khoảng 380 email → tạm chặn email bằng filter policy của SNS, mở lại sau khi xong |
| 31/12 | Phân tích chi phí: tra đơn giá us-east-1 của 7 dịch vụ, ước tính lượng dùng mỗi người tham dự từ kết quả load test, tính chi phí sự kiện 500 và 10.000 người, chi phí cố định mỗi tháng, cách giảm chi phí, danh sách tài nguyên cần dọn; ghi vào docs/cost-analysis.md | 1.5 | Tất cả dịch vụ của hệ thống | [cost-analysis.md](cost-analysis.md) | – |
| 1/1 | Load test quét đồng thời: sửa script loadtest/checkin_500_lan.py để 500 vé, mỗi vé quét 2 lần cùng lúc từ 2 cổng (1.000 lượt, 500 luồng); kết quả 500 lượt 200, 500 lượt 409, 0 check-in trùng, p95 2.588 ms, p99 2.902 ms; cập nhật docs/load-test.md | 1.0 | Lambda, API Gateway, DynamoDB, CloudWatch, SNS | [W4-05b](../evidence/Week4/W4-05b-load-test-dong-thoi-lan-1.png), [W4-05c](../evidence/Week4/W4-05c-load-test-dong-thoi-dat.png), [load-test.md](load-test.md) | Lần đầu có 9 lượt 503 do Lambda bị Throttle và script tính nhầm thành không đạt → tách lượt bị từ chối khỏi kết luận check-in trùng, chạy lại đạt |
| 1/1 | Bổ sung giám sát: script infra/week4_monitoring.sh thêm 3 alarm throttle DynamoDB, 1 alarm SNS gửi lỗi, cập nhật dashboard; tổng 17 alarm | 0.5 | CloudWatch, DynamoDB, SNS | [W4-08](../evidence/Week4/W4-08-giam-sat-17-alarm.png) | – |
| 1/1 | Cập nhật threat model (T7, T8 đã xử lý, thêm T14 mất dữ liệu), chi phí theo 17 alarm và chi phí thực tế 1,5 USD | 0.5 | – | [threat-model.md](threat-model.md), [cost-analysis.md](cost-analysis.md), [W4-07](../evidence/Week4/W4-07-chi-phi-thuc-te.png) | Learner Lab dừng lúc 02:06, không khởi động lại được → đã báo thầy |
| 1/1 | Kiểm tra video demo do Phát quay | 0.5 | – | https://drive.google.com/drive/folders/1gjT77J8Mg2yEzpXM_O0XZqtn4Ic-ZhOx?usp=sharing | – |
