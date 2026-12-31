#!/usr/bin/env bash
# Dien tap khoi phuc du lieu bang PITR (Point-in-time recovery) cho bang eventqr-tickets – tuan 4.
# Chay trong CloudShell, tu thu muc goc cua repo, sau khi da deploy:
#   bash infra/week4_pitr_drill.sh
# Kich ban:
#   1. Tao su kien va mot ve thu (ve "nan nhan").
#   2. Cho PITR ghi nhan ve do, lay moc thoi gian khoi phuc T.
#   3. Gia lap su co: xoa nham ve khoi bang eventqr-tickets.
#   4. Khoi phuc bang ve thoi diem T sang bang moi, do thoi gian khoi phuc (RTO).
#   5. Kiem tra ve co trong bang khoi phuc, chep ve tro lai bang goc.
#   6. Xoa bang khoi phuc de khong ton tai nguyen.
set -uo pipefail
export AWS_PAGER="" AWS_DEFAULT_REGION=us-east-1
TABLE=eventqr-tickets
API=$(cat .api_url 2>/dev/null) || { echo "Thieu file .api_url, hay deploy truoc"; exit 2; }
ADMIN=$(aws secretsmanager get-secret-value --secret-id eventqr/admin-key --query SecretString --output text 2>/dev/null) \
  || { echo "Khong doc duoc khoa quan tri, hay deploy truoc"; exit 2; }
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
now() { TZ=Asia/Ho_Chi_Minh date '+%H:%M:%S'; }
post() { curl -s -o "$TMP/body" -w '%{http_code}' -X POST "$API$1" -H 'content-type: application/json' -H "x-admin-key: $ADMIN" -d "$2"; }
field() { python3 -c "import json;print(json.load(open('$TMP/body')).get('$1',''))"; }
count() { aws dynamodb scan --table-name "$1" --select COUNT --query Count --output text; }
has_ticket() { aws dynamodb get-item --table-name "$1" --key "{\"ticketId\":{\"S\":\"$2\"}}" --query 'Item.ticketId.S' --output text; }
latest() { aws dynamodb describe-continuous-backups --table-name "$TABLE" \
  --query 'ContinuousBackupsDescription.PointInTimeRecoveryDescription.LatestRestorableDateTime' --output text; }

echo "== Dien tap PITR bang $TABLE | $(TZ=Asia/Ho_Chi_Minh date '+%d/%m/%Y %H:%M:%S') =="
aws dynamodb describe-continuous-backups --table-name "$TABLE" \
  --query 'ContinuousBackupsDescription.PointInTimeRecoveryDescription.[PointInTimeRecoveryStatus,EarliestRestorableDateTime,LatestRestorableDateTime]' --output table
[ "$(aws dynamodb describe-continuous-backups --table-name "$TABLE" --query 'ContinuousBackupsDescription.PointInTimeRecoveryDescription.PointInTimeRecoveryStatus' --output text)" = "ENABLED" ] \
  || { echo "PITR chua bat tren $TABLE"; exit 1; }

# 1. Ve thu
post /events "{\"name\":\"Dien tap PITR\",\"venue\":\"Lab\",\"startAt\":\"$(date -u -d '+7 days' +%Y-%m-%dT08:00:00+07:00)\",\"capacity\":10}" >/dev/null
EV=$(field eventId)
post /register "{\"eventId\":\"$EV\",\"fullName\":\"Ve dien tap PITR\",\"email\":\"pitr-$RANDOM@test.local\"}" >/dev/null
TK=$(field ticketId)
CREATED=$(date -u +%s)
echo "[$(now)] Buoc 1. Tao ve thu $TK"

# 2. Cho PITR ghi nhan ve (LatestRestorableDateTime thuong cham hon hien tai khoang 5 phut)
echo "[$(now)] Buoc 2. Cho moc khoi phuc moi nhat vuot qua luc tao ve (co the mat 5-6 phut)..."
for _ in $(seq 1 60); do
  L=$(latest); LE=$(date -u -d "$L" +%s)
  [ "$LE" -gt "$((CREATED + 5))" ] && break
  sleep 10
done
RESTORE_AT="$L"
echo "[$(now)] Moc khoi phuc T = $RESTORE_AT"
BEFORE=$(count "$TABLE"); echo "So ve trong bang goc truoc su co: $BEFORE"

# 3. Gia lap su co
aws dynamodb delete-item --table-name "$TABLE" --key "{\"ticketId\":{\"S\":\"$TK\"}}"
echo "[$(now)] Buoc 3. SU CO GIA LAP: da xoa ve $TK khoi bang goc (tim lai: '$(has_ticket "$TABLE" "$TK")')"

# 4. Khoi phuc sang bang moi
TARGET="$TABLE-restore-$(date +%Y%m%d%H%M)"
START=$(date +%s)
aws dynamodb restore-table-to-point-in-time --source-table-name "$TABLE" --target-table-name "$TARGET" \
  --restore-date-time "$RESTORE_AT" --query 'TableDescription.[TableName,TableStatus]' --output text
echo "[$(now)] Buoc 4. Dang khoi phuc ve thoi diem T sang $TARGET ..."
for _ in $(seq 1 120); do
  S=$(aws dynamodb describe-table --table-name "$TARGET" --query 'Table.TableStatus' --output text 2>/dev/null)
  [ "$S" = "ACTIVE" ] && break
  sleep 20
done
END=$(date +%s)
echo "[$(now)] Bang khoi phuc $S sau $(( (END-START)/60 )) phut $(( (END-START)%60 )) giay (RTO cua lan dien tap)"

# 5. Kiem tra va chep ve tro lai
AFTER=$(count "$TARGET"); GOC=$(count "$TABLE")
echo "So ve: bang khoi phuc $AFTER, bang goc sau su co $GOC"
FOUND=$(has_ticket "$TARGET" "$TK")
echo "Ve $TK trong bang khoi phuc: ${FOUND}"
if [ "$FOUND" = "$TK" ]; then
  aws dynamodb get-item --table-name "$TARGET" --key "{\"ticketId\":{\"S\":\"$TK\"}}" --query Item > "$TMP/item.json"
  aws dynamodb put-item --table-name "$TABLE" --item "file://$TMP/item.json"
  echo "[$(now)] Buoc 5. Da chep ve $TK tro lai bang goc (tim lai: '$(has_ticket "$TABLE" "$TK")')"
  RESULT="THANH CONG"
else
  RESULT="THAT BAI"
fi

# 6. Don dep
aws dynamodb delete-table --table-name "$TARGET" --query 'TableDescription.TableStatus' --output text
echo "[$(now)] Buoc 6. Da xoa bang khoi phuc $TARGET"
echo
echo "== Ket qua dien tap: $RESULT | RTO $(( (END-START)/60 )) phut $(( (END-START)%60 )) giay | moc khoi phuc $RESTORE_AT =="
[ "$RESULT" = "THANH CONG" ]
