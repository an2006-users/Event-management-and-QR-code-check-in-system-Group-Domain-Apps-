#!/usr/bin/env bash
# Gui 2 request check-in CUNG LUC cho cung mot ve (gia lap 2 cong quet trung).
# Ky vong: dung 1 request tra 200, request con lai tra 409.
# Cach dung (trong CloudShell, tu thu muc goc cua repo, sau khi da deploy):
#   bash loadtest/double_checkin.sh <ticketId>
set -euo pipefail
export AWS_PAGER=""
TICKET="${1:?Thieu ticketId}"
API=$(cat .api_url)
QR=$(aws dynamodb get-item --table-name eventqr-tickets --key "{\"ticketId\":{\"S\":\"$TICKET\"}}" \
     --query 'Item.qrPayload.S' --output text)
BODY1="{\"qrPayload\":\"$QR\",\"gateId\":\"gate-A\"}"
BODY2="{\"qrPayload\":\"$QR\",\"gateId\":\"gate-B\"}"
TZ=Asia/Ho_Chi_Minh date '+Bat dau: %H:%M:%S.%N'
curl -s -o /tmp/r1.json -w "gate-A -> HTTP %{http_code}\n" -H 'content-type: application/json' -d "$BODY1" "$API/checkin" &
curl -s -o /tmp/r2.json -w "gate-B -> HTTP %{http_code}\n" -H 'content-type: application/json' -d "$BODY2" "$API/checkin" &
wait
echo "gate-A: $(cat /tmp/r1.json)"
echo "gate-B: $(cat /tmp/r2.json)"