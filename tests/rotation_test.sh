#!/usr/bin/env bash
# Kiem thu xoay khoa HMAC – EventQR.
# Chay trong CloudShell, tu thu muc goc cua repo, sau khi deploy (co ham eventqr-rotate-key):
# bash tests/rotation_test.sh
# Kich ban: phat ve bang khoa hien tai -> xoay khoa -> ve cu van check-in duoc (khoa cu o AWSPREVIOUS)
# -> ve moi phat sau khi xoay cung check-in duoc. Chi in kid va nhan phien ban, KHONG in gia tri khoa.
set -uo pipefail
export AWS_PAGER="" AWS_DEFAULT_REGION=us-east-1
API=$(cat .api_url 2>/dev/null) || { echo "Thieu file .api_url, hay deploy truoc"; exit 2; }
SECRET=eventqr/hmac-key
ADMIN=$(aws secretsmanager get-secret-value --secret-id eventqr/admin-key --query SecretString --output text 2>/dev/null) \
  || { echo "Khong doc duoc khoa quan tri eventqr/admin-key, hay deploy truoc"; exit 2; }
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
ROT_ARN="arn:aws:lambda:us-east-1:${ACCOUNT}:function:eventqr-rotate-key"
PASS=0; FAIL=0; TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

check() { if [ "$2" = "$3" ]; then PASS=$((PASS+1)); echo "PASS  $1 ($3)"; else FAIL=$((FAIL+1)); echo "FAIL  $1 (mong doi $2, nhan $3)"; fi; }
cur_kid() { aws secretsmanager get-secret-value --secret-id "$SECRET" --version-stage AWSCURRENT --query SecretString --output text | python3 -c 'import sys,json;print(json.load(sys.stdin)["kid"])'; }
stages() { aws secretsmanager describe-secret --secret-id "$SECRET" --query 'VersionIdsToStages' --output json; }
post() { curl -s -o "$TMP/body" -w '%{http_code}' -X POST "$API$1" -H 'content-type: application/json' -H "x-admin-key: $ADMIN" -d "$2"; }
field() { python3 -c "import json;print(json.load(open('$TMP/body')).get('$1',''))"; }
qr_of() { for _ in $(seq 1 10); do q=$(aws dynamodb get-item --table-name eventqr-tickets --key "{\"ticketId\":{\"S\":\"$1\"}}" --query 'Item.qrPayload.S' --output text); [ -n "$q" ] && [ "$q" != "None" ] && { echo "$q"; return; }; sleep 2; done; }
kid_of() { echo "$1" | cut -d. -f4; }

echo "== EventQR rotation test | $(TZ=Asia/Ho_Chi_Minh date '+%d/%m/%Y %H:%M:%S') =="
OLD_KID=$(cur_kid); echo "Khoa hien tai truoc khi xoay: kid $OLD_KID"

post /events "{\"name\":\"Rotation test\",\"venue\":\"Test\",\"startAt\":\"$(date -u -d '+7 days' +%Y-%m-%dT08:00:00+07:00)\",\"capacity\":10}" >/dev/null
EV=$(field eventId)
post /register "{\"eventId\":\"$EV\",\"fullName\":\"Ve truoc khi xoay\",\"email\":\"rot1@test.local\"}" >/dev/null
TK1=$(field ticketId); QR1=$(qr_of "$TK1")
check "Ve cu ky bang khoa hien tai" "$OLD_KID" "$(kid_of "$QR1")"

echo "Bat rotation va xoay khoa ngay..."
aws secretsmanager rotate-secret --secret-id "$SECRET" --rotation-lambda-arn "$ROT_ARN" \
  --rotation-rules AutomaticallyAfterDays=30 >/dev/null || { echo "FAIL  Goi rotate-secret bi tu choi"; exit 1; }
for _ in $(seq 1 20); do NEW_KID=$(cur_kid); [ "$NEW_KID" != "$OLD_KID" ] && break; sleep 3; done
echo "Khoa hien tai sau khi xoay: kid $NEW_KID"
[ "$NEW_KID" != "$OLD_KID" ] && check "Khoa da duoc xoay" "doi" "doi" || check "Khoa da duoc xoay" "doi" "khong doi"
echo "Nhan phien ban (khong co gia tri khoa):"; stages

code=$(post /checkin "{\"qrPayload\":\"$QR1\",\"gateId\":\"gate-rot\"}")
check "Ve cu (kid $OLD_KID) van check-in duoc sau khi xoay" 200 "$code"

post /register "{\"eventId\":\"$EV\",\"fullName\":\"Ve sau khi xoay\",\"email\":\"rot2@test.local\"}" >/dev/null
TK2=$(field ticketId); QR2=$(qr_of "$TK2")
echo "Ve moi ky bang kid $(kid_of "$QR2") (generate-qr doc lai khoa toi da sau 5 phut)"
code=$(post /checkin "{\"qrPayload\":\"$QR2\",\"gateId\":\"gate-rot\"}")
check "Ve phat sau khi xoay check-in duoc" 200 "$code"

echo; echo "== Tong ket: $PASS PASS, $FAIL FAIL =="
[ "$FAIL" -eq 0 ]
