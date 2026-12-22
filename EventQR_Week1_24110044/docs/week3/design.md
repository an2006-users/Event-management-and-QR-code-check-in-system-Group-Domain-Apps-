# Thiết kế kỹ thuật EventQR — Week 3

> Bản này mô tả kiến trúc EventQR đã triển khai và các kết quả được xác minh ngày 21/12/2026, 22/12/2026.

## Mục lục

1. [Kiến trúc triển khai](#1-kiến-trúc-triển-khai)
2. [CloudWatch Alarms](#2-cloudwatch-alarms)
3. [HMAC và quản lý khóa](#3-hmac-và-quản-lý-khóa)
4. [Tài liệu liên quan](#4-tài-liệu-liên-quan)

## 1. Kiến trúc triển khai

Môi trường kiểm thử: account `851725565467`, Region `us-east-1`, API `eventqr-api` (ID `b0y8may98a`), endpoint `https://b0y8may98a.execute-api.us-east-1.amazonaws.com`. Lệnh triển khai sử dụng execution role `LabRole`; ảnh caller identity hiển thị assumed role `voclabs`. Source triển khai bốn Lambda nghiệp vụ qua API Gateway HTTP API.

```mermaid
flowchart LR
    U[Người tham dự / nhân viên cổng]
    API[API Gateway HTTP API<br/>eventqr-api]
    REG[Lambda eventqr-register]
    QR[Lambda eventqr-generate-qr]
    CHECK[Lambda eventqr-checkin]
    STATS[Lambda eventqr-stats]
    EVENTS[(DynamoDB eventqr-events)]
    TICKETS[(DynamoDB eventqr-tickets)]
    BLOCK[(DynamoDB eventqr-blocklist)]
    S3[(S3 QR bucket)]
    SNS[SNS eventqr-ticket-notify]
    SM[Secrets Manager eventqr/hmac-key]
    CW[CloudWatch Alarms<br/>Errors / Throttles]

    U --> API
    API -->|POST /events, POST /register| REG
    API -->|GET /tickets/{id}/qr| QR
    API -->|POST /checkin| CHECK
    API -->|GET /stats| STATS
    REG --> EVENTS
    REG --> TICKETS
    REG -. invoke async .-> QR
    QR --> TICKETS
    QR --> S3
    QR --> SNS
    QR --> SM
    REG -. Lambda metrics .-> CW
    QR -. Lambda metrics .-> CW
    CHECK -. Lambda metrics .-> CW
    STATS -. Lambda metrics .-> CW
    CW -->|Alarm action| SNS
    CHECK --> BLOCK
    CHECK --> TICKETS
    CHECK --> EVENTS
    CHECK --> SM
    STATS --> EVENTS
    STATS --> TICKETS
```

Luồng smoke test ngày 21/12/2026 là tạo event → đăng ký ticket → generate-QR bất đồng bộ → lưu ảnh QR lên S3 và gửi email qua SNS → check-in → truy vấn stats. Tạo event và đăng ký trả HTTP 201; check-in và stats trả HTTP 200. Trạng thái ticket sau check-in được xác nhận trong DynamoDB.

### Thành phần và cấu hình đã xác minh

| Thành phần | Cấu hình/luồng đã kiểm tra |
|---|---|
| API Gateway | HTTP API `eventqr-api`, ID `b0y8may98a`; năm route được liệt kê bên dưới. |
| Lambda | `eventqr-register`, `eventqr-generate-qr`, `eventqr-checkin`, `eventqr-stats`; Python 3.12 theo deploy script. |
| DynamoDB | `eventqr-events`, `eventqr-tickets`, `eventqr-blocklist`; stats query GSI `eventId-index` theo source. |
| S3 | `eventqr-24110044-851725565467-2026`; object QR ở `qr/{eventId}/{ticketId}.png`. |
| SNS | `eventqr-ticket-notify`; email đăng ký nhận thông báo ticket. |
| Secrets Manager | `eventqr/hmac-key`; source đọc stages `AWSCURRENT`/`AWSPREVIOUS`. |
| IAM | Script chỉ định execution role `LabRole`; CloudShell caller được ảnh chụp nhận diện là assumed role `voclabs`. |
| CloudWatch | Tám alarms theo dõi Errors/Throttles cho bốn Lambda; có SNS action tới `eventqr-ticket-notify` và email cảnh báo đã được nhận ngày 22/12. |

| Method | Route | Lambda theo script |
|---|---|---|
| `POST` | `/events` | `eventqr-register` |
| `POST` | `/register` | `eventqr-register` |
| `POST` | `/checkin` | `eventqr-checkin` |
| `GET` | `/tickets/{id}/qr` | `eventqr-generate-qr` |
| `GET` | `/stats` | `eventqr-stats` |

## 2. CloudWatch Alarms

Ngày 22/12/2026 đã triển khai 8 alarms cho bốn Lambda `eventqr-register`, `eventqr-checkin`, `eventqr-generate-qr` và `eventqr-stats`, theo dõi hai metric `Errors` và `Throttles`. Cả 8 alarm có action tới SNS topic `eventqr-ticket-notify`; email cảnh báo đã được nhận.

Theo `infra/week3_monitoring.sh` và ghi chú monitoring, cấu hình gồm namespace `AWS/Lambda`, dimension `FunctionName`, statistic `Sum`, threshold `>= 1`, period 300 giây, một evaluation period/datapoint-to-alarm và missing data `notBreaching`. Kiểm thử notification dùng `aws cloudwatch set-alarm-state` để mô phỏng `OK → ALARM → OK`; không tạo lỗi Lambda thực tế. Evidence và kết quả được ghi tại [ghi chú CloudWatch Alarms](../../notes/week3/02-monitoring-alarms.txt) và [thư mục evidence monitoring](../../evidence/week3/03-monitoring-alarms/).

## 3. HMAC và quản lý khóa

Secrets Manager lưu secret `eventqr/hmac-key`. Trong `lambdas/common/eventqr_common.py`, `_load_keys()` đọc các stage `AWSCURRENT` và `AWSPREVIOUS`, lấy các trường `kid` và `key`, và cache khóa trong execution environment Lambda với TTL 300 giây. `current_key()` dùng khóa hiện hành để ký QR mới; `key_for(kid)` tra cứu khóa theo `kid` khi xác minh QR. Kết quả version listing tại lần kiểm tra ghi nhận phiên bản có stage `AWSCURRENT`.

## 4. Tài liệu liên quan

- [Báo cáo Week 3](report-week3.md)
- [Risk register](risk.md)
- [Threat model](threat-model.md)
- [Worklog](worklog.md)
- [Báo cáo Week 2](../week2/report-week2.md)
- [Ghi chú smoke test](../../notes/week3/01-preparation-and-smoke-test.txt)
- [Ghi chú CloudWatch Alarms](../../notes/week3/02-monitoring-alarms.txt)
- [Evidence Week 3](../../evidence/week3/)
