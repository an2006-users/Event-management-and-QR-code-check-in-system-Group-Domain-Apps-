# Nhật ký Final Demo EventQR – Week 4

## Môi trường thực tế

- Runtime: Python 3.12.10.
- URL local: `http://127.0.0.1:8765/`.
- Demo dùng giao diện hiện có; các kết quả API được hiển thị trong ảnh, không dùng mock data.
- Không ghi token, HMAC key, QR payload hoặc dữ liệu cá nhân trong tài liệu.

## Các thao tác đã trình diễn

| Thứ tự | Thao tác | Request/kết quả thực tế | Minh chứng |
|---:|---|---|---|
| 1 | Mở giao diện EventQR | Homepage và các tab được hiển thị trên local server | [Homepage](../../evidence/week4/09-final-demo/W4-09a-homepage.jpg) |
| 2 | Đăng ký vé | `POST /register` thành công; UI hiển thị QR | [Registration](../../evidence/week4/09-final-demo/W4-09b-registration.jpg) |
| 3 | Check-in | Gửi QR qua `POST /checkin`; API trả HTTP `200` | [Check-in](../../evidence/week4/09-final-demo/W4-09c-checkin.jpg) |
| 4 | Xem thống kê | Tải stats cho event; UI hiển thị capacity `100`, registered `1`, checked-in `1`, rate `100%` | [Statistics](../../evidence/week4/09-final-demo/W4-09d-statistics.jpg) |
| 5 | Thu hồi vé | `POST /tickets/{id}/revoke` cho vé test; API trả HTTP `200`, `result: REVOKED` | [Revoke](../../evidence/week4/09-final-demo/W4-09e-revoke.jpg) |

## Evidence bổ sung đã trình bày

- Đăng ký email trùng: lần đầu `201`, lần sau `409 EMAIL_ALREADY_REGISTERED` — [evidence](../../evidence/week4/03-email-uniqueness/).
- Hai check-in đồng thời: một `200`, một `409 ALREADY_CHECKED_IN` — [ảnh concurrency](../../evidence/week4/05-load-testing/W4-01-concurrent-checkin.jpg).
- Load test: dùng kết quả đã lưu, không chạy lại trong demo — [`summary.json`](../../evidence/week4/05-load-testing/summary.json), [`results.csv`](../../evidence/week4/05-load-testing/results.csv).
- PITR restore và inventory AWS: [restore evidence](../../evidence/week4/06-dynamodb-pitr-restore/), [resource inventory](./resource-cleanup.md).

Các ảnh trên là bằng chứng của lần demo/kiểm thử đã ghi nhận; không hàm ý các request đã được chạy lại khi trình bày tài liệu này.
