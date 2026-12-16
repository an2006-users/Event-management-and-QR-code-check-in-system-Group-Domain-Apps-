#!/usr/bin/env bash
# Xoa tai nguyen tuan 2 – EventQR (4 ham Lambda + HTTP API eventqr-api).
# KHONG xoa bang DynamoDB, bucket S3, SNS topic va secret cua tuan 1.
# Cach dung (trong CloudShell, tu thu muc goc cua repo):
#   bash infra/week2_teardown.sh
set -euo pipefail
export AWS_PAGER="" AWS_DEFAULT_REGION=us-east-1

read -r -p "Go XOA de xoa Lambda va API tuan 2: " c
[ "$c" = "XOA" ] || { echo "Da huy."; exit 1; }

for f in eventqr-register eventqr-generate-qr eventqr-checkin eventqr-stats; do
  aws lambda delete-function --function-name "$f" && echo "Da xoa $f" || echo "Bo qua $f (khong ton tai)"
done

API_ID=$(aws apigatewayv2 get-apis --query "Items[?Name=='eventqr-api'].ApiId | [0]" --output text)
if [ "$API_ID" != "None" ]; then
  aws apigatewayv2 delete-api --api-id "$API_ID" && echo "Da xoa API $API_ID"
fi
rm -f .api_url
echo "Hoan tat."