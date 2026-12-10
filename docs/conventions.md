# Quy ước của nhóm

## Region và quyền

- Chỉ dùng **us-east-1**.
- Mọi Lambda dùng execution role **LabRole**. Không tạo IAM user/role mới.

## Đặt tên

| Mục | Quy ước | Ví dụ |
|---|---|---|
| Tài nguyên | `eventqr-<thành phần>` | `eventqr-tickets`, `eventqr-checkin-fn` |
| Bucket S3 | `eventqr-<mssv>-<mục đích>` | `eventqr-24110005-qr` |
| Secret | `eventqr/<tên>` | `eventqr/hmac-key` |
| Lambda | `eventqr-<chức năng>-fn` | `eventqr-register-fn` |

## Tag bắt buộc

| Key | Value |
|---|---|
| `Project` | `EventQR` |
| `Owner` | MSSV người tạo tài nguyên (24110005 hoặc 24110044) |
| `Environment` | `dev` |

## Git

- Mỗi người commit bằng tài khoản GitHub của mình.
- Commit message: `[tuanX] <việc đã làm>`, ví dụ `[tuan1] them script dung ha tang`.
- Không commit khóa, access key, file `.env`.

## Ảnh bằng chứng

- Lưu vào `evidence/weekN/`, đặt tên `NN-mo-ta.png` (ví dụ `01-sts-identity.png`).
- Mỗi ảnh phải thấy Account ID, Region và thời gian.
