# Thiết kế kỹ thuật EventQR — Week 3

> Tài liệu mô tả kiến trúc EventQR đã triển khai và các kết quả Week 3 được xác minh theo từng ngày.

## Mục lục

1. [Kiến trúc triển khai](#1-kiến-trúc-triển-khai)
2. [CloudWatch Alarms](#2-cloudwatch-alarms)
3. [CloudWatch Dashboard và log retention](#3-cloudwatch-dashboard-và-log-retention)
4. [Thu hồi vé](#4-thu-hồi-vé)
5. [HMAC và quản lý khóa](#5-hmac-và-quản-lý-khóa)
6. [Tài liệu liên quan](#6-tài-liệu-liên-quan)

## 1. Kiến trúc triển khai

Môi trường kiểm thử là AWS Academy Learner Lab, account `851725565467`, Region `us-east-1`, API `eventqr-api` (ID `b0y8may98a`), endpoint:

`https://b0y8may98a.execute-api.us-east-1.amazonaws.com`

Lệnh triển khai chỉ định execution role `LabRole`; ảnh caller identity trong CloudShell hiển thị assumed role `voclabs`. Đây là hai vai trò ở hai ngữ cảnh khác nhau. Hệ thống dùng API Gateway HTTP API và các Lambda nghiệp vụ; route revoke được xác minh riêng qua Week 3 evidence.

### Sơ đồ kiến trúc

```mermaid
flowchart LR
    U["Người tham dự / nhân viên cổng"]
    API["API Gateway HTTP API - eventqr-api"]

    REG["Lambda eventqr-register"]
    QR["Lambda eventqr-generate-qr"]
    CHECK["Lambda eventqr-checkin"]
    STATS["Lambda eventqr-stats"]
    REVOKE["Lambda eventqr-revoke"]
    HELLO["Lambda eventqr-hello-fn"]

    EVENTS[("DynamoDB eventqr-events")]
    TICKETS[("DynamoDB eventqr-tickets")]
    BLOCK[("DynamoDB eventqr-blocklist")]
    S3[("S3 QR bucket")]
    SNS["SNS eventqr-ticket-notify"]
    SM["Secrets Manager eventqr/hmac-key"]
    CW["CloudWatch Alarms - Errors / Throttles"]
    DASH["CloudWatch Dashboard EventQR-Week3"]
    LOGS["CloudWatch Logs - retention 14 ngày"]

    U --> API

    API -->|"POST events / register"| REG
    API -->|"GET ticket QR"| QR
    API -->|"POST checkin"| CHECK
    API -->|"GET stats"| STATS
    API -->|"POST /tickets/{id}/revoke"| REVOKE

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
    REVOKE --> TICKETS
    REVOKE --> BLOCK

    STATS --> EVENTS
    STATS --> TICKETS

    REG -.-> CW
    QR -.-> CW
    CHECK -.-> CW
    STATS -.-> CW
    REVOKE -. Lambda log .-> LOGS
    HELLO -. Lambda log .-> LOGS
    REG -. Lambda log .-> LOGS
    QR -. Lambda log .-> LOGS
    CHECK -. Lambda log .-> LOGS
    STATS -. Lambda log .-> LOGS
    CW -->|"Alarm action"| SNS
    REG -. Invocations, Errors, Throttles .-> DASH
    QR -. Invocations, Errors, Throttles .-> DASH
    CHECK -. Invocations, Errors, Throttles .-> DASH
    STATS -. Invocations, Errors, Throttles .-> DASH
```

### Luồng xử lý nghiệp vụ

Luồng smoke test ngày 21/12/2026 gồm các bước:

1. Tạo sự kiện.
2. Đăng ký vé tham dự.
3. Lambda `eventqr-generate-qr` được gọi bất đồng bộ để tạo mã QR.
4. Lưu ảnh QR vào S3.
5. Gửi email thông báo vé thông qua SNS.
6. Thực hiện check-in bằng mã QR.
7. Truy vấn thống kê sự kiện.

Kết quả kiểm thử ghi nhận: tạo sự kiện và đăng ký vé trả HTTP 201; check-in và truy vấn thống kê trả HTTP 200. Trạng thái vé sau check-in được xác nhận trong DynamoDB.

Tổng kết smoke test được cung cấp là 18 PASS, 0 FAIL. Bản ghi test runner và output đầy đủ theo từng trường hợp không có trong workspace; chi tiết đối chiếu được trình bày trong [báo cáo Week 3](report-week3.md#kết-quả-smoke-test-tổng-hợp).

### Thành phần và cấu hình đã xác minh

| Thành phần | Cấu hình và luồng đã kiểm tra |
|---|---|
| API Gateway | HTTP API `eventqr-api`, ID `b0y8may98a`; sáu route được liệt kê bên dưới. |
| Lambda | Inventory cuối kỳ gồm `eventqr-register`, `eventqr-generate-qr`, `eventqr-checkin`, `eventqr-stats`, `eventqr-revoke`, `eventqr-hello-fn`; 6/6 có Python 3.12, State `Active`, LastUpdateStatus `Successful` tại lần xác minh 24/12/2026. `eventqr-hello-fn` không nằm trong 4 Lambda nghiệp vụ chính được theo dõi bằng alarms. |
| DynamoDB | `eventqr-events`, `eventqr-tickets`, `eventqr-blocklist`; truy vấn thống kê sử dụng GSI `eventId-index` theo source. |
| S3 | Bucket `eventqr-24110044-851725565467-2026`; object QR lưu tại `qr/{eventId}/{ticketId}.png`. |
| SNS | Topic `eventqr-ticket-notify`; gửi email thông báo vé đăng ký. |
| Secrets Manager | Secret `eventqr/hmac-key`; source đọc các version stage `AWSCURRENT` và `AWSPREVIOUS`. |
| IAM | AWS Academy Learner Lab; script chỉ định execution role `LabRole`; ảnh caller identity hiển thị assumed role `voclabs`. |
| CloudWatch | Tám alarms theo dõi Errors và Throttles của bốn Lambda chính; SNS action tới `eventqr-ticket-notify`, email cảnh báo đã được nhận. Cả 8 alarms ở trạng thái `OK` tại lần xác minh 24/12/2026. Dashboard `EventQR-Week3` theo dõi invocations, errors và throttles. Sáu Lambda log groups có retention 14 ngày. |

### Danh sách API routes

| Method | Route | Lambda integration đã xác minh |
|---|---|---|
| `POST` | `/events` | `eventqr-register` |
| `POST` | `/register` | `eventqr-register` |
| `POST` | `/checkin` | `eventqr-checkin` |
| `GET` | `/tickets/{id}/qr` | `eventqr-generate-qr` |
| `GET` | `/stats` | `eventqr-stats` |
| `POST` | `/tickets/{id}/revoke` | `eventqr-revoke` |

Năm route đầu được tạo trong `infra/week2_deploy.sh`; route revoke được xác minh riêng trong Week 3. Source Lambda `eventqr-revoke` không có trong workspace hiện tại, nên phần triển khai này được đối chiếu bằng evidence và kết quả kiểm thử cung cấp.

## 2. CloudWatch Alarms

Ngày 22/12/2026, hệ thống đã triển khai tám CloudWatch Alarms cho bốn Lambda:

- `eventqr-register`
- `eventqr-checkin`
- `eventqr-generate-qr`
- `eventqr-stats`

Mỗi Lambda có hai alarms tương ứng với hai metric `Errors` và `Throttles`. Cả tám alarms được cấu hình SNS action tới topic `eventqr-ticket-notify`. Email cảnh báo đã được nhận trong quá trình kiểm thử.

### Cấu hình giám sát

Theo script `infra/week3_monitoring.sh` và ghi chú monitoring, các alarms sử dụng cấu hình:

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
| Alarm action | SNS `eventqr-ticket-notify` |

### Kiểm thử cảnh báo

Việc kiểm tra luồng gửi email cảnh báo sử dụng lệnh `aws cloudwatch set-alarm-state` để mô phỏng trạng thái:

`OK → ALARM → OK`

Email cảnh báo đã được nhận. Đây là kiểm thử chuyển trạng thái alarm có kiểm soát, không phải kiểm thử bằng cách tạo lỗi Lambda thực tế.

Tại lần xác minh ngày 24/12/2026, cả tám alarms ở trạng thái `OK`; evidence cuối kỳ: [W3-12 final AWS verification](../../evidence/week3/09-final-verification/W3-12-final-aws-verification.jpg).

Minh chứng và kết quả được lưu tại:

- [Ghi chú CloudWatch Alarms](../../notes/week3/02-monitoring-alarms.txt)
- [Thư mục evidence monitoring](../../evidence/week3/03-monitoring-alarms/)

## 3. CloudWatch Dashboard và log retention

CloudWatch Dashboard `EventQR-Week3` hiển thị các widget theo dõi Lambda Errors/Throttles và Lambda Invocations. Evidence: [W3-08a-dashboard.jpg](../../evidence/week3/04-cloudwatch-dashboard/W3-08a-dashboard.jpg).

Sáu Lambda log groups được cấu hình thời gian lưu 14 ngày:

| Lambda | Log group | Retention |
|---|---|---:|
| `eventqr-register` | `/aws/lambda/eventqr-register` | 14 ngày |
| `eventqr-generate-qr` | `/aws/lambda/eventqr-generate-qr` | 14 ngày |
| `eventqr-checkin` | `/aws/lambda/eventqr-checkin` | 14 ngày |
| `eventqr-stats` | `/aws/lambda/eventqr-stats` | 14 ngày |
| `eventqr-revoke` | `/aws/lambda/eventqr-revoke` | 14 ngày |
| `eventqr-hello-fn` | `/aws/lambda/eventqr-hello-fn` | 14 ngày |

Evidence: [W3-09a-log-retention-14-days.jpg](../../evidence/week3/05-log-retention/W3-09a-log-retention-14-days.jpg).

## 4. Thu hồi vé

Lambda `eventqr-revoke` xử lý route `POST /tickets/{id}/revoke`. Luồng thu hồi cập nhật `eventqr-tickets` thành `REVOKED` và ghi thông tin thu hồi vào `eventqr-blocklist`. Tên Lambda, route và kết quả được xác minh bằng evidence; source Lambda này không có trong workspace hiện tại.

| Kịch bản | Kết quả |
|---|---|
| Ticket không tồn tại | HTTP 404 |
| Ticket hợp lệ được thu hồi | HTTP 200; kết quả `REVOKED` |
| Check-in ticket đã thu hồi | HTTP 403; kết quả `REVOKED` |

Việc cập nhật ticket và blocklist không được mô tả là một transaction nguyên tử. Evidence: [route revoke](../../evidence/week3/06-revoke-ticket/W3-10a-revoke-route.jpg), [ticket không tồn tại](../../evidence/week3/06-revoke-ticket/W3-10b-revoke-not-found.jpg), [check-in bị từ chối](../../evidence/week3/06-revoke-ticket/W3-10c-revoke-checkin-denied.jpg), [trạng thái ticket](../../evidence/week3/06-revoke-ticket/W3-10d-revoke-ticket-dynamodb.jpg), [blocklist](../../evidence/week3/06-revoke-ticket/W3-10e-revoke-blocklist.jpg).

## 5. HMAC và quản lý khóa

Secrets Manager lưu secret `eventqr/hmac-key` phục vụ cơ chế ký và xác minh mã QR.

Trong file `lambdas/common/eventqr_common.py`, hàm `_load_keys()` đọc các version stage `AWSCURRENT` và `AWSPREVIOUS`, lấy hai trường `kid` và `key`. Các khóa được cache trong môi trường thực thi Lambda với TTL 300 giây.

Các hàm xử lý khóa gồm:

- `current_key()`: sử dụng khóa hiện hành để ký mã QR mới.
- `key_for(kid)`: tra cứu khóa tương ứng với `kid` khi xác minh mã QR.

Sau khi cập nhật khóa, version listing ghi nhận khóa cũ `v1` ở stage `AWSPREVIOUS` và khóa mới `v2` ở stage `AWSCURRENT`. Theo kết quả kiểm thử được cung cấp, ticket mới ký bằng `kid=v2` và ticket cũ `kid=v1` đều check-in thành công sau rotation; cả hai ticket có trạng thái cuối `CHECKED_IN`.

Automatic rotation của Secrets Manager đang Disabled vì chưa triển khai rotation Lambda. Không đưa Secret Value, HMAC key hoặc QR payload vào tài liệu.

## 6. Tài liệu liên quan

- [Báo cáo tổng kết Week 3](report-week3.md)
- [Risk register](risk.md)
- [Threat model](threat-model.md)
- [Worklog](worklog.md)
- [Báo cáo Week 2](../week2/report-week2.md)
- [Ghi chú smoke test](../../notes/week3/01-preparation-and-smoke-test.txt)
- [Ghi chú CloudWatch Alarms](../../notes/week3/02-monitoring-alarms.txt)
- [Ghi chú CloudWatch Dashboard](../../notes/week3/03-cloudwatch-dashboard.txt)
- [Ghi chú log retention](../../notes/week3/04-log-retention.txt)
- [Ghi chú thu hồi vé](../../notes/week3/05-revoke-ticket.txt)
- [Ghi chú HMAC key rotation](../../notes/week3/06-hmac-key-rotation.txt)
- [Evidence Week 3](../../evidence/week3/)