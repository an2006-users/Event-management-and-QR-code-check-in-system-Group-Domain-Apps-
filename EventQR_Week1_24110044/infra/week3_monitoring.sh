#!/usr/bin/env bash
# Giam sat tuan 3 – EventQR: alarm, dashboard va thoi gian luu log tren CloudWatch.
# Chay trong CloudShell (us-east-1), tu thu muc goc cua repo, sau khi da deploy:
# bash infra/week3_monitoring.sh <MSSV>
# Chay lai nhieu lan duoc: alarm, dashboard va retention deu ghi de ban cu.
set -euo pipefail
export AWS_PAGER="" AWS_DEFAULT_REGION=us-east-1

OWNER="${1:?Thieu MSSV. Cach dung: bash infra/week3_monitoring.sh <MSSV>}"
REGION=us-east-1
TOPIC_ARN=$(aws sns list-topics --query "Topics[?ends_with(TopicArn, ':eventqr-ticket-notify')].TopicArn | [0]" --output text)
[ "$TOPIC_ARN" = "None" ] && { echo "Khong tim thay SNS topic eventqr-ticket-notify"; exit 1; }
API_ID=$(aws apigatewayv2 get-apis --query "Items[?Name=='eventqr-api'].ApiId | [0]" --output text)
TAGS="Key=Project,Value=EventQR Key=Owner,Value=${OWNER} Key=Environment,Value=dev"

# Chi lay nhung ham da deploy
FUNCTIONS=""
for fn in eventqr-register eventqr-generate-qr eventqr-checkin eventqr-stats eventqr-revoke eventqr-rotate-key; do
  aws lambda get-function --function-name "$fn" >/dev/null 2>&1 && FUNCTIONS="$FUNCTIONS $fn" || echo "Bo qua $fn (chua deploy)"
done
echo "Topic: $TOPIC_ARN | API: $API_ID | Ham:$FUNCTIONS"

# ---------- 1. Alarm Errors va Throttles cho tung ham ----------
for fn in $FUNCTIONS; do
  for metric in Errors Throttles; do
    name="eventqr-${fn#eventqr-}-${metric,,}"
    aws cloudwatch put-metric-alarm \
      --alarm-name "$name" \
      --alarm-description "EventQR: $fn co $metric trong 1 phut" \
      --namespace AWS/Lambda --metric-name "$metric" \
      --dimensions Name=FunctionName,Value="$fn" \
      --statistic Sum --period 60 --evaluation-periods 1 \
      --threshold 1 --comparison-operator GreaterThanOrEqualToThreshold \
      --treat-missing-data notBreaching \
      --alarm-actions "$TOPIC_ARN" --ok-actions "$TOPIC_ARN" \
      --tags $TAGS
  done
done
echo "Da tao alarm Errors va Throttles cho:$FUNCTIONS"

# ---------- 2. Alarm loi 5xx cua HTTP API ----------
if [ "$API_ID" != "None" ]; then
  aws cloudwatch put-metric-alarm \
    --alarm-name eventqr-api-5xx \
    --alarm-description "EventQR: HTTP API tra loi 5xx" \
    --namespace AWS/ApiGateway --metric-name 5xx \
    --dimensions Name=ApiId,Value="$API_ID" Name=Stage,Value='$default' \
    --statistic Sum --period 60 --evaluation-periods 1 \
    --threshold 1 --comparison-operator GreaterThanOrEqualToThreshold \
    --treat-missing-data notBreaching \
    --alarm-actions "$TOPIC_ARN" --ok-actions "$TOPIC_ARN" \
    --tags $TAGS
  echo "Da tao alarm eventqr-api-5xx"
fi

# ---------- 3. Thoi gian luu log 14 ngay ----------
for fn in $FUNCTIONS; do
  if aws logs describe-log-groups --log-group-name-prefix "/aws/lambda/$fn" \
       --query "logGroups[?logGroupName=='/aws/lambda/$fn'] | length(@)" --output text | grep -q '^1$'; then
    aws logs put-retention-policy --log-group-name "/aws/lambda/$fn" --retention-in-days 14
    echo "Log /aws/lambda/$fn: luu 14 ngay"
  fi
done

# ---------- 4. Dashboard EventQR ----------
BODY=$(FUNCTIONS="$FUNCTIONS" API_ID="$API_ID" REGION="$REGION" python3 - <<'PY'
import json, os
fns = os.environ["FUNCTIONS"].split()
api, region = os.environ["API_ID"], os.environ["REGION"]
def lam(metric, stat):
    return [["AWS/Lambda", metric, "FunctionName", f] for f in fns]
def widget(title, metrics, stat, x, y, w=12, h=6):
    return {"type": "metric", "x": x, "y": y, "width": w, "height": h,
            "properties": {"title": title, "region": region, "stat": stat, "period": 60,
                           "view": "timeSeries", "metrics": metrics}}
widgets = [
    widget("Luot dang ky va check-in (so lan goi ham)",
           [["AWS/Lambda", "Invocations", "FunctionName", "eventqr-register"],
            ["AWS/Lambda", "Invocations", "FunctionName", "eventqr-checkin"]], "Sum", 0, 0),
    widget("Loi cua cac ham Lambda", lam("Errors", "Sum"), "Sum", 12, 0),
    widget("Thoi gian xu ly trung binh (ms)", lam("Duration", "Average"), "Average", 0, 6),
    widget("Throttles", lam("Throttles", "Sum"), "Sum", 12, 6),
]
if api != "None":
    widgets.append(widget("HTTP API: so request, loi 4xx, 5xx",
        [["AWS/ApiGateway", "Count", "ApiId", api, "Stage", "$default"],
         ["AWS/ApiGateway", "4xx", "ApiId", api, "Stage", "$default"],
         ["AWS/ApiGateway", "5xx", "ApiId", api, "Stage", "$default"]], "Sum", 0, 12, 24))
print(json.dumps({"widgets": widgets}))
PY
)
aws cloudwatch put-dashboard --dashboard-name EventQR --dashboard-body "$BODY" >/dev/null
echo "Da tao dashboard EventQR"

echo
aws cloudwatch describe-alarms --alarm-name-prefix eventqr- \
  --query 'MetricAlarms[].[AlarmName,StateValue]' --output table
