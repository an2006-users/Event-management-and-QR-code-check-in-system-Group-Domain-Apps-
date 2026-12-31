import hmac
import json
import os

import boto3
from botocore.exceptions import BotoCoreError, ClientError


_secrets_manager = boto3.client("secretsmanager")


def _unauthorized():
    return {"isAuthorized": False}


def lambda_handler(event, context):
    secret_id = os.environ.get("ADMIN_TOKEN_SECRET_ID")
    if not secret_id:
        return _unauthorized()

    headers = event.get("headers")
    if not isinstance(headers, dict):
        return _unauthorized()
    authorization = next(
        (
            value
            for name, value in headers.items()
            if name.lower() == "authorization" and isinstance(value, str)
        ),
        None,
    )
    if not authorization:
        return _unauthorized()

    scheme, separator, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not separator or not token.strip():
        return _unauthorized()
    token = token.strip()

    try:
        response = _secrets_manager.get_secret_value(SecretId=secret_id)
        secret = json.loads(response["SecretString"])
        expected_token = secret.get("token") if isinstance(secret, dict) else None
    except (BotoCoreError, ClientError, KeyError, TypeError, json.JSONDecodeError):
        return _unauthorized()

    if not isinstance(expected_token, str) or not expected_token:
        return _unauthorized()

    try:
        authorized = hmac.compare_digest(
            token.encode("utf-8"), expected_token.encode("utf-8")
        )
    except UnicodeEncodeError:
        authorized = False

    return {"isAuthorized": authorized}
