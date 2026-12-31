"""Load test 500 luot check-in – EventQR tuan 4.

Chay trong CloudShell, tu thu muc goc cua repo, sau khi da deploy:
    python3 loadtest/checkin_500.py            # mac dinh 500 ve, 50 luong song song
    N=200 P=20 python3 loadtest/checkin_500.py # doi so ve / so luong

Kich ban:
  1. Tao su kien suc chua N (gui khoa quan tri doc tu Secrets Manager, khong in ra).
  2. Dang ky N ve, moi ve mot email rieng.
  3. Cho generate-qr ky xong N ma QR.
  4. Gui N request check-in song song (P luong) -> dem ma HTTP, do do tre.
  5. Doi chieu GET /stats va lay so lieu CloudWatch cua ham eventqr-checkin.
"""
import concurrent.futures as cf
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.request

import boto3

N = int(os.environ.get("N", "500"))
P = int(os.environ.get("P", "50"))
REGION = "us-east-1"
API = open(".api_url").read().strip()
ADMIN = boto3.client("secretsmanager", region_name=REGION).get_secret_value(
    SecretId="eventqr/admin-key")["SecretString"].strip()
ddb = boto3.client("dynamodb", region_name=REGION)
cw = boto3.client("cloudwatch", region_name=REGION)


def now():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).strftime("%H:%M:%S")


def call(method, path, body=None, admin=False):
    headers = {"content-type": "application/json"}
    if admin:
        headers["x-admin-key"] = ADMIN
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers=headers)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            code, out = r.status, r.read()
    except urllib.error.HTTPError as e:
        code, out = e.code, e.read()
    except Exception as e:  # mat ket noi, het thoi gian cho
        code, out = 0, str(e).encode()
    ms = (time.time() - t0) * 1000
    try:
        out = json.loads(out)
    except ValueError:
        out = {"raw": out.decode(errors="replace")[:200]}
    return code, ms, out


def pct(values, p):
    s = sorted(values)
    return s[min(len(s) - 1, int(round(p / 100 * (len(s) - 1))))] if s else 0


def summary(name, results):
    codes = {}
    for c, _, _ in results:
        codes[c] = codes.get(c, 0) + 1
    ms = [m for _, m, _ in results]
    print(f"  {name}: {len(results)} request | ma HTTP: "
          + ", ".join(f"{c}: {n}" for c, n in sorted(codes.items()))
          + f" | do tre ms: trung binh {sum(ms)/len(ms):.0f}, p50 {pct(ms,50):.0f}, "
            f"p95 {pct(ms,95):.0f}, lon nhat {max(ms):.0f}")
    return codes


print(f"== EventQR load test {N} luot check-in, {P} luong | API: {API} | "
      f"{dt.datetime.now(dt.timezone(dt.timedelta(hours=7))):%d/%m/%Y %H:%M:%S} ==")

# 1. Su kien
start_at = (dt.datetime.now(dt.timezone(dt.timedelta(hours=7))) + dt.timedelta(days=7)).replace(
    hour=8, minute=0, second=0, microsecond=0).isoformat()
code, _, out = call("POST", "/events", {"name": f"Load test {N}", "venue": "Lab",
                                         "startAt": start_at, "capacity": N}, admin=True)
assert code == 201, f"Tao su kien that bai: {code} {out}"
ev = out["eventId"]
print(f"[{now()}] Buoc 1. Tao su kien {ev}, suc chua {N}")

# 2. Dang ky N ve (10 luong de khong lam nghen ham generate-qr chay nen)
tag = int(time.time())
t0 = time.time()
with cf.ThreadPoolExecutor(10) as ex:
    reg = list(ex.map(lambda i: call("POST", "/register", {
        "eventId": ev, "fullName": f"Khach {i}", "email": f"load-{tag}-{i}@test.local"}), range(N)))
tickets = [o["ticketId"] for c, _, o in reg if c == 201]
print(f"[{now()}] Buoc 2. Dang ky xong trong {time.time()-t0:.0f} giay")
summary("Dang ky", reg)

# 3. Cho QR
print(f"[{now()}] Buoc 3. Cho generate-qr ky ma QR cho {len(tickets)} ve...")
qr = {}
deadline = time.time() + 600
while len(qr) < len(tickets) and time.time() < deadline:
    missing = [t for t in tickets if t not in qr]
    for i in range(0, len(missing), 100):
        keys = [{"ticketId": {"S": t}} for t in missing[i:i + 100]]
        got = ddb.batch_get_item(RequestItems={"eventqr-tickets": {
            "Keys": keys, "ProjectionExpression": "ticketId, qrPayload"}})
        for it in got["Responses"]["eventqr-tickets"]:
            if "qrPayload" in it:
                qr[it["ticketId"]["S"]] = it["qrPayload"]["S"]
    if len(qr) < len(tickets):
        time.sleep(5)
print(f"[{now()}] Co ma QR cho {len(qr)}/{len(tickets)} ve")

# 4. Check-in song song
gates = [f"gate-{g}" for g in range(1, 6)]
payloads = list(qr.values())
cw_start = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)
t0 = time.time()
with cf.ThreadPoolExecutor(P) as ex:
    res = list(ex.map(lambda x: call("POST", "/checkin", {
        "qrPayload": x[1], "gateId": gates[x[0] % len(gates)]}), enumerate(payloads)))
elapsed = time.time() - t0
print(f"[{now()}] Buoc 4. Gui {len(res)} check-in trong {elapsed:.1f} giay "
      f"({len(res)/elapsed:.0f} request/giay)")
codes = summary("Check-in", res)

# 5. Doi chieu thong ke va CloudWatch
code, _, st = call("GET", f"/stats?eventId={ev}", admin=True)
print(f"[{now()}] Buoc 5. GET /stats: HTTP {code} | registered {st.get('registered')}, "
      f"checkedIn {st.get('checkedIn')}, bo dem {st.get('counters')}")
ok = st.get("checkedIn") == codes.get(200, 0)
print(f"  So check-in thanh cong khop thong ke: {'CO' if ok else 'KHONG'}")

print(f"[{now()}] Cho 2 phut de CloudWatch cap nhat so lieu...")
time.sleep(120)
cw_end = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=1)


def metric(name, stat, fn="eventqr-checkin"):
    pts = cw.get_metric_statistics(Namespace="AWS/Lambda", MetricName=name,
                                   Dimensions=[{"Name": "FunctionName", "Value": fn}],
                                   StartTime=cw_start, EndTime=cw_end, Period=60, Statistics=[stat])["Datapoints"]
    vals = [p[stat] for p in pts]
    if not vals:
        return 0
    return sum(vals) if stat == "Sum" else max(vals)


print("  CloudWatch ham eventqr-checkin trong luc test:")
print(f"    Invocations {metric('Invocations','Sum'):.0f} | Errors {metric('Errors','Sum'):.0f} | "
      f"Throttles {metric('Throttles','Sum'):.0f} | ConcurrentExecutions lon nhat "
      f"{metric('ConcurrentExecutions','Maximum'):.0f} | Duration lon nhat {metric('Duration','Maximum'):.0f} ms")

print()
print(f"== Ket qua: {codes.get(200,0)}/{len(res)} check-in 200, "
      f"{sum(n for c, n in codes.items() if c != 200)} khong thanh cong | thong ke khop: "
      f"{'CO' if ok else 'KHONG'} ==")
