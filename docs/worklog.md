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


### Tổng hợp
| Thành viên | Làm chung | Làm riêng | Tổng |
|---|---|---|---|
| Trương Hưởng Ân | 6.0 | 8.5 | 14.5 |
| Vạn Thành Phát | 6.0 |  |  |

Mỗi sinh viên tối thiểu 8 giờ/tuần.
