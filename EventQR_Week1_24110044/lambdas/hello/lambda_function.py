"""Lambda thử nghiệm tuần 1: kiểm tra đường đi API Gateway (HTTP API) -> Lambda và quyền LabRole.
Sẽ được thay bằng các Lambda thật ở tuần 2.
"""
import json
import os
from datetime import datetime, timezone


def lambda_handler(event, context):
    body = {
        "message": "Hello from EventQR!",
        "region": os.environ.get("AWS_REGION"),
        "function": context.function_name,
        "time_utc": datetime.now(timezone.utc).isoformat(),
        "path": event.get("rawPath"),
    }
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, ensure_ascii=False),
    }
