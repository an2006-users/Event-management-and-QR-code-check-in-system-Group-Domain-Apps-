# Kiểm thử tải check-in – EventQR
 
Ngày 31/12/2026 và 1/1/2027, tài khoản 9923-8242-0471 (us-east-1).
 
Kết quả: **500 vé, mỗi vé quét 2 lần cùng lúc từ 2 cổng (1.000 lượt quét, 500 luồng bắt đầu cùng một lúc): 500 lượt 200, 500 lượt 409, không có check-in trùng.** DynamoDB, `GET /stats` và bộ đếm đều ghi đúng 500 vé đã check-in. Độ trễ phía client p95 2.588 ms, p99 2.902 ms; thời gian chạy trong Lambda p99 304 ms. Quá trình kiểm thử phát hiện và sửa được 1 lỗi đăng ký đồng thời.
 
## Cách kiểm thử
 
Script [`loadtest/checkin_500_lan.py`](../loadtest/checkin_500_lan.py), chạy trong CloudShell:
 
1. Tạm chặn email của SNS topic `eventqr-ticket-notify` bằng filter policy để không gửi 500 email; tự mở lại khi kết thúc.
2. Tạo sự kiện 500 chỗ (gửi khóa quản trị), đăng ký 500 vé bằng 20 luồng, mỗi vé một email riêng; chờ `generate-qr` ký xong 500 mã QR.
3. **Quét đồng thời:** mỗi vé có 2 lượt quét từ 2 cổng khác nhau, xếp cạnh nhau để rơi vào 2 luồng khác nhau trong cùng một đợt. 500 luồng chờ ở một barrier rồi bắt đầu cùng lúc.
4. **Chứng minh không check-in trùng:** đếm số vé có hơn một lượt 200; đếm vé CHECKED_IN trong DynamoDB qua GSI `eventId-index`; đối chiếu `GET /stats` và bộ đếm `checkedInCount`.
5. Tính độ trễ p50/p95/p99 phía client và lấy số liệu CloudWatch của hàm `eventqr-checkin`.
 
## Kết quả các lần chạy
 
| Chỉ số | Lần 1 (31/12 18:08) | Lần 2 (31/12 18:24) | Lần 3 (1/1 01:53) | **Lần 4 (1/1 02:02)** |
|---|---|---|---|---|
| Kịch bản | 500 vé, quét 1 lần, 50 luồng | 500 vé, quét 1 lần, 50 luồng | 500 vé × 2 lần quét, 500 luồng | **500 vé × 2 lần quét, 500 luồng** |
| Đăng ký thành công | 380/500 (lỗi) | 500/500 | 500/500 | **500/500** |
| Lượt quét: 200 / 409 / bị từ chối | 380 / 0 / 0 | 500 / 0 / 0 | 500 / 491 / 9 (503) | **500 / 500 / 0** |
| Vé có hơn 1 lượt 200 (check-in trùng) | 0 | 0 | 0 | **0** |
| DynamoDB CHECKED_IN / `/stats` / bộ đếm | 380 / 380 / 380 | 500 / 500 / 500 | 500 / 500 / 500 | **500 / 500 / 500** |
| Tốc độ quét | 197 request/giây | 217 request/giây | 168 request/giây | **220 request/giây** |
| Độ trễ client p50 / p95 / p99 | 121 / 998 / – ms | 126 / 963 / – ms | 1.288 / 5.254 / 5.403 ms | **1.900 / 2.588 / 2.902 ms** |
| Lambda: Throttles / Errors | 0 / 0 | 0 / 0 | 9 / 0 | **0 / 0** |
| Lambda: chạy đồng thời lớn nhất | 50 | 50 | 400 | **70** |
| Lambda: Duration p99 / lớn nhất | – / 359 ms | – / 371 ms | 361 / 613 ms | **304 / 339 ms** |
 
Lần 2 có 509 Invocations vì cửa sổ đo của CloudWatch có cả 9 lượt check-in của smoke test chạy ngay trước đó.
 
