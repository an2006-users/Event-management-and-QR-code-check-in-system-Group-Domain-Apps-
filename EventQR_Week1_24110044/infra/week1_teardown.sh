#!/usr/bin/env bash
# Xóa tài nguyên tuần 1 – CHỈ dùng trên TÀI KHOẢN KIỂM THỬ, không chạy trên tài khoản chính.
# Cách dùng: bash infra/week1_teardown.sh <MSSV>
set -uo pipefail

OWNER="${1:?Thiếu MSSV}"
export AWS_DEFAULT_REGION=us-east-1

aws sts get-caller-identity
read -r -p "Xóa toàn bộ tài nguyên EventQR trên tài khoản trên? Gõ XOA để xác nhận: " OK
[ "$OK" = "XOA" ] || { echo "Đã hủy."; exit 1; }

for t in eventqr-events eventqr-tickets eventqr-blocklist; do
  aws dynamodb delete-table --table-name "$t" >/dev/null && echo "Đã xóa bảng $t"
done

aws s3 rb "s3://eventqr-${OWNER}-qr" --force && echo "Đã xóa bucket"

TOPIC=$(aws sns list-topics --query "Topics[?ends_with(TopicArn, ':eventqr-ticket-notify')].TopicArn" --output text)
[ -n "$TOPIC" ] && aws sns delete-topic --topic-arn "$TOPIC" && echo "Đã xóa SNS topic"

aws secretsmanager delete-secret --secret-id eventqr/hmac-key --force-delete-without-recovery >/dev/null && echo "Đã xóa secret"

echo "Hoàn tất."
