#!/usr/bin/env bash
# Giam sat bo sung tuan 4 – EventQR (chay sau infra/week3_monitoring.sh).
# Chay trong CloudShell, tu thu muc goc cua repo:
#   bash infra/week4_monitoring.sh <MSSV>
# Them:
#   - Alarm dung luong DynamoDB: so lan bi throttle doc/ghi cua 3 bang (eventqr-<bang>-throttle)
#   - Alarm SNS gui that bai: NumberOfNotificationsFailed cua topic eventqr-ticket-notify
#   - Dashboard EventQR: luot dang ky va check-in moi phut, do tre p95/p99, loi Lambda, API 4xx/5xx,
#     dung luong DynamoDB, SNS, trang thai alarm
# Chay lai nhieu lan duoc (put-metric-alarm va put-dashboard ghi de).
set -euo pipefail
export AWS_PAGER="" AWS_DEFAULT_REGION=us-east-1
OWNER="${1:?Thieu MSSV. Cach dung: bash infra/week4_monitoring.sh <MSSV>}"
TOPIC_ARN=$(aws sns list-topics --query "Topics[?ends_with(TopicArn, ':eventqr-ticket-notify')].TopicArn | [0]" --output text)
API_ID=$(aws apigatewayv2 get-apis --query "Items[?Name=='eventqr-api'].ApiId | [0]" --output text)
TAGS="Key=Project,Value=EventQR Key=Owner,Value=${OWNER} Key=Environment,Value=dev"
[ "$TOPIC_ARN" = "None" ] && { echo "Khong tim thay SNS topic eventqr-ticket-notify"; exit 1; }
echo "Topic: $TOPIC_ARN | API: $API_ID"

# ---------- 1. Alarm DynamoDB: ReadThrottleEvents + WriteThrottleEvents cua tung bang ----------
for T in events tickets blocklist; do
  TABLE="eventqr-$T"
  METRICS=$(python3 - "$TABLE" <<'PY'
import json, sys
t = sys.argv[1]
def m(i, name):
    return {"Id": i, "ReturnData": False, "MetricStat": {"Metric": {"Namespace": "AWS/DynamoDB", "MetricName": name,
            "Dimensions": [{"Name": "TableName", "Value": t}]}, "Period": 60, "Stat": "Sum"}}
print(json.dumps([m("r", "ReadThrottleEvents"), m("w", "WriteThrottleEvents"),
                  {"Id": "total", "Expression": "FILL(r,0)+FILL(w,0)", "Label": "Throttle doc+ghi", "ReturnData": True}]))
PY
)
  aws cloudwatch put-metric-alarm --alarm-name "eventqr-${T}-throttle" \
    --alarm-description "Bang $TABLE bi gioi han doc/ghi (vuot dung luong DynamoDB)" \
    --metrics "$METRICS" --comparison-operator GreaterThanOrEqualToThreshold --threshold 1 \
    --evaluation-periods 1 --treat-missing-data notBreaching \
    --alarm-actions "$TOPIC_ARN" --ok-actions "$TOPIC_ARN" --tags $TAGS
  echo "Alarm eventqr-${T}-throttle"
done

# ---------- 2. Alarm SNS gui email that bai ----------
aws cloudwatch put-metric-alarm --alarm-name "eventqr-sns-failed" \
  --alarm-description "SNS gui thong bao that bai (topic eventqr-ticket-notify)" \
  --namespace AWS/SNS --metric-name NumberOfNotificationsFailed \
  --dimensions Name=TopicName,Value=eventqr-ticket-notify --statistic Sum --period 300 \
  --comparison-operator GreaterThanOrEqualToThreshold --threshold 1 --evaluation-periods 1 \
  --treat-missing-data notBreaching --alarm-actions "$TOPIC_ARN" --tags $TAGS
echo "Alarm eventqr-sns-failed (chi gui khi ALARM: neu SNS hong thi email bao cung co the khong toi)"

# ---------- 3. Dashboard ----------
ALARMS=$(aws cloudwatch describe-alarms --alarm-name-prefix eventqr- --query 'MetricAlarms[].AlarmArn' --output json)
BODY=$(python3 - "$API_ID" "$ALARMS" <<'PY'
import json, sys
api, alarms = sys.argv[1], json.loads(sys.argv[2])
R = "us-east-1"
fns = ["register", "generate-qr", "checkin", "stats", "revoke", "rotate-key"]
tables = ["eventqr-events", "eventqr-tickets", "eventqr-blocklist"]
def w(x, y, wd, h, title, metrics, stat="Sum", period=60, view="timeSeries"):
    return {"type": "metric", "x": x, "y": y, "width": wd, "height": h,
            "properties": {"title": title, "region": R, "view": view, "stat": stat, "period": period, "metrics": metrics}}
widgets = [
    w(0, 0, 12, 6, "Luot dang ky va check-in moi phut", [
        ["AWS/Lambda", "Invocations", "FunctionName", "eventqr-register", {"label": "Dang ky"}],
        ["AWS/Lambda", "Invocations", "FunctionName", "eventqr-checkin", {"label": "Check-in"}]]),
    w(12, 0, 12, 6, "Do tre check-in (ms)", [
        ["AWS/Lambda", "Duration", "FunctionName", "eventqr-checkin", {"stat": "p95", "label": "p95"}],
        ["AWS/Lambda", "Duration", "FunctionName", "eventqr-checkin", {"stat": "p99", "label": "p99"}],
        ["AWS/Lambda", "ConcurrentExecutions", "FunctionName", "eventqr-checkin", {"stat": "Maximum", "label": "So luot chay dong thoi", "yAxis": "right"}]]),
    w(0, 6, 12, 6, "Loi va Throttles cua Lambda", [
        ["AWS/Lambda", m, "FunctionName", f"eventqr-{f}", {"label": f"{f} {m}"}] for f in fns for m in ("Errors", "Throttles")]),
    w(12, 6, 12, 6, "HTTP API: so request, loi 4xx, 5xx", [
        ["AWS/ApiGateway", m, "ApiId", api, "Stage", "$default", {"label": m}] for m in ("Count", "4xx", "5xx")]),
    w(0, 12, 12, 6, "DynamoDB: dung luong doc/ghi va throttle", [
        ["AWS/DynamoDB", m, "TableName", t, {"label": f"{t.replace('eventqr-', '')} {m}"}]
        for t in tables for m in ("ConsumedWriteCapacityUnits", "ConsumedReadCapacityUnits", "WriteThrottleEvents", "ReadThrottleEvents")]),
    w(12, 12, 12, 6, "SNS: tin gui va that bai", [
        ["AWS/SNS", m, "TopicName", "eventqr-ticket-notify", {"label": m}]
        for m in ("NumberOfMessagesPublished", "NumberOfNotificationsDelivered", "NumberOfNotificationsFailed")], period=300),
    {"type": "alarm", "x": 0, "y": 18, "width": 24, "height": 6,
     "properties": {"title": "Trang thai alarm EventQR", "alarms": alarms[:100]}},
]
print(json.dumps({"widgets": widgets}))
PY
)
aws cloudwatch put-dashboard --dashboard-name EventQR --dashboard-body "$BODY" --query 'DashboardValidationMessages' --output text
echo "Da cap nhat dashboard EventQR"
echo
aws cloudwatch describe-alarms --alarm-name-prefix eventqr- --query 'MetricAlarms[].[AlarmName,StateValue]' --output table
echo "Tong so alarm: $(aws cloudwatch describe-alarms --alarm-name-prefix eventqr- --query 'length(MetricAlarms)' --output text)"