## Phân tích
 
- **Không check-in trùng:** ở cả 4 lần, không vé nào nhận hai lượt 200, kể cả khi hai cổng quét cùng một vé trong cùng một đợt. Hàm `checkin` dùng ghi có điều kiện `status = ISSUED AND attribute_not_exists(checkedInAt)` trong DynamoDB: chỉ một lượt ghi thành công, lượt còn lại trả 409.
- **Throttle ở lần 3:** 500 luồng gửi cùng lúc khi Lambda chưa có bản chạy sẵn, nên phải tạo tới 400 bản chạy đồng thời. Learner Lab giới hạn số lượt chạy đồng thời của cả tài khoản, nên 9 lượt quét thứ hai bị API Gateway trả 503 trước khi vào tới hàm. Alarm `eventqr-checkin-throttles` phát hiện được. Đây là giới hạn của môi trường, không phải check-in trùng: cả 500 vé vẫn được check-in đúng một lần.
- **Lần 4 không bị Throttle:** Lambda đã có sẵn bản chạy từ lần 3 nên chỉ cần tối đa 70 bản đồng thời.
- **Độ trễ:** thời gian chạy trong Lambda p99 khoảng 300 ms. Độ trễ phía client cao hơn (p99 khoảng 2,9 giây) vì CloudShell phải giữ 500 luồng cùng lúc và một phần do khởi động lạnh. Khi chạy thật, mỗi cổng chỉ gửi một request mỗi lần quét nên độ trễ gần với thời gian chạy của Lambda.
- **Hướng cải thiện khi chạy thật:** đặt reserved concurrency cho `eventqr-checkin` để đăng ký và các hàm khác không lấy mất lượt chạy của check-in; cổng check-in thử lại khi nhận 503.
 
## Lỗi phát hiện và cách sửa
 
| Hiện tượng | Nguyên nhân | Cách sửa |
|---|---|---|
| Lần 1: 120/500 lượt đăng ký trả 409 "Su kien da het cho" dù sự kiện còn chỗ | Đăng ký dùng giao dịch DynamoDB (chống trùng email + tăng bộ đếm). Nhiều người đăng ký cùng lúc vào cùng sự kiện cùng ghi vào bản ghi bộ đếm, DynamoDB hủy bớt giao dịch với lý do `TransactionConflict`; code cũ coi mọi lần hủy không phải trùng email là hết chỗ | Phân biệt lý do hủy: trùng email → 409, hết chỗ → 409, `TransactionConflict` → thử lại tối đa 8 lần với thời gian chờ tăng dần; vẫn không được thì trả 503. Từ lần 2: 500/500 |
 
## Minh chứng
 
Dòng "KHONG DAT" trong W4-05b do phiên bản script lúc đó tính cả 9 lượt bị Throttle vào điều kiện; số vé có hơn 1 lượt 200 vẫn là 0. Script đã sửa để tách lượt bị từ chối vì giới hạn khỏi kết luận check-in trùng (lần 4, W4-05c).
 
- [W4-05a](../evidence/Week4/W4-05a-load-test-loi-dang-ky.png): lần 1, 120 lượt đăng ký bị báo nhầm hết chỗ.
- [W4-05](../evidence/Week4/W4-05-load-test-500.png): lần 2 sau khi sửa, smoke test 23 PASS và load test 500/500.
- [W4-05b](../evidence/Week4/W4-05b-load-test-dong-thoi-lan-1.png): lần 3, quét đồng thời 500 luồng, 9 lượt bị Throttle, không check-in trùng.
- [W4-05c](../evidence/Week4/W4-05c-load-test-dong-thoi-dat.png): lần 4, 500 lượt 200 + 500 lượt 409, không check-in trùng.
- [W4-08](../evidence/Week4/W4-08-giam-sat-17-alarm.png): chạy `infra/week4_monitoring.sh`, thêm alarm DynamoDB, SNS và dashboard, tổng 17 alarm.
 
