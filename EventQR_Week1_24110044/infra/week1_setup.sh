#!/usr/bin/env bash
# Dựng hạ tầng nền tuần 1 – EventQR
# Cách dùng (trong AWS CloudShell, region us-east-1):
#   bash infra/week1_setup.sh <MSSV> <email-nhan-thong-bao>
# Ví dụ:
#   bash infra/week1_setup.sh 24110005 ten@student.hcmute.edu.vn
set -euo pipefail

OWNER="${1:?Thiếu MSSV. Cách dùng: bash infra/week1_setup.sh <MSSV> <email>}"
EMAIL="${2:?Thiếu email nhận thông báo SNS}"
P=EventQR
R=us-east-1
BUCKET="eventqr-${OWNER}-qr"
TAGS="Key=Project,Value=$P Key=Owner,Value=$OWNER Key=Environment,Value=dev"
export AWS_DEFAULT_REGION=$R

echo "== Tài khoản đang dùng =="
aws sts get-caller-identity
TZ=Asia/Ho_Chi_Minh date

echo "== 1. S3 bucket: $BUCKET =="
aws s3api create-bucket --bucket "$BUCKET" --region "$R"
aws s3api put-public-access-block --bucket "$BUCKET" \
  --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-encryption --bucket "$BUCKET" \
  --server-side-encryption-configuration '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'
aws s3api put-bucket-tagging --bucket "$BUCKET" \
  --tagging "TagSet=[{Key=Project,Value=$P},{Key=Owner,Value=$OWNER},{Key=Environment,Value=dev}]"

echo "== 2. DynamoDB tables =="
aws dynamodb create-table --table-name eventqr-events \
  --attribute-definitions AttributeName=eventId,AttributeType=S \
  --key-schema AttributeName=eventId,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --tags $TAGS >/dev/null

aws dynamodb create-table --table-name eventqr-tickets \
  --attribute-definitions AttributeName=ticketId,AttributeType=S AttributeName=eventId,AttributeType=S \
  --key-schema AttributeName=ticketId,KeyType=HASH \
  --global-secondary-indexes '[{"IndexName":"eventId-index","KeySchema":[{"AttributeName":"eventId","KeyType":"HASH"}],"Projection":{"ProjectionType":"ALL"}}]' \
  --billing-mode PAY_PER_REQUEST --tags $TAGS >/dev/null

aws dynamodb create-table --table-name eventqr-blocklist \
  --attribute-definitions AttributeName=ticketId,AttributeType=S \
  --key-schema AttributeName=ticketId,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST --tags $TAGS >/dev/null

echo "Chờ các bảng sẵn sàng..."
aws dynamodb wait table-exists --table-name eventqr-events
aws dynamodb wait table-exists --table-name eventqr-tickets
aws dynamodb wait table-exists --table-name eventqr-blocklist

echo "== 3. Bật PITR cho Tickets, TTL cho Blocklist =="
aws dynamodb update-continuous-backups --table-name eventqr-tickets \
  --point-in-time-recovery-specification PointInTimeRecoveryEnabled=true >/dev/null
aws dynamodb update-time-to-live --table-name eventqr-blocklist \
  --time-to-live-specification Enabled=true,AttributeName=expiresAt >/dev/null

echo "== 4. SNS topic + subscription email =="
TOPIC=$(aws sns create-topic --name eventqr-ticket-notify --tags $TAGS --query TopicArn --output text)
echo "Topic: $TOPIC"
aws sns subscribe --topic-arn "$TOPIC" --protocol email --notification-endpoint "$EMAIL" >/dev/null
echo ">> Mở email $EMAIL và bấm 'Confirm subscription', sau đó chạy:"
echo "   aws sns publish --topic-arn $TOPIC --message 'Test EventQR tuan 1'"

echo "== 5. Secret chứa khóa HMAC =="
KEY=$(openssl rand -base64 32)
aws secretsmanager create-secret --name eventqr/hmac-key \
  --description "Khoa HMAC ky ma QR (EventQR)" \
  --secret-string "{\"kid\":\"v1\",\"key\":\"$KEY\"}" \
  --tags $TAGS --query ARN --output text
unset KEY

echo "== 6. Kiểm tra tag =="
aws resourcegroupstaggingapi get-resources --tag-filters Key=Project,Values=$P \
  --query 'ResourceTagMappingList[].ResourceARN' --output table

echo "Hoàn tất. Nhớ chụp ảnh bằng chứng và End Lab khi xong buổi."
