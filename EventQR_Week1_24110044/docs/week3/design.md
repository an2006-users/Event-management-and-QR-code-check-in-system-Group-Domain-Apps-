# Thiết kế kỹ thuật EventQR — Week 3

> Tài liệu mô tả kiến trúc EventQR đã triển khai và các kết quả được ghi nhận, xác minh trong ngày 21/12/2026 và 22/12/2026.

## Mục lục

- [Thiết kế kỹ thuật EventQR — Week 3](#thiết-kế-kỹ-thuật-eventqr--week-3)
  - [Mục lục](#mục-lục)
  - [1. Kiến trúc triển khai](#1-kiến-trúc-triển-khai)
    - [Sơ đồ kiến trúc](#sơ-đồ-kiến-trúc)
    - [Luồng xử lý nghiệp vụ](#luồng-xử-lý-nghiệp-vụ)
    - [Thành phần và cấu hình đã xác minh](#thành-phần-và-cấu-hình-đã-xác-minh)
    - [API routes](#api-routes)
  - [2. CloudWatch Alarms](#2-cloudwatch-alarms)
  - [3. HMAC và quản lý khóa](#3-hmac-và-quản-lý-khóa)
  - [4. Tài liệu liên quan](#4-tài-liệu-liên-quan)

## 1. Kiến trúc triển khai

Môi trường kiểm thử: AWS account `851725565467`, Region `us-east-1`, API `eventqr-api` (ID `b0y8may98a`), endpoint `https://b0y8may98a.execute-api.us-east-1.amazonaws.com`. Script triển khai sử dụng execution role `LabRole`; ảnh caller identity trên CloudShell hiển thị assumed role `voclabs`. Hệ thống sử dụng bốn Lambda nghiệp vụ kết nối với API Gateway HTTP API.

### Sơ đồ kiến trúc

```mermaid
flowchart LR
    U["Người tham dự / nhân viên cổng"]
    API["API Gateway HTTP API - eventqr-api"]

    REG["Lambda eventqr-register"]
    QR["Lambda eventqr-generate-qr"]
    CHECK["Lambda eventqr-checkin"]
    STATS["Lambda eventqr-stats"]

    EVENTS[("DynamoDB eventqr-events")]
    TICKETS[("DynamoDB eventqr-tickets")]
    BLOCK[("DynamoDB eventqr-blocklist")]
    S3["S3 QR bucket"]
    SNS["SNS eventqr-ticket-notify"]
    SM["Secrets Manager eventqr/hmac-key"]
    CW["CloudWatch Alarms - Errors / Throttles"]

    U --> API

    API -->|"POST events / register"| REG
    API -->|"GET ticket QR"| QR
    API -->|"POST checkin"| CHECK
    API -->|"GET stats"| STATS

    REG --> EVENTS
    REG --> TICKETS
    REG -.->|"Invoke asynchronously"| QR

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

    REG -.-> CW
    QR -.-> CW
    CHECK -.-> CW
    STATS -.-> CW

    CW -->|"Alarm action"| SNS
```

### Luồng xử lý nghiệp vụ

Luồng smoke test ngày 21/12/2026 gồm các bước:

1. Tạo sự kiện.
2. Đăng ký vé tham dự.
3. Kích hoạt Lambda `eventqr-generate-qr` theo cơ chế bất đồng bộ.
4. Lưu ảnh QR lên S3 và gửi email thông báo qua SNS.
5. Thực hiện check-in bằng mã QR.
6. Truy vấn thống kê sự kiện.

Kết quả kiểm thử ghi nhận: tạo sự kiện và đăng ký vé trả HTTP 201; check-in và truy vấn thống kê trả HTTP 200. Trạng thái vé sau check-in được xác nhận trong DynamoDB.

### Thành phần và cấu hình đã xác minh

| Thành phần | Cấu hình và luồng đã kiểm tra |
|---|---|
| API Gateway | HTTP API `eventqr-api`, ID `b0y8may98a`; năm route được liệt kê bên dưới. |
| Lambda | `eventqr-register`, `eventqr-generate-qr`, `eventqr-checkin`, `eventqr-stats`; Python 3.12 theo deploy script. |
| DynamoDB | `eventqr-events`, `eventqr-tickets`, `eventqr-blocklist`; source thống kê sử dụng GSI `eventId-index`. |
| S3 | Bucket `eventqr-24110044-851725565467-2026`; object QR được lưu theo cấu trúc `qr/{eventId}/{ticketId}.png`. |
| SNS | Topic `eventqr-ticket-notify`; gửi email thông báo đăng ký vé. |
| Secrets Manager | Secret `eventqr/hmac-key`; source đọc các version stage `AWSCURRENT` và `AWSPREVIOUS`. |
| IAM | Script triển khai chỉ định execution role `LabRole`; ảnh caller identity trên CloudShell hiển thị assumed role `voclabs`. |
| CloudWatch | Tám alarms theo dõi Errors và Throttles cho bốn Lambda; cấu hình SNS action tới `eventqr-ticket-notify`. Email cảnh báo đã được nhận ngày 22/12/2026. |

### API routes

| Method | Route | Lambda theo script |
|---|---|---|
| `POST` | `/events` | `eventqr-register` |
| `POST` | `/register` | `eventqr-register` |
| `POST` | `/checkin` | `eventqr-checkin` |
| `GET` | `/tickets/{id}/qr` | `eventqr-generate-qr` |
| `GET` | `/stats` | `eventqr-stats` |

## 2. CloudWatch Alarms

Ngày 22/12/2026, hệ thống đã triển khai tám CloudWatch Alarms cho bốn Lambda:

- `eventqr-register`
- `eventqr-checkin`
- `eventqr-generate-qr`
- `eventqr-stats`

Mỗi Lambda được theo dõi thông qua hai metric `Errors` và `Throttles`. Cả tám alarms được cấu hình SNS action tới topic `eventqr-ticket-notify`. Email cảnh báo đã được nhận.

Theo script `infra/week3_monitoring.sh` và ghi chú monitoring, cấu hình alarms gồm:

| Thuộc tính | Giá trị |
|---|---|
| Namespace | `AWS/Lambda` |
| Dimension | `FunctionName` |
| Statistic | `Sum` |
| Threshold | `>= 1` |
| Period | 300 giây |
| Evaluation periods | 1 |
| Datapoints to alarm | 1 |
| Missing data | `notBreaching` |
| Alarm action | SNS topic `eventqr-ticket-notify` |

Kiểm thử notification sử dụng lệnh `aws cloudwatch set-alarm-state` để mô phỏng chuyển trạng thái `OK → ALARM → OK`. Đây là kiểm thử luồng gửi thông báo khi alarm chuyển trạng thái, không phải kiểm thử bằng cách tạo lỗi Lambda thực tế.

Bằng chứng và kết quả monitoring được lưu tại:

- [Ghi chú CloudWatch Alarms](../../notes/week3/02-monitoring-alarms.txt)
- [Thư mục evidence monitoring](../../evidence/week3/03-monitoring-alarms/)

## 3. HMAC và quản lý khóa

Secrets Manager lưu secret `eventqr/hmac-key`.

Trong file `lambdas/common/eventqr_common.py`, hàm `_load_keys()` đọc các version stage `AWSCURRENT` và `AWSPREVIOUS`, lấy hai trường `kid` và `key`, sau đó cache khóa trong môi trường thực thi Lambda với TTL 300 giây.

Các hàm xử lý khóa có vai trò:

- `current_key()`: sử dụng khóa hiện hành để ký QR mới.
- `key_for(kid)`: tra cứu khóa tương ứng với `kid` khi xác minh QR.

Kết quả version listing tại lần kiểm tra ghi nhận phiên bản có stage `AWSCURRENT`. Nội dung trên mô tả cơ chế đọc và quản lý khóa theo source code; không đồng nghĩa với việc đã thực hiện xoay khóa thực tế trong Week 3.

## 4. Tài liệu liên quan

- [Báo cáo Week 3](report-week3.md)
- [Risk register](risk.md)
- [Threat model](threat-model.md)
- [Worklog](worklog.md)
- [Báo cáo Week 2](../week2/report-week2.md)
- [Ghi chú smoke test](../../notes/week3/01-preparation-and-smoke-test.txt)
- [Ghi chú CloudWatch Alarms](../../notes/week3/02-monitoring-alarms.txt)
- [Evidence Week 3](../../evidence/week3/)