# EventQR – Hệ thống quản lý sự kiện và check-in bằng mã QR

Báo cáo cuối kì tuần 1 - môn Cloud Computing – Đợt 2, HK1 2026–2027 · GVHD: Huỳnh Xuân Phụng

| Thành viên | MSSV | Vai trò |
|---|---|---|
| Trương Hưởng Ân | 24110005 | Nhóm trưởng – Kiến trúc và bảo mật |
| Vạn Thành Phát | 24110044 | Thành viên – Dữ liệu và hạ tầng |

## Báo cáo

- Tuần 1: [Báo cáo tuần 1 (PDF)](docs/Bao_cao_cuoi_ki_tuan_1.pdf)
- Worklog: [docs/worklog.md](docs/worklog.md)

## Kiến trúc

Hệ thống serverless trên AWS (Learner Lab, region us-east-1, mọi Lambda dùng LabRole):
API Gateway (HTTP API) → Lambda → DynamoDB / S3 / SNS / Secrets Manager, giám sát bằng CloudWatch.

![Kiến trúc](docs/architecture.png)

- Đăng ký: `POST /register` → Lambda `register` → bảng Tickets → Lambda `generate-qr` (ký HMAC, lưu ảnh QR vào S3, gửi link qua SNS).
- Check-in: `POST /checkin` → Lambda `checkin` → xác minh HMAC và hạn dùng → tra Blocklist → ghi có điều kiện vào Tickets (chống check-in trùng).
- Thống kê: `GET /stats`.

Chi tiết thiết kế: [docs/design.md](docs/design.md). Sơ đồ tuần tự: [đăng ký](docs/Sequence_DangKy.png), [check-in](docs/Sequence_CheckIn.png).

## Trạng thái

| Tuần | Nội dung | Trạng thái |
|---|---|---|
| 1 | Tìm hiểu dịch vụ, thiết kế, dựng hạ tầng nền (S3, DynamoDB, SNS, Secrets Manager, Lambda + HTTP API thử nghiệm), gắn tag | Hoàn thành |
| 2 | Lambda register, generate-qr, checkin, stats; trang check-in | Chưa làm |
| 3 | Bảo mật (blocklist, xoay khóa), CloudWatch alarm và dashboard, IaC | Chưa làm |
| 4 | Load test 500 lượt quét, DR drill, phân tích chi phí, báo cáo cuối | Chưa làm |

## Cấu trúc thư mục

```
docs/            báo cáo, sơ đồ (.drawio, .png), thiết kế, worklog
evidence/week1/  ảnh bằng chứng tuần 1, đặt tên theo số hình trong báo cáo
infra/           script AWS CLI dựng và dọn hạ tầng tuần 1
lambdas/         mã nguồn các hàm Lambda (tuần 1 mới có hello)
web/checkin/     trang quét QR (tuần 2)
loadtest/        kịch bản load test (tuần 3–4)
```

## Tài nguyên AWS (tài khoản 9923-8242-0471, us-east-1)
| Tài nguyên | Loại |
|---|---|
| eventqr-24110005-qr | S3 bucket (private, SSE-S3) |
| eventqr-events, eventqr-tickets, eventqr-blocklist | DynamoDB (On-demand; Tickets bật PITR, Blocklist bật TTL) |
| eventqr-ticket-notify | SNS topic |
| eventqr/hmac-key | Secrets Manager |
| eventqr-hello-fn + HTTP API | Lambda (Python 3.12, LabRole) + API Gateway |

Mọi tài nguyên gắn tag `Project=EventQR`, `Owner=<MSSV>`.

