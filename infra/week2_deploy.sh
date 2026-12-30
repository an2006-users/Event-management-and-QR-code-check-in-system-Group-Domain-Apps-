#!/usr/bin/env bash
# Deploy tuan 2 – EventQR: 4 ham Lambda + HTTP API eventqr-api
# Chay trong AWS CloudShell (us-east-1), tu thu muc goc cua repo:
#   bash infra/week2_deploy.sh <MSSV> [ten-bucket]
# Vi du:
#   bash infra/week2_deploy.sh 24110005
#   bash infra/week2_deploy.sh 24110044 eventqr-24110044-851725565467-2026
# Chay lai nhieu lan duoc: ham da co thi cap nhat ma, route da co thi bo qua.
set -euo pipefail
export AWS_PAGER=""
export AWS_DEFAULT_REGION=us-east-1

OWNER="${1:?Thieu MSSV. Cach dung: bash infra/week2_deploy.sh <MSSV> [ten-bucket]}"
BUCKET="${2:-eventqr-${OWNER}-qr}"
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
ROLE_ARN="arn:aws:iam::${ACCOUNT}:role/LabRole"
TOPIC_ARN=$(aws sns list-topics --query "Topics[?ends_with(TopicArn, ':eventqr-ticket-notify')].TopicArn | [0]" --output text)
SECRET_ID="eventqr/hmac-key"
ADMIN_SECRET_ID="eventqr/admin-key"
API_NAME="eventqr-api"
TAGS="Project=EventQR,Owner=${OWNER},Environment=dev"
BUILD=$(mktemp -d)

echo "Tai khoan: $ACCOUNT | Bucket: $BUCKET | Topic: $TOPIC_ARN"
[ "$TOPIC_ARN" = "None" ] && { echo "Khong tim thay SNS topic eventqr-ticket-notify"; exit 1; }
aws s3api head-bucket --bucket "$BUCKET" || { echo "Khong tim thay bucket $BUCKET"; exit 1; }
aws secretsmanager describe-secret --secret-id "$SECRET_ID" --query Name --output text

# Khoa quan tri (tuan 4): tao mot lan, gia tri ngau nhien, khong in ra man hinh
if ! aws secretsmanager describe-secret --secret-id "$ADMIN_SECRET_ID" >/dev/null 2>&1; then
  aws secretsmanager create-secret --name "$ADMIN_SECRET_ID" \
    --description "Khoa quan tri EventQR cho POST /events, revoke, stats" \
    --secret-string "$(python3 -c 'import secrets;print(secrets.token_hex(24))')" \
    --tags "Key=Project,Value=EventQR" "Key=Owner,Value=${OWNER}" "Key=Environment,Value=dev" >/dev/null
  echo "Da tao secret $ADMIN_SECRET_ID"
fi

ENV_VARS="Variables={EVENTS_TABLE=eventqr-events,TICKETS_TABLE=eventqr-tickets,BLOCKLIST_TABLE=eventqr-blocklist,SECRET_ID=${SECRET_ID},ADMIN_SECRET_ID=${ADMIN_SECRET_ID},QR_BUCKET=${BUCKET},TOPIC_ARN=${TOPIC_ARN},GENERATE_QR_FN=eventqr-generate-qr}"

# ---------- 1. Dong goi va deploy Lambda ----------
package() {   # $1 = thu muc ma nguon (register, checkin, ...)
  local dir="$BUILD/$1"
  mkdir -p "$dir"
  cp "lambdas/$1/lambda_function.py" lambdas/common/eventqr_common.py "$dir/"
  if [ "$1" = "generate_qr" ]; then
    pip3 install --quiet --target "$dir" "qrcode==7.4.2" "pypng==0.20220715.0"
  fi
  (cd "$dir" && zip -qr "$BUILD/$1.zip" .)
}

deploy_fn() {  # $1 = ten ham, $2 = thu muc, $3 = timeout, $4 = bo nho
  local name="$1" src="$2"
  package "$src"
  if aws lambda get-function --function-name "$name" >/dev/null 2>&1; then
    echo "Cap nhat $name"
    aws lambda update-function-code --function-name "$name" --zip-file "fileb://$BUILD/$src.zip" >/dev/null
    aws lambda wait function-updated --function-name "$name"
    aws lambda update-function-configuration --function-name "$name" \
      --timeout "$3" --memory-size "$4" --environment "$ENV_VARS" >/dev/null
  else
    echo "Tao moi $name"
    aws lambda create-function --function-name "$name" --runtime python3.12 \
      --role "$ROLE_ARN" --handler lambda_function.lambda_handler \
      --zip-file "fileb://$BUILD/$src.zip" --timeout "$3" --memory-size "$4" \
      --environment "$ENV_VARS" --tags "$TAGS" >/dev/null
  fi
  aws lambda wait function-updated --function-name "$name"
}

