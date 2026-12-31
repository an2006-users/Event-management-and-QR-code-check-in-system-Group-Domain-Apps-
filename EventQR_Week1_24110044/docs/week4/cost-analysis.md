# Cost Analysis và tối ưu chi phí – Week 4

## 1. Kết quả kiểm tra chi phí

| Nguồn | Thao tác | Kết quả chụp được | Giới hạn |
|---|---|---|---|
| AWS Pricing Calculator | Mở estimate đã cấu hình và đối chiếu sáu ảnh dịch vụ | Khoảng **USD 1.20/tháng**, **USD 14.40/12 tháng** | Là estimate theo profile đã nhập, không phải hóa đơn hay chi phí thực tế toàn hệ thống |
| AWS Cost Explorer | Kiểm tra Month-to-date (MTD) và trạng thái budget/monitor | Khoảng **USD 1.24 MTD cấp tài khoản** | Không quy toàn bộ chi phí tài khoản cho EventQR; ảnh cho biết chưa có budget và cost anomaly monitor |

## 2. Cấu hình trong Pricing Calculator

Sáu ảnh ghi lại các cấu hình/dòng estimate sau:

| Dịch vụ | Thông số/giá trị hiển thị | Estimate |
|---|---|---:|
| API Gateway HTTP API | Profile calculator đã chụp | USD 0.00/tháng |
| AWS Lambda | 1.600 requests, 300 ms, 256 MB; profile tính free tier | USD 0.00/tháng |
| DynamoDB | Profile bảng đã chụp | USD 0.35/tháng |
| Amazon S3 Standard | Profile storage đã chụp | USD 0.00/tháng |
| CloudWatch | Profile logs/monitoring đã chụp | USD 0.85/tháng |
| **Tổng estimate** | Giá trước/trong 12 tháng theo trang tổng hợp | **USD 1.20/tháng; USD 14.40/12 tháng** |

SNS và Secrets Manager có trong inventory nhưng không có estimate riêng trong sáu ảnh. Không tự cộng giá cho hai dịch vụ này. 

## 3. Biện pháp chi phí đã thực hiện và xác minh

### CloudWatch Logs

- Thao tác CloudShell đã chụp: đặt retention 14 ngày cho `/aws/lambda/eventqr-admin-auth` ở `us-east-1`.
- Lệnh thể hiện trong ảnh:

```bash
aws logs put-retention-policy \
  --log-group-name "/aws/lambda/eventqr-admin-auth" \
  --retention-in-days 14 \
  --region us-east-1 \
  --no-cli-pager
```

- Sau đó truy vấn lại log group; kết quả là retention `14`.
- Inventory CloudWatch ghi nhận bảy Lambda log groups EventQR có retention 14 ngày.

### DynamoDB

- CloudShell chạy `aws dynamodb describe-table` trên `eventqr-events`, `eventqr-tickets`, `eventqr-blocklist` và `eventqr-tickets-restore-w4`.
- Kết quả cả bốn bảng là `PAY_PER_REQUEST`; không thấy read/write capacity provisioned trong bảng output.
- Đây là mode được xác minh trong inventory; không báo cáo số tiền tiết kiệm chưa đo.

### Giám sát và lưu trữ

- Rà soát và giữ lại tám CloudWatch alarms; ảnh inventory ghi trạng thái `OK`.
- Kiểm tra bucket `eventqr-24110044-851725565467-2026`: 26 objects, tổng khoảng 13,9 KiB.
- Không xóa bảng, log group, alarm, bucket hay object trong đợt này.

## 4. Minh chứng

- Calculator: [API Gateway](../../evidence/week4/07-cost-analysis/W4-02-api-gateway-500.jpg), [Lambda](../../evidence/week4/07-cost-analysis/W4-03-lambda-500.jpg), [DynamoDB](../../evidence/week4/07-cost-analysis/W4-04-dynamodb-backup-pitr-500.jpg), [S3](../../evidence/week4/07-cost-analysis/W4-05-s3-500.jpg), [CloudWatch và tổng estimate](../../evidence/week4/07-cost-analysis/W4-06-cloudwatch-500.jpg).
- Cost Explorer: [MTD và trạng thái budget/monitor](../../evidence/week4/07-cost-analysis/W4-01-cost-explorer.jpg).
- Xác minh cấu hình: [log retention](../../evidence/week4/08-resource-cleanup/W4-08a-cloudwatch-log-retention-inventory.jpg), [lệnh đặt retention](../../evidence/week4/08-resource-cleanup/W4-08k-admin-auth-log-retention.jpg), [DynamoDB billing mode](../../evidence/week4/08-resource-cleanup/W4-08d-dynamodb-on-demand-billin.jpg), [alarms](../../evidence/week4/08-resource-cleanup/W4-08b-cloudwatch-alarms-status.jpg), [S3 inventory](../../evidence/week4/08-resource-cleanup/W4-08f-s3-storage-inventory.jpg).

## 5. Phạm vi kết luận

Cost analysis và các biện pháp đã nêu ở trên hoàn thành. MTD là account-level, calculator là estimate; không có phép đo trước/sau để định lượng mức tiết kiệm. Xem [resource inventory và cleanup](./resource-cleanup.md) để biết các tài nguyên được giữ lại.
