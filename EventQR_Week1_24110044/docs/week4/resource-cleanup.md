# AWS Resource Inventory và Cleanup – Week 4

## 1. Thao tác thực tế

- Ngày ghi nhận: 31/12/2026, region `us-east-1`.
- Mở AWS Console/CloudShell và kiểm kê DynamoDB, CloudWatch Logs/alarms, S3, Lambda, API Gateway, SNS và Secrets Manager.
- Đối chiếu trạng thái, billing mode, retention, số object và các tài nguyên cần giữ.
- **Không chạy lệnh xóa và không xóa tài nguyên AWS.** Đây là inventory/cleanup review, không phải xác nhận đã dọn sạch.

## 2. DynamoDB

CloudShell dùng `aws dynamodb describe-table` để kiểm tra billing mode bốn bảng:

| Bảng | Kết quả tại thời điểm kiểm tra | Hành động |
|---|---|---|
| `eventqr-events` | `PAY_PER_REQUEST` | Giữ |
| `eventqr-tickets` | `PAY_PER_REQUEST`; bảng nguồn PITR được kiểm tra | Giữ |
| `eventqr-blocklist` | `PAY_PER_REQUEST` | Giữ |
| `eventqr-tickets-restore-w4` | `PAY_PER_REQUEST`, `ACTIVE`; scan evidence có 27 items | Giữ bảng restore riêng |

Minh chứng billing mode: [CloudShell output](../../evidence/week4/08-resource-cleanup/W4-08d-dynamodb-on-demand-billin.jpg). Chi tiết restore: [resource state](../../evidence/week4/06-dynamodb-pitr-restore/W4-02-restored-table.jpg), [scan result](../../evidence/week4/06-dynamodb-pitr-restore/W4-03-restored-data.jpg). Không xóa hay thay thế bảng nguồn.

## 3. CloudWatch Logs và alarms

- Dùng `aws logs describe-log-groups` với region `us-east-1` để inventory tên log group, retention và dung lượng.
- Inventory ghi nhận 7 Lambda log groups EventQR có retention `14` ngày: `eventqr-admin-auth`, `eventqr-checkin`, `eventqr-generate-qr`, `eventqr-hello-fn`, `eventqr-register`, `eventqr-revoke`, `eventqr-stats`.
- CloudShell evidence ghi lệnh đặt retention `14` ngày cho `/aws/lambda/eventqr-admin-auth`, sau đó truy vấn xác nhận giá trị `14`.
- Kiểm tra tám CloudWatch alarms; ảnh inventory hiển thị `OK`; giữ lại cả tám.

Minh chứng: [7 log groups](../../evidence/week4/08-resource-cleanup/W4-08a-cloudwatch-log-retention-inventory.jpg), [lệnh và xác minh admin-auth](../../evidence/week4/08-resource-cleanup/W4-08k-admin-auth-log-retention.jpg), [8 alarms](../../evidence/week4/08-resource-cleanup/W4-08b-cloudwatch-alarms-status.jpg).

## 4. S3 và compute/API

| Dịch vụ | Tài nguyên được kiểm kê | Kết quả và hành động |
|---|---|---|
| S3 | `eventqr-24110044-851725565467-2026` | 26 objects, tổng khoảng 13,9 KiB; giữ bucket/object cần cho ứng dụng |
| Lambda | Các function EventQR và `eventqr-hello-fn` | Có trong inventory; giữ function cần thiết |
| API Gateway | `eventqr-api` (`b0y8may98a`) | API chính; giữ |
| API Gateway phụ | `eventqr-http-api` (`w08d2h7wu9i`) | Có trong inventory; giữ |
| SNS | Topic/subscriptions hiện có | Inventory đã kiểm tra; giữ tích hợp cần thiết |
| Secrets Manager | Các secrets được ứng dụng dùng | Inventory đã kiểm tra; giữ lại, không ghi giá trị bí mật |

Minh chứng: [S3 bucket](../../evidence/week4/08-resource-cleanup/W4-08e-s3-bucket-configuration.jpg), [S3 objects](../../evidence/week4/08-resource-cleanup/W4-08f-s3-storage-inventory.jpg), [Lambda](../../evidence/week4/08-resource-cleanup/W4-08g-lambda-resource-inventory.jpg), [API Gateway](../../evidence/week4/08-resource-cleanup/W4-08h-apigateway-resource-inventory.jpg), [SNS](../../evidence/week4/08-resource-cleanup/W4-08i-sns-notification-inventory.jpg), [Secrets Manager](../../evidence/week4/08-resource-cleanup/W4-08j-secrets-manager-inventory.jpg).

## 5. Kết quả cleanup review

- Inventory và rà soát retention/cấu hình đã hoàn thành.
- Tài nguyên được giữ lại; không thực hiện xóa, nên không có kết quả xác minh sau xóa.
- Các trạng thái trong tài liệu là snapshot theo ảnh tại thời điểm kiểm tra, không khẳng định trạng thái AWS hiện tại.
- Phân tích chi phí liên quan: [cost-analysis.md](./cost-analysis.md).
