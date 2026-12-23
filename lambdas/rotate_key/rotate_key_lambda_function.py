# Lambda rotate-key: xoay khoa HMAC trong Secrets Manager (secret eventqr/hmac-key).
# Secrets Manager goi ham nay 4 lan cho moi lan xoay, moi lan mot buoc (event["Step"]):
# createSecret -> tao khoa moi {kid, key}, gan nhan AWSPENDING
# setSecret    -> khong can lam gi (khoa chi dung trong ung dung, khong co he thong ngoai)
# testSecret   -> kiem tra khoa moi doc duoc va dung dinh dang
# finishSecret -> chuyen nhan AWSCURRENT sang khoa moi; khoa cu tu nhan AWSPREVIOUS
# Ve da phat truoc khi xoay van check-in duoc vi ham checkin doc ca AWSPREVIOUS theo kid.

import base64
import json
import os
import re
import time
import boto3

sm = boto3.client("secretsmanager")

def next_kid(kid):
    m = re.fullmatch(r"v(\d+)", kid or "")
    return f"v{int(m.group(1)) + 1}" if m else f"v{int(time.time())}"

def create_secret(arn, token):
    try:  # da tao ban AWSPENDING cho token nay roi thi thoi (Secrets Manager co the goi lai)
        sm.get_secret_value(SecretId=arn, VersionId=token, VersionStage="AWSPENDING")
        return
    except sm.exceptions.ResourceNotFoundException:
        pass
    current = json.loads(sm.get_secret_value(SecretId=arn, VersionStage="AWSCURRENT")["SecretString"])
    new = {"kid": next_kid(current.get("kid")), "key": base64.b64encode(os.urandom(32)).decode()}
    sm.put_secret_value(SecretId=arn, ClientRequestToken=token,
                        SecretString=json.dumps(new), VersionStages=["AWSPENDING"])
    print("Tao khoa moi kid", new["kid"], "(khoa cu kid", current.get("kid"), ")")

def test_secret(arn, token):
    sec = json.loads(sm.get_secret_value(SecretId=arn, VersionId=token, VersionStage="AWSPENDING")["SecretString"])
    if not sec.get("kid") or len(base64.b64decode(sec["key"])) != 32:
        raise ValueError("Khoa moi khong dung dinh dang {kid, key 32 byte}")
    print("Khoa moi hop le, kid", sec["kid"])

def finish_secret(arn, token):
    meta = sm.describe_secret(SecretId=arn)
    current_version = next(v for v, stages in meta["VersionIdsToStages"].items() if "AWSCURRENT" in stages)
    if current_version == token:
        return
    sm.update_secret_version_stage(SecretId=arn, VersionStage="AWSCURRENT",
                                   MoveToVersionId=token, RemoveFromVersionId=current_version)
    print("Da chuyen AWSCURRENT sang ban moi", token)

def lambda_handler(event, context):
    arn, token, step = event["SecretId"], event["ClientRequestToken"], event["Step"]
    versions = sm.describe_secret(SecretId=arn).get("VersionIdsToStages", {})
    if token not in versions:
        raise ValueError("Phien ban khong thuoc secret nay")
    if "AWSCURRENT" in versions[token] and step != "finishSecret":
        return  # phien ban nay da la ban hien hanh
    if step == "createSecret":
        create_secret(arn, token)
    elif step == "setSecret":
        pass
    elif step == "testSecret":
        test_secret(arn, token)
    elif step == "finishSecret":
        finish_secret(arn, token)
    else:
        raise ValueError(f"Buoc khong hop le: {step}")