deploy_fn eventqr-register    register    10 256
deploy_fn eventqr-generate-qr generate_qr 30 256
deploy_fn eventqr-checkin     checkin     10 256
deploy_fn eventqr-stats       stats       10 256
deploy_fn eventqr-revoke     revoke      10 256
deploy_fn eventqr-rotate-key rotate_key  30 256

# Cho phep Secrets Manager goi ham xoay khoa 
if ! aws lambda get-policy --function-name eventqr-rotate-key 2>/dev/null | grep -q secretsmanager-invoke; then
  aws lambda add-permission --function-name eventqr-rotate-key --statement-id secretsmanager-invoke \
    --action lambda:InvokeFunction --principal secretsmanager.amazonaws.com --source-account "$ACCOUNT" >/dev/null
  echo "Da cap quyen cho Secrets Manager goi eventqr-rotate-key"
fi

# ---------- 2. HTTP API ----------
CORS='{"AllowOrigins":["*"],"AllowMethods":["GET","POST","OPTIONS"],"AllowHeaders":["content-type","x-admin-key"]}'
API_ID=$(aws apigatewayv2 get-apis --query "Items[?Name=='${API_NAME}'].ApiId | [0]" --output text)
if [ "$API_ID" = "None" ]; then
  API_ID=$(aws apigatewayv2 create-api --name "$API_NAME" --protocol-type HTTP \
    --cors-configuration "$CORS" --tags "$TAGS" --query ApiId --output text)
  aws apigatewayv2 create-stage --api-id "$API_ID" --stage-name '$default' --auto-deploy >/dev/null
  echo "Da tao API $API_ID"
else
  # Cho phep trinh duyet gui header x-admin-key (trang dang ky tao su kien)
  aws apigatewayv2 update-api --api-id "$API_ID" --cors-configuration "$CORS" >/dev/null
fi

integration_for() {  # $1 = ten ham -> in ra IntegrationId (tao neu chua co)
  local arn="arn:aws:lambda:us-east-1:${ACCOUNT}:function:$1"
  local id
  id=$(aws apigatewayv2 get-integrations --api-id "$API_ID" \
       --query "Items[?IntegrationUri=='${arn}'].IntegrationId | [0]" --output text)
  if [ "$id" = "None" ]; then
    id=$(aws apigatewayv2 create-integration --api-id "$API_ID" --integration-type AWS_PROXY \
         --integration-uri "$arn" --payload-format-version 2.0 --query IntegrationId --output text)
    aws lambda add-permission --function-name "$1" --statement-id "apigw-${API_ID}" \
      --action lambda:InvokeFunction --principal apigateway.amazonaws.com \
      --source-arn "arn:aws:execute-api:us-east-1:${ACCOUNT}:${API_ID}/*" >/dev/null
  fi
  echo "$id"
}

add_route() {  # $1 = route key, $2 = ten ham
  local exists
  exists=$(aws apigatewayv2 get-routes --api-id "$API_ID" --query "Items[?RouteKey=='$1'].RouteId | [0]" --output text)
  if [ "$exists" = "None" ]; then
    aws apigatewayv2 create-route --api-id "$API_ID" --route-key "$1" \
      --target "integrations/$(integration_for "$2")" >/dev/null
    echo "Route: $1 -> $2"
  fi
}

add_route "POST /events"          eventqr-register
add_route "POST /register"        eventqr-register
add_route "GET /tickets/{id}/qr"  eventqr-generate-qr
add_route "POST /checkin"         eventqr-checkin
add_route "GET /stats"            eventqr-stats
add_route "POST /tickets/{id}/revoke" eventqr-revoke

API_URL=$(aws apigatewayv2 get-api --api-id "$API_ID" --query ApiEndpoint --output text)
echo "$API_URL" > .api_url
echo
echo "XONG. API: $API_URL   (da luu vao file .api_url)"
aws apigatewayv2 get-routes --api-id "$API_ID" --query 'Items[].RouteKey' --output table
rm -rf "$BUILD"
