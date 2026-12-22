#!/usr/bin/env bash
set -Eeuo pipefail

# EventQR Week 3 - CloudWatch Lambda monitoring
# Account: 851725565467
# Region: us-east-1
# Default: dry-run. Use --apply to create/update alarms.

EXPECTED_ACCOUNT="851725565467"
REGION="us-east-1"
TOPIC_ARN="arn:aws:sns:us-east-1:851725565467:eventqr-ticket-notify"
EMAIL="24110044@student.hcmute.edu.vn"

FUNCTIONS=(
  "eventqr-register"
  "eventqr-checkin"
  "eventqr-generate-qr"
  "eventqr-stats"
)

MODE="dry-run"
if [[ "${1:-}" == "--apply" ]]; then
  MODE="apply"
elif [[ "${1:-}" == "--help" ]]; then
  echo "Usage: bash infra/week3_monitoring.sh [--apply]"
  echo "Default mode is dry-run."
  exit 0
elif [[ $# -gt 0 ]]; then
  echo "ERROR: Unknown argument: $1"
  echo "Usage: bash infra/week3_monitoring.sh [--apply]"
  exit 1
fi

export AWS_DEFAULT_REGION="$REGION"
export AWS_PAGER=""

echo "===== EVENTQR WEEK 3 MONITORING ====="
echo "Mode: $MODE"
echo "Region: $REGION"

command -v aws >/dev/null 2>&1 || {
  echo "ERROR: AWS CLI not found."
  exit 1
}

ACCOUNT_ID="$(aws sts get-caller-identity --query Account --output text)"
if [[ "$ACCOUNT_ID" != "$EXPECTED_ACCOUNT" ]]; then
  echo "ERROR: Wrong AWS account: $ACCOUNT_ID"
  echo "Expected: $EXPECTED_ACCOUNT"
  exit 1
fi

echo "AWS account verified: $ACCOUNT_ID"

FOUND_TOPIC="$(aws sns list-topics \
  --query "Topics[?TopicArn=='${TOPIC_ARN}'].TopicArn | [0]" \
  --output text)"

if [[ "$FOUND_TOPIC" != "$TOPIC_ARN" ]]; then
  echo "ERROR: SNS topic not found: $TOPIC_ARN"
  exit 1
fi

SUBSCRIPTION_ARN="$(aws sns list-subscriptions-by-topic \
  --topic-arn "$TOPIC_ARN" \
  --query "Subscriptions[?Protocol=='email' && Endpoint=='${EMAIL}'].SubscriptionArn | [0]" \
  --output text)"

if [[ -z "$SUBSCRIPTION_ARN" || "$SUBSCRIPTION_ARN" == "None" || "$SUBSCRIPTION_ARN" == "PendingConfirmation" ]]; then
  echo "ERROR: Email subscription is not confirmed."
  echo "Endpoint: $EMAIL"
  exit 1
fi

echo "SNS topic verified."
echo "Email subscription has a confirmed ARN."

echo
echo "===== VERIFY LAMBDA FUNCTIONS ====="

for FUNCTION in "${FUNCTIONS[@]}"; do
  FOUND_FUNCTION="$(aws lambda get-function \
    --function-name "$FUNCTION" \
    --query 'Configuration.FunctionName' \
    --output text)"

  if [[ "$FOUND_FUNCTION" != "$FUNCTION" ]]; then
    echo "ERROR: Lambda not found: $FUNCTION"
    exit 1
  fi

  echo "Verified: $FUNCTION"
done

echo
echo "===== CLOUDWATCH ALARM PLAN ====="

for FUNCTION in "${FUNCTIONS[@]}"; do
  for METRIC in Errors Throttles; do
    ALARM_NAME="eventqr-${FUNCTION#eventqr-}-${METRIC,,}"

    echo "Alarm: $ALARM_NAME"
    echo "  Function: $FUNCTION"
    echo "  Metric: $METRIC"
    echo "  Threshold: >= 1"
    echo "  Period: 300 seconds"
    echo "  Evaluation periods: 1"
    echo "  Missing data: notBreaching"
    echo "  SNS action: $TOPIC_ARN"

    if [[ "$MODE" == "apply" ]]; then
      aws cloudwatch put-metric-alarm \
        --alarm-name "$ALARM_NAME" \
        --alarm-description "EventQR Week 3: $METRIC for $FUNCTION" \
        --namespace "AWS/Lambda" \
        --metric-name "$METRIC" \
        --dimensions "Name=FunctionName,Value=$FUNCTION" \
        --statistic Sum \
        --period 300 \
        --evaluation-periods 1 \
        --datapoints-to-alarm 1 \
        --threshold 1 \
        --comparison-operator GreaterThanOrEqualToThreshold \
        --treat-missing-data notBreaching \
        --alarm-actions "$TOPIC_ARN"

      echo "Created/updated: $ALARM_NAME"
    fi
  done
done

echo
if [[ "$MODE" == "dry-run" ]]; then
  echo "DRY-RUN COMPLETE: No CloudWatch alarms were created or changed."
  echo "Review the plan, then run: bash infra/week3_monitoring.sh --apply"
else
  echo "APPLY COMPLETE: Alarm creation/update commands finished."
  echo "Verify the alarms in CloudWatch before recording evidence."
fi
