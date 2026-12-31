# Kiểm thử tải 500 lượt check-in – EventQR

Ngày 31/12/2026, tài khoản 9923-8242-0471 (us-east-1).

Kết quả: sau khi sửa lỗi, hệ thống xử lý **500/500 lượt đăng ký** và **500/500 lượt check-in** đều thành công, **0 lỗi, 0 Throttles**, số liệu thống kê khớp bộ đếm. Lần chạy đầu phát hiện lỗi 120/500 lượt đăng ký bị báo nhầm "hết chỗ".

## Cách kiểm thử

Script [`loadtest/checkin_500_lan.py`](../loadtest/checkin_500_lan.py), chạy trong CloudShell: tạo sự kiện 500 chỗ (gửi khóa quản trị), đăng ký 500 vé bằng 10 luồng song song (mỗi vé một email riêng), chờ `generate-qr` ký xong 500 mã QR, rồi gửi 500 request check-in bằng 50 luồng song song qua 5 cổng. Cuối cùng đối chiếu `GET /stats` và lấy số liệu CloudWatch của hàm `eventqr-checkin`.

Trong lúc kiểm thử, email của SNS topic `eventqr-ticket-notify` được tạm chặn bằng filter policy để không gửi 500 email; mở lại sau khi xong.

## Kết quả

| Chỉ số | Lần 1 (18:08) | Lần 2 sau khi sửa (18:24) |
|---|---|---|
| Đăng ký thành công (201) | 380/500 | 500/500 |
| Đăng ký bị từ chối (409) | 120 | 0 |
| Thời gian đăng ký 500 vé | 8 giây | 11 giây |
| Độ trễ đăng ký: trung bình / p95 / lớn nhất | 165 / 228 / 1053 ms | 212 / 338 / 1146 ms |
| Check-in thành công (200) | 380/380 | 500/500 |
| Tốc độ check-in | 197 request/giây | 217 request/giây |
| Độ trễ check-in: p50 / p95 / lớn nhất | 121 / 998 / 1164 ms | 126 / 963 / 1185 ms |
| `GET /stats` khớp số check-in thành công | Có (380) | Có (500) |
| Lambda `eventqr-checkin`: Errors / Throttles | 0 / 0 | 0 / 0 |
| ConcurrentExecutions lớn nhất | 50 | 50 |
| Duration lớn nhất | 359 ms | 371 ms |

Invocations của lần 2 là 509 vì cửa sổ đo của CloudWatch có cả 9 lượt check-in của smoke test chạy ngay trước đó.

## Lỗi phát hiện và cách sửa

| Hiện tượng | Nguyên nhân | Cách sửa |
|---|---|---|
| 120/500 lượt đăng ký trả 409 "Su kien da het cho" dù sự kiện còn chỗ | Đăng ký dùng giao dịch DynamoDB (chống trùng email + tăng bộ đếm). Nhiều người đăng ký cùng lúc vào cùng sự kiện cùng ghi vào bản ghi bộ đếm, DynamoDB hủy bớt giao dịch với lý do `TransactionConflict`; code cũ coi mọi lần hủy không phải trùng email là hết chỗ | Phân biệt lý do hủy: trùng email → 409, hết chỗ → 409, `TransactionConflict` → thử lại tối đa 8 lần với thời gian chờ tăng dần; vẫn không được thì trả 503 để người dùng thử lại. Sau khi sửa: 500/500 |

## Nhận xét

- Độ trễ p95 của check-in khoảng 1 giây do khởi động lạnh: 50 luồng làm Lambda tạo khoảng 50 bản chạy mới cùng lúc. Các lượt sau chỉ khoảng 120 ms.
- Không bị Throttle ở mức 50 lượt chạy đồng thời. Learner Lab giới hạn số lượt chạy đồng thời của Lambda cho cả tài khoản, nên chưa thử mức cao hơn; khi chạy thật có thể đặt reserved concurrency cho hàm check-in.
- Mỗi lượt check-in là một lần ghi có điều kiện vào bảng Tickets và một lần cập nhật bộ đếm; DynamoDB on-demand không báo lỗi giới hạn ở mức 217 request/giây.

## Minh chứng

- [W4-05a](../evidence/Week4/W4-05a-load-test-loi-dang-ky.png): lần 1, 120 lượt đăng ký bị báo nhầm hết chỗ.
- [W4-05](../evidence/Week4/W4-05-load-test-500.png): lần 2 sau khi sửa, smoke test 23 PASS và load test 500/500.
