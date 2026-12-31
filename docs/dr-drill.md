# Diễn tập khôi phục dữ liệu bằng PITR – EventQR
Ngày 31/12/2026, tài khoản 9923-8242-0471 (us-east-1), bảng `eventqr-tickets`

Kết quả: **khôi phục thành công**, bảng khôi phục sẵn sàng sau **3 phút 51 giây** (RTO), vé bị xóa nhầm được lấy lại đầy đủ.

## Kịch bản

Giả lập sự cố xóa nhầm một vé trong bảng Tickets, rồi dùng Point-in-time recovery (PITR) của DynamoDB để lấy lại. Toàn bộ các bước chạy bằng script [`infra/week4_pitr_drill.sh`](../infra/week4_pitr_drill.sh), chạy lại được trên tài khoản khác.

| Bước | Thời điểm (giờ VN) | Việc làm | Kết quả |
|---|---|---|---|
| 0 | 15:06:14 | Kiểm tra PITR trên bảng Tickets | ENABLED, khôi phục được từ 08/12/2026 đến gần hiện tại |
| 1 | 15:06:17 | Tạo sự kiện và vé thử `tk4255c98dcef34fe2` | Vé có trong bảng |
| 2 | 15:11:33 | Chờ PITR ghi nhận vé, lấy mốc khôi phục T | T = 15:06:33 (08:06:33 UTC); bảng gốc có 68 vé |
| 3 | 15:11:34 | Sự cố giả lập: xóa vé thử khỏi bảng gốc | Không còn tìm thấy vé, bảng gốc còn 67 vé |
| 4 | 15:11:36 → 15:15:26 | Khôi phục bảng về thời điểm T sang bảng mới `eventqr-tickets-restore-202612310811` | Bảng mới ACTIVE sau 3 phút 51 giây |
| 5 | 15:15:30 | So số vé, tìm vé thử, chép vé trở lại bảng gốc | Bảng khôi phục có 68 vé, có vé thử; bảng gốc tìm lại được vé |
| 6 | 15:15:32 | Xóa bảng khôi phục | Trạng thái DELETING, không phát sinh chi phí lưu trữ thêm |

## RTO và RPO

| Chỉ số | Kết quả lần diễn tập | Ghi chú |
|---|---|---|
| RTO (thời gian khôi phục) | 3 phút 51 giây | Thời gian tạo bảng khôi phục với 68 vé; bảng lớn hơn sẽ lâu hơn. Cộng thêm thời gian chép dữ liệu cần thiết về bảng gốc |
| RPO (dữ liệu có thể mất) | Khoảng 5 phút | Mốc khôi phục mới nhất của PITR chậm hơn hiện tại khoảng 5 phút (vé tạo lúc 15:06:17, đến 15:11:33 mới khôi phục được tới 15:06:33). Thay đổi trong 5 phút cuối trước sự cố có thể chưa khôi phục được ngay |
| Thời gian giữ bản sao lưu | 35 ngày | PITR khôi phục được về bất kỳ giây nào trong 35 ngày gần nhất |

## Cách khôi phục khi có sự cố thật

1. Xác định thời điểm ngay trước sự cố, kiểm tra thời điểm đó nằm giữa `EarliestRestorableDateTime` và `LatestRestorableDateTime` (`aws dynamodb describe-continuous-backups --table-name eventqr-tickets`).
2. Khôi phục sang **bảng mới**: `aws dynamodb restore-table-to-point-in-time --source-table-name eventqr-tickets --target-table-name eventqr-tickets-restore-<thời gian> --restore-date-time <thời điểm>`. PITR không ghi đè lên bảng gốc.
3. Đối chiếu bảng mới với bảng gốc, chép những bản ghi bị mất về bảng gốc (như bước 5), hoặc trỏ biến môi trường `TICKETS_TABLE` của các hàm Lambda sang bảng mới nếu bảng gốc hỏng nhiều.
4. Bảng khôi phục không mang theo cài đặt PITR, TTL, tag: bật lại nếu dùng bảng mới lâu dài; nếu chỉ dùng để lấy dữ liệu thì xóa sau khi xong.

## Minh chứng

- [W4-04](../evidence/Week4/W4-04-pitr-dien-tap.png): toàn bộ kết quả chạy script, 6 bước và dòng kết quả THANH CONG.