## Bảo mật
### Đã thực hiện ở tuần 1
| Thành phần | Biện pháp | Bằng chứng |
|---|---|---|
| S3 `eventqr-24110005-qr` | Bucket private, bật Block Public Access, mã hóa SSE-S3; ảnh QR chỉ truy cập qua presigned URL có thời hạn ngắn (đã thử 120 giây, quá hạn trả về `AccessDenied`) | [Hinh05](evidence/week1/Hinh05-s3-ma-hoa-sse-s3.jpeg), [Hinh06](evidence/week1/Hinh06-s3-chan-public.png), [Hinh17a](evidence/week1/Hinh17a-presign-tao-url.png), [Hinh17b](evidence/week1/Hinh17b-presign-truy-cap.png), [Hinh17c](evidence/week1/Hinh17c-presign-het-han.png), [Hinh17d](evidence/week1/Hinh17d-tep-goc-con.png) |
| Secrets Manager `eventqr/hmac-key` | Khóa HMAC lưu dạng JSON `{kid, key}`, mã hóa bằng KMS key `aws/secretsmanager`; không đưa khóa vào mã nguồn hay biến môi trường | [Hinh12](evidence/week1/Hinh12-secret-tags.png) |
| DynamoDB | Bật PITR cho bảng Tickets (khôi phục trong 35 ngày); tạo sẵn bảng Blocklist có TTL để thu hồi vé | [Hinh08](evidence/week1/Hinh08-dynamodb-3-bang.png), [Hinh09](evidence/week1/Hinh09-tickets-pitr.png) |
| Lambda | Chạy bằng LabRole, không tạo IAM role/user mới theo quy định Learner Lab | [Hinh13](evidence/week1/Hinh13-lambda-labrole.png) |
| Repo | `.gitignore` chặn `.env`, `*.pem`, `*.key`, `credentials`, `secrets*.json`; ảnh bằng chứng không chụp giá trị secret hay trang AWS Details | [.gitignore](.gitignore) |


## Sử dụng AI
AI TOOL: Claude (Anthropic) - Claude Opus 5.5

Prompt đã dùng:
Gợi ý thiết kế kiến trúc hệ thống EventQR (serverless trên AWS) và hướng dẫn từng bước cấu hình các dịch vụ trên AWS Academy Learner Lab: S3, DynamoDB, SNS, Secrets Manager, Lambda, API Gateway, gắn tag, kiểm tra rotation và presigned URL.

AI tạo ra: 
Bản thiết kế kiến trúc (sơ đồ kiến trúc draw.io, data model, API), hướng dẫn cấu hình từng dịch vụ trên Console và CloudShell kèm lệnh AWS CLI (`infra/`), mã Lambda thử nghiệm (`lambdas/hello/`).

Sinh viên đã sửa / kiểm chứng:
Nhóm tự thực hiện toàn bộ cấu hình trên Learner Lab (tài khoản 9923-8242-0471, region us-east-1), tự xử lý các lỗi phát sinh (sai tên bucket, thiếu bảng, lỗi quyền khi bật rotation), tự kiểm thử và chụp ảnh bằng chứng; chỉnh lại sơ đồ.

AI TOOL: Claude (Anthropic) - Claude Opus 5.5

Prompt đã dùng: 
Tại sao khi tôi lọc theo lọc theo region us-east-1, loại tài nguyên "All supported resource types" và tag Project=EventQR, sau đó bấm Search resources lại không trả kết quả.

AI tạo ra:
Dùng lệnh aws resourcegroupstaggingapi get-resources trong CloudShell. Lệnh này gọi trực tiếp Resource Groups Tagging API, chỉ trả về những tài nguyên mang tag được chỉ định, nên không bị ảnh hưởng bởi các dịch vụ mà Learner Lab hạn chế. Kết quả là danh sách ARN của các tài nguyên có tag Project=EventQR
aws resourcegroupstaggingapi get-resources \
  --tag-filters Key=Project,Values=EventQR \
  --query 'ResourceTagMappingList[].ResourceARN' --output table

Sinh viên đã sửa / kiểm chứng:
Nhóm đã chạy thử và thấy được các tag đã được cấu hình, thông qua ảnh (`evidence/week1/Hinh15-kiem-tra-tag.png`)
