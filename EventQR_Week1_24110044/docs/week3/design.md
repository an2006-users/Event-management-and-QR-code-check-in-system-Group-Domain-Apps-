# Thiết kế kỹ thuật EventQR — Week 3

> Bản này mô tả kiến trúc source hiện có và những thành phần được thể hiện trong triển khai/smoke test ngày 21/12/2026. Hạng mục chỉ nằm trong kế hoạch được phân biệt riêng.

## Mục lục

1. [Kiến trúc triển khai](#1-kiến-trúc-triển-khai)
2. [CloudWatch Alarms](#2-cloudwatch-alarms)
3. [CloudWatch Dashboard](#3-cloudwatch-dashboard)
4. [Log retention](#4-log-retention)
5. [HMAC và quản lý khóa](#5-hmac-và-quản-lý-khóa)
6. [Các chức năng phối hợp](#6-các-chức-năng-phối-hợp)
7. [Tài liệu liên quan](#7-tài-liệu-liên-quan)

## 1. Kiến trúc triển khai

Môi trường kiểm thử: account `851725565467`, Region `us-east-1`, API `eventqr-api` (ID `b0y8may98a`), endpoint `https://b0y8may98a.execute-api.us-east-1.amazonaws.com`. Lệnh triển khai sử dụng execution role `LabRole`; ảnh caller identity hiển thị assumed role `voclabs`. Script Week 2 cập nhật bốn Lambda hiện có; smoke test không thêm dịch vụ AWS hoặc Lambda mới.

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
    CHECK --> BLOCK
    CHECK --> TICKETS
    CHECK --> EVENTS
    CHECK --> SM
    STATS --> EVENTS
    STATS --> TICKETS
```

Luồng đã được smoke test là tạo event → đăng ký ticket → generate-QR bất đồng bộ → S3/SNS → check-in → stats. Các request kiểm thử trả HTTP 201 cho event/register, HTTP 200 cho check-in/stats. DynamoDB item details được ghi theo kết quả kiểm tra được cung cấp.

### Thành phần triển khai trong smoke test

| Thành phần | Cấu hình/luồng đã kiểm tra |
|---|---|
| API Gateway | HTTP API `eventqr-api`, ID `b0y8may98a`; năm route được liệt kê bên dưới. |
| Lambda | `eventqr-register`, `eventqr-generate-qr`, `eventqr-checkin`, `eventqr-stats`; Python 3.12 theo deploy script. |
| DynamoDB | `eventqr-events`, `eventqr-tickets`, `eventqr-blocklist`; stats query GSI `eventId-index` theo source. |
| S3 | `eventqr-24110044-851725565467-2026`; object QR ở `qr/{eventId}/{ticketId}.png`. |
| SNS | `eventqr-ticket-notify`; email đăng ký nhận thông báo ticket. |
| Secrets Manager | `eventqr/hmac-key`; source đọc stages `AWSCURRENT`/`AWSPREVIOUS`. |
| IAM | Script chỉ định execution role `LabRole`; CloudShell caller được ảnh chụp nhận diện là assumed role `voclabs`. |
| CloudWatch | Không có evidence trong bộ smoke test xác nhận cấu hình alarms, dashboard hoặc log retention. |

| Method | Route | Lambda theo script |
|---|---|---|
| `POST` | `/events` | `eventqr-register` |
| `POST` | `/register` | `eventqr-register` |
| `POST` | `/checkin` | `eventqr-checkin` |
| `GET` | `/tickets/{id}/qr` | `eventqr-generate-qr` |
| `GET` | `/stats` | `eventqr-stats` |

## 2. CloudWatch Alarms

Kế hoạch Week 3 nêu Errors và Throttles cho bốn Lambda, cùng SNS action tới `eventqr-ticket-notify`. Không có kết quả tạo hoặc kiểm thử alarms trong phần công việc ngày 21/12/2026 được ghi nhận; thiết kế này không mô tả chúng như thành phần đã triển khai.

## 3. CloudWatch Dashboard

Dashboard mục tiêu `EventQR` dự kiến hiển thị Lambda Invocations, Errors, Duration và API Gateway requests. Không có ảnh hoặc cấu hình dashboard trong evidence smoke test; dashboard không thuộc kiến trúc đã xác nhận tại ngày kiểm thử.

## 4. Log retention

- Mục tiêu kế hoạch là 14 ngày cho `/aws/lambda/eventqr-register`, `/aws/lambda/eventqr-generate-qr`, `/aws/lambda/eventqr-checkin`, `/aws/lambda/eventqr-stats`.
- Không có kết quả cấu hình retention 14 ngày trong evidence của đợt smoke test.

## 5. HMAC và quản lý khóa

`lambdas/common/eventqr_common.py` tìm version `AWSCURRENT` và `AWSPREVIOUS`, đọc các trường `kid` và `key`, dùng `kid` để chọn khóa xác minh và cache kết quả 300 giây trong execution environment. Kết quả `list-secret-version-ids` được cung cấp cho thấy tại thời điểm kiểm tra chỉ có `AWSCURRENT`. HMAC rotation và kiểm thử tương thích QR cũ chưa được thực hiện.

## 6. Các chức năng phối hợp

- **Revoke ticket:** source/deploy script được rà soát không có route `POST /tickets/{id}/revoke`; không có kết quả tích hợp trong ngày kiểm thử.
- **HMAC key rotation:** không có thao tác xoay khóa hoặc kết quả check-in vé cũ sau rotation.
- **GitHub Pages/mobile:** không có kết quả kiểm tra trang hoặc giao diện check-in trên điện thoại.
- Đây là trạng thái phạm vi theo thông tin và minh chứng đã rà soát; không quy công việc của thành viên khác thành kết quả của Vạn Thành Phát.

## 7. Tài liệu liên quan

- [Báo cáo Week 3](report-week3.md)
- [Risk register](risk.md)
- [Threat model](threat-model.md)
- [Worklog](worklog.md)
- [Báo cáo Week 2](../week2/report-week2.md)
- [Notes Week 3](../../notes/week3/01-preparation-and-smoke-test.txt)
- [Evidence Week 3](../../evidence/week3/)
