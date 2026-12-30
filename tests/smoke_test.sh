#!/usr/bin/env bash
# Kiem thu tu dong API EventQR (chay lai duoc sau moi lan deploy).
# Chay trong CloudShell, tu thu muc goc cua repo, sau khi da chay infra/week2_deploy.sh:
#   bash tests/smoke_test.sh
# Ket qua: in PASS/FAIL tung ca, tong ket o cuoi; exit 0 neu tat ca PASS, 1 neu co ca FAIL.
# Tuan 4: POST /events, revoke, stats can khoa quan tri (header x-admin-key). Script tu doc khoa
# tu Secrets Manager (eventqr/admin-key) va KHONG in khoa ra man hinh.
set -uo pipefail
export AWS_PAGER="" AWS_DEFAULT_REGION=us-east-1

API="${API:-$(cat .api_url 2>/dev/null || true)}"
[ -n "$API" ] || { echo "Khong tim thay dia chi API (file .api_url). Hay chay infra/week2_deploy.sh truoc."; exit 2; }
ADMIN="${ADMIN_KEY:-$(aws secretsmanager get-secret-value --secret-id eventqr/admin-key --query SecretString --output text 2>/dev/null || true)}"
[ -n "$ADMIN" ] || { echo "Khong doc duoc khoa quan tri eventqr/admin-key. Hay chay infra/week2_deploy.sh truoc."; exit 2; }

PASS=0; FAIL=0; RESULTS=()
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

# call_as KHOA METHOD PATH [BODY] -> ghi body vao $TMP/body, tra ve HTTP code (KHOA rong = khong gui header)
call_as() {
  local key="$1"; shift
  local args=(-s -o "$TMP/body" -w '%{http_code}' -X "$1" "$API$2")
  [ -n "$key" ] && args+=(-H "x-admin-key: $key")
  [ -n "${3:-}" ] && args+=(-H 'content-type: application/json' -d "$3")
  curl "${args[@]}"
}
# call METHOD PATH [BODY] -> goi voi khoa quan tri dung
call() { call_as "$ADMIN" "$@"; }
field() { python3 -c "import sys,json;print(json.load(open('$TMP/body')).get('$1',''))" 2>/dev/null; }
check() {  # check "Ten ca" ma_mong_doi ma_thuc_te
  if [ "$2" = "$3" ]; then PASS=$((PASS+1)); RESULTS+=("PASS  $1 (HTTP $3)")
  else FAIL=$((FAIL+1)); RESULTS+=("FAIL  $1 (mong doi $2, nhan $3) $(head -c 200 "$TMP/body")"); fi
  echo "${RESULTS[-1]}"
}
qr_of() {  # doi generate-qr chay xong (toi da ~20 giay) roi lay qrPayload
  local q
  for _ in $(seq 1 10); do
    q=$(aws dynamodb get-item --table-name eventqr-tickets --key "{\"ticketId\":{\"S\":\"$1\"}}" \
        --query 'Item.qrPayload.S' --output text 2>/dev/null)
    [ -n "$q" ] && [ "$q" != "None" ] && { echo "$q"; return; }
    sleep 2
  done
  echo ""
}
new_event() {  # new_event ten startAt capacity -> in eventId
  call POST /events "{\"name\":\"$1\",\"venue\":\"Smoke test\",\"startAt\":\"$2\",\"capacity\":$3}" >/dev/null
  field eventId
}
email() { echo "smoke-$RANDOM$RANDOM@test.local"; }  # moi ve mot email rieng
register() {  # register eventId ten -> in ticketId
  call POST /register "{\"eventId\":\"$1\",\"fullName\":\"$2\",\"email\":\"$(email)\"}" >/dev/null
  field ticketId
}

echo "== EventQR smoke test | API: $API | $(TZ=Asia/Ho_Chi_Minh date '+%d/%m/%Y %H:%M:%S') =="
FUTURE=$(date -u -d '+7 days' +%Y-%m-%dT08:00:00+07:00)
PAST=$(date -u -d '-3 days' +%Y-%m-%dT08:00:00+07:00)

# 1. Tao su kien
code=$(call POST /events "{\"name\":\"Smoke test\",\"venue\":\"Smoke test\",\"startAt\":\"$FUTURE\",\"capacity\":100}")
EV=$(field eventId); check "Tao su kien" 201 "$code"

# 2. Thieu truong khi tao su kien
code=$(call POST /events '{"name":"Thieu truong"}'); check "Tao su kien thieu truong" 400 "$code"

# 3. Dang ky ve
code=$(call POST /register "{\"eventId\":\"$EV\",\"fullName\":\"Smoke Test\",\"email\":\"$(email)\"}")
TK=$(field ticketId); check "Dang ky ve" 201 "$code"

# 4. Dang ky vao su kien khong ton tai
code=$(call POST /register '{"eventId":"evkhongtontai","fullName":"X","email":"x@test.local"}')
check "Dang ky su kien khong ton tai" 404 "$code"

# 5. Anh QR duoc tao va lay qua presigned URL (302)
QR=$(qr_of "$TK")
code=$(call GET "/tickets/$TK/qr"); check "Lay anh QR (302 toi presigned URL)" 302 "$code"

# 6-7. Check-in lan 1 va lan 2
code=$(call POST /checkin "{\"qrPayload\":\"$QR\",\"gateId\":\"gate-1\"}"); check "Check-in lan 1" 200 "$code"
code=$(call POST /checkin "{\"qrPayload\":\"$QR\",\"gateId\":\"gate-2\"}"); check "Check-in lan 2 (da dung)" 409 "$code"

