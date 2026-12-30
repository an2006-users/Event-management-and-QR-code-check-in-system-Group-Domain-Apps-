"""Lambda stats: GET /stats?eventId=..."""
from boto3.dynamodb.conditions import Attr, Key
from eventqr_common import admin_denied, events_table, resp, tickets_table


def count_tickets(event_id, status=None):
    #Dem ve cua mot su kien qua GSI eventId-index (co phan trang).
    kwargs = {"IndexName": "eventId-index", "KeyConditionExpression": Key("eventId").eq(event_id), "Select": "COUNT"}
    if status:
        kwargs["FilterExpression"] = Attr("status").eq(status) # Lọc riêng các vé có status = CHECKED_IN
    total = 0
    while True:
        page = tickets_table.query(**kwargs)
        total += page["Count"]
        if "LastEvaluatedKey" not in page:
            return total
        kwargs["ExclusiveStartKey"] = page["LastEvaluatedKey"]


def lambda_handler(event, context):
    # Thong ke chi danh cho ban to chuc
    denied = admin_denied(event)
    if denied:
        return denied
    event_id = (event.get("queryStringParameters") or {}).get("eventId")
    if not event_id:
        return resp(400, {"error": "Thieu eventId"})
    ev = events_table.get_item(Key={"eventId": event_id}).get("Item")
    if not ev:
        return resp(404, {"error": "Khong co su kien"})

    registered = count_tickets(event_id)
    checked_in = count_tickets(event_id, "CHECKED_IN")
    return resp(200, {
        "eventId": event_id,
        "name": ev["name"],
        "capacity": int(ev["capacity"]),
        "registered": registered,
        "checkedIn": checked_in,
        "checkInRate": round(checked_in / registered, 3) if registered else 0,
        "counters": {"registeredCount": int(ev["registeredCount"]), "checkedInCount": int(ev["checkedInCount"])},
    })
