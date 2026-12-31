"""Load test check-in EventQR tuan 4: 500 luot quet dong thoi, chung minh khong check-in trung, bao p95/p99.

Chay trong CloudShell, tu thu muc goc cua repo, sau khi da deploy:
    python3 loadtest/checkin_500_lan.py              # mac dinh 500 ve, moi ve quet 2 lan, 500 luong
    N=200 P=200 python3 loadtest/checkin_500_lan.py  # doi so ve / so luong

Kich ban:
  1. Tam chan email SNS (filter policy) de khong gui N email; tu mo lai khi ket thuc.
  2. Tao su kien suc chua N (gui khoa quan tri doc tu Secrets Manager, khong in ra).
  3. Dang ky N ve, moi ve mot email rieng; cho generate-qr ky xong N ma QR.
  4. Quet dong thoi: moi ve gui 2 request check-in tu 2 cong khac nhau, tong 2N request,
     P luong cung bat dau mot luc (Barrier) -> dung N lan 200 va N lan 409 neu khong co check-in trung.
  5. Doi chieu: moi ve dung 1 lan 200; DynamoDB co dung N ve CHECKED_IN; GET /stats va bo dem = N.
  6. Bao do tre p50/p95/p99 va so lieu CloudWatch cua ham eventqr-checkin.
"""
import concurrent.futures as cf
import datetime as dt
import json
import os
import threading
import time
import urllib.error
import urllib.request

import boto3
from boto3.dynamodb.conditions import Key

N = int(os.environ.get("N", "500"))
P = int(os.environ.get("P", "500"))
REGION = "us-east-1"
VN = dt.timezone(dt.timedelta(hours=7))
API = open(".api_url").read().strip()
ADMIN = boto3.client("secretsmanager", region_name=REGION).get_secret_value(
    SecretId="eventqr/admin-key")["SecretString"].strip()
ddb = boto3.client("dynamodb", region_name=REGION)
tickets_table = boto3.resource("dynamodb", region_name=REGION).Table("eventqr-tickets")
cw = boto3.client("cloudwatch", region_name=REGION)
sns = boto3.client("sns", region_name=REGION)


def now():
    return dt.datetime.now(VN).strftime("%H:%M:%S")


def call(method, path, body=None, admin=False):
    headers = {"content-type": "application/json"}
    if admin:
        headers["x-admin-key"] = ADMIN
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers=headers)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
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
            f"p95 {pct(ms,95):.0f}, p99 {pct(ms,99):.0f}, lon nhat {max(ms):.0f}")
    return codes


# ---------- 1. Tam chan email SNS ----------
topic = next(t["TopicArn"] for t in sns.list_topics()["Topics"] if t["TopicArn"].endswith(":eventqr-ticket-notify"))
subs = [s["SubscriptionArn"] for s in sns.list_subscriptions_by_topic(TopicArn=topic)["Subscriptions"]
        if s["Protocol"] == "email" and s["SubscriptionArn"].startswith("arn:")]
old_policy = {}
for s in subs:
    old_policy[s] = sns.get_subscription_attributes(SubscriptionArn=s)["Attributes"].get("FilterPolicy", "{}")
    sns.set_subscription_attributes(SubscriptionArn=s, AttributeName="FilterPolicy",
                                    AttributeValue='{"loadtest":["cho-phep"]}')

print(f"== EventQR load test: {N} ve, moi ve quet 2 lan dong thoi ({2*N} request, {P} luong) | "
      f"API: {API} | {dt.datetime.now(VN):%d/%m/%Y %H:%M:%S} ==")
print(f"[{now()}] Buoc 1. Tam chan email SNS cho {len(subs)} dia chi (tu mo lai khi ket thuc)")