# 8. QR bi sua chu ky
code=$(call POST /checkin "{\"qrPayload\":\"${QR%?}X\"}"); check "QR bi sua chu ky" 401 "$code"

# 9. QR sai dinh dang
code=$(call POST /checkin '{"qrPayload":"khong-phai-ma-qr"}'); check "QR sai dinh dang" 401 "$code"

# 10. Ve het han
OLD=$(new_event "Smoke het han" "$PAST" 10); TK2=$(register "$OLD" "Het Han"); QR2=$(qr_of "$TK2")
code=$(call POST /checkin "{\"qrPayload\":\"$QR2\"}"); check "Ve het han" 410 "$code"

# 11. Ve bi thu hoi (ghi truc tiep vao Blocklist)
TK3=$(register "$EV" "Thu Hoi"); QR3=$(qr_of "$TK3"); NOW=$(date +%s)
aws dynamodb put-item --table-name eventqr-blocklist --item \
  "{\"ticketId\":{\"S\":\"$TK3\"},\"reason\":{\"S\":\"smoke test\"},\"revokedAt\":{\"N\":\"$NOW\"},\"expiresAt\":{\"N\":\"$((NOW + 86400))\"}}" >/dev/null
code=$(call POST /checkin "{\"qrPayload\":\"$QR3\"}"); check "Ve bi thu hoi" 403 "$code"

# 12. Su kien het cho
SMALL=$(new_event "Smoke het cho" "$FUTURE" 1); register "$SMALL" "Nguoi 1" >/dev/null
code=$(call POST /register "{\"eventId\":\"$SMALL\",\"fullName\":\"Nguoi 2\",\"email\":\"$(email)\"}")
check "Su kien het cho" 409 "$code"

# 13. Hai cong quet cung luc: dung 1 lan 200 va 1 lan 409
TK4=$(register "$EV" "Dong Thoi"); QR4=$(qr_of "$TK4")
curl -s -o /dev/null -w '%{http_code}' -H 'content-type: application/json' -d "{\"qrPayload\":\"$QR4\",\"gateId\":\"gate-A\"}" "$API/checkin" > "$TMP/a" &
curl -s -o /dev/null -w '%{http_code}' -H 'content-type: application/json' -d "{\"qrPayload\":\"$QR4\",\"gateId\":\"gate-B\"}" "$API/checkin" > "$TMP/b" &
wait
pair=$(printf '%s\n%s\n' "$(cat "$TMP/a")" "$(cat "$TMP/b")" | sort | tr '\n' ' ')
echo "{}" > "$TMP/body"; check "Hai cong quet cung luc (200 + 409)" "200 409 " "$pair"

# 14-17. Thu hoi ve bang API POST /tickets/{id}/revoke (tuan 3)
TK5=$(register "$EV" "Thu Hoi API"); QR5=$(qr_of "$TK5")
code=$(call POST "/tickets/$TK5/revoke" '{"reason":"smoke test"}'); check "Thu hoi ve bang API" 200 "$code"
code=$(call POST /checkin "{\"qrPayload\":\"$QR5\"}"); check "Check-in ve da thu hoi bang API" 403 "$code"
code=$(call POST "/tickets/$TK5/revoke" '{}'); check "Thu hoi lai ve da thu hoi" 409 "$code"
code=$(call POST "/tickets/tkkhongtontai/revoke" '{}'); check "Thu hoi ve khong ton tai" 404 "$code"

# 18. Thong ke: so dang ky va so da check-in khop bo dem
code=$(call GET "/stats?eventId=$EV")
ok=$(python3 - "$TMP/body" <<'PY'
import json,sys
d=json.load(open(sys.argv[1])); c=d.get("counters",{})
print("ok" if d.get("registered")==4 and d.get("checkedIn")==2 and c.get("registeredCount")==4 and c.get("checkedInCount")==2 else "sai")
PY
)
check "Thong ke (registered 4, checkedIn 2, khop bo dem)" "200 ok" "$code $ok"

# 19-21. Thao tac quan tri khong co khoa hoac sai khoa bi tu choi (tuan 4, T7)
code=$(call_as "" POST /events "{\"name\":\"Khong khoa\",\"venue\":\"X\",\"startAt\":\"$FUTURE\",\"capacity\":5}")
check "Tao su kien khong co khoa quan tri" 401 "$code"
TK6=$(register "$EV" "Thu Khoa Sai")
code=$(call_as "khoa-sai" POST "/tickets/$TK6/revoke" '{"reason":"ke tan cong"}')
check "Thu hoi ve voi khoa sai" 401 "$code"
code=$(call_as "" GET "/stats?eventId=$EV"); check "Xem thong ke khong co khoa quan tri" 401 "$code"

# 22-23. Moi email chi duoc mot ve cho moi su kien (tuan 4, T8)
DUP="trung-$RANDOM$RANDOM@test.local"
EV2=$(new_event "Smoke trung email" "$FUTURE" 10)
call POST /register "{\"eventId\":\"$EV2\",\"fullName\":\"Lan 1\",\"email\":\"$DUP\"}" >/dev/null
code=$(call POST /register "{\"eventId\":\"$EV2\",\"fullName\":\"Lan 2\",\"email\":\"${DUP^^}\"}")
check "Dang ky lai cung email (khac chu hoa) bi tu choi" 409 "$code"
code=$(call POST /register "{\"eventId\":\"$EV\",\"fullName\":\"Su kien khac\",\"email\":\"$DUP\"}")
check "Cung email dang ky su kien khac van duoc" 201 "$code"

echo
echo "== Tong ket: $PASS PASS, $FAIL FAIL tren $((PASS+FAIL)) ca =="
[ "$FAIL" -eq 0 ]