try:
    # ---------- 2. Su kien ----------
    start_at = (dt.datetime.now(VN) + dt.timedelta(days=7)).replace(
        hour=8, minute=0, second=0, microsecond=0).isoformat()
    code, _, out = call("POST", "/events", {"name": f"Load test {N} dong thoi", "venue": "Lab",
                                             "startAt": start_at, "capacity": N}, admin=True)
    assert code == 201, f"Tao su kien that bai: {code} {out}"
    ev = out["eventId"]
    print(f"[{now()}] Buoc 2. Tao su kien {ev}, suc chua {N}")

    # ---------- 3. Dang ky va cho QR ----------
    tag = int(time.time())
    t0 = time.time()
    with cf.ThreadPoolExecutor(20) as ex:
        reg = list(ex.map(lambda i: call("POST", "/register", {
            "eventId": ev, "fullName": f"Khach {i}", "email": f"load-{tag}-{i}@test.local"}), range(N)))
    tickets = [o["ticketId"] for c, _, o in reg if c == 201]
    print(f"[{now()}] Buoc 3. Dang ky xong trong {time.time()-t0:.0f} giay")
    summary("Dang ky", reg)

    qr = {}
    deadline = time.time() + 600
    while len(qr) < len(tickets) and time.time() < deadline:
        missing = [t for t in tickets if t not in qr]
        for i in range(0, len(missing), 100):
            got = ddb.batch_get_item(RequestItems={"eventqr-tickets": {
                "Keys": [{"ticketId": {"S": t}} for t in missing[i:i + 100]],
                "ProjectionExpression": "ticketId, qrPayload"}})
            for it in got["Responses"]["eventqr-tickets"]:
                if "qrPayload" in it:
                    qr[it["ticketId"]["S"]] = it["qrPayload"]["S"]
        if len(qr) < len(tickets):
            time.sleep(5)
    print(f"[{now()}] Co ma QR cho {len(qr)}/{len(tickets)} ve")

    # ---------- 4. Quet dong thoi: moi ve 2 lan, 2 cong ----------
    jobs = []
    for i, (tk, payload) in enumerate(qr.items()):
        jobs.append((tk, payload, f"gate-{(i % 5) + 1}"))
        jobs.append((tk, payload, f"gate-{((i + 2) % 5) + 1}"))
    # Hai lan quet cua mot ve dung canh nhau trong danh sach -> roi vao 2 luong khac nhau o cung mot dot,
    # nen duoc gui gan nhu cung luc (dieu kien de co the xay ra check-in trung).
    workers = min(P, len(jobs))
    barrier = threading.Barrier(workers)
    per_worker = [jobs[w::workers] for w in range(workers)]
    results = []
    lock = threading.Lock()

    def worker(batch):
        barrier.wait()  # tat ca luong bat dau cung luc
        local = []
        for tk, payload, gate in batch:
            c, ms, o = call("POST", "/checkin", {"qrPayload": payload, "gateId": gate})
            local.append((c, ms, tk))
        with lock:
            results.extend(local)

    cw_start = dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)
    t0 = time.time()
    threads = [threading.Thread(target=worker, args=(b,)) for b in per_worker]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    elapsed = time.time() - t0
    print(f"[{now()}] Buoc 4. Gui {len(results)} check-in ({workers} luong bat dau cung luc) trong "
          f"{elapsed:.1f} giay ({len(results)/elapsed:.0f} request/giay)")
    codes = summary("Check-in", results)

    # ---------- 5. Chung minh khong check-in trung ----------
    ok_per_ticket = {}
    for c, _, tk in results:
        if c == 200:
            ok_per_ticket[tk] = ok_per_ticket.get(tk, 0) + 1
    double = sum(1 for n in ok_per_ticket.values() if n > 1)
    checked_db = 0
    kwargs = {"IndexName": "eventId-index", "KeyConditionExpression": Key("eventId").eq(ev)}
    while True:
        page = tickets_table.query(**kwargs)
        checked_db += sum(1 for it in page["Items"] if it.get("status") == "CHECKED_IN")
        if "LastEvaluatedKey" not in page:
            break
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]
    code, _, st = call("GET", f"/stats?eventId={ev}", admin=True)
    counter = (st.get("counters") or {}).get("checkedInCount")
    print(f"[{now()}] Buoc 5. Doi chieu:")
    print(f"  Ve duoc check-in thanh cong: {len(ok_per_ticket)}/{len(qr)} | ve co hon 1 lan 200 (check-in trung): {double}")
    print(f"  DynamoDB: {checked_db} ve CHECKED_IN | GET /stats: checkedIn {st.get('checkedIn')}, bo dem checkedInCount {counter}")
    # Khong check-in trung: moi ve dung 1 lan 200, va DynamoDB, /stats, bo dem deu bang so ve.
    # Request bi tu choi vi gioi han (503/429) duoc bao rieng, khong tinh la check-in trung.
    no_double = double == 0 and codes.get(200, 0) == len(qr) == checked_db == counter
    rejected = sum(n for c, n in codes.items() if c not in (200, 409))

    # ---------- 6. CloudWatch ----------
    print(f"[{now()}] Cho 2 phut de CloudWatch cap nhat so lieu...")
    time.sleep(120)
    cw_end = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=1)

    def metric(name, stat, fn="eventqr-checkin"):
        args = dict(Namespace="AWS/Lambda", MetricName=name,
                    Dimensions=[{"Name": "FunctionName", "Value": fn}],
                    StartTime=cw_start, EndTime=cw_end, Period=60)
        if stat.startswith("p"):
            pts = cw.get_metric_statistics(ExtendedStatistics=[stat], **args)["Datapoints"]
            vals = [p["ExtendedStatistics"][stat] for p in pts]
        else:
            pts = cw.get_metric_statistics(Statistics=[stat], **args)["Datapoints"]
            vals = [p[stat] for p in pts]
        if not vals:
            return 0
        return sum(vals) if stat == "Sum" else max(vals)

    print("  CloudWatch ham eventqr-checkin trong luc test:")
    print(f"    Invocations {metric('Invocations','Sum'):.0f} | Errors {metric('Errors','Sum'):.0f} | "
          f"Throttles {metric('Throttles','Sum'):.0f} | ConcurrentExecutions lon nhat "
          f"{metric('ConcurrentExecutions','Maximum'):.0f} | Duration p99 {metric('Duration','p99'):.0f} ms, "
          f"lon nhat {metric('Duration','Maximum'):.0f} ms")
    print()
    print(f"== Ket qua: {codes.get(200,0)} lan 200 + {codes.get(409,0)} lan 409 + {rejected} lan bi tu choi vi gioi han "
        f"tren {len(results)} lan quet | check-in trung: {double} | khong check-in trung: {'DAT' if no_double else 'KHONG DAT'} ==")
finally:
    for s, pol in old_policy.items():
        sns.set_subscription_attributes(SubscriptionArn=s, AttributeName="FilterPolicy", AttributeValue=pol or "{}")
    print(f"[{now()}] Da mo lai email SNS")
