"""Run with PYTHONPATH=. BASE=https://your-service python tests/submission.py.
Creates a disposable tenant and writes synthetic changes to the sandbox.
"""

import os
from datetime import timedelta
import requests
from agent import today
from tms import TMS

base = os.environ["BASE"].rstrip("/")
assert base.startswith(("https://", "http://localhost:", "http://127.0.0.1:"))


def post(path, **body):
    r = requests.post(base + path, json=body, timeout=135, allow_redirects=False)
    assert r.status_code == 200, (path.split("/")[2], r.status_code)
    return r.json()


health = requests.get(base + "/healthz", timeout=135).json()
assert health["ok"] and health["evaluation"]
path = "/api/eval/conversations"
tenant = requests.post(
    "https://d2fx6o52qv8n2b.cloudfront.net/v1/sandbox/tenants", json={}, timeout=30
)
tenant.raise_for_status()
key = tenant.json()["api_key"]
t = TMS(key)
rows = next(t.feed())
offset = 2 if today().weekday() == 5 else 1
day = today() + timedelta(days=offset)
cases = [
    (
        "CUSTOMER_NOT_REACHABLE",
        ["परसों" if offset == 2 else "कल", "शाम", "हाँ जी"],
        lambda s: s.get("next_attempt") == dict(date=str(day), slot="evening"),
    ),
    (
        "COD_NOT_READY",
        ["Pay online", "Confirm changes"],
        lambda s: s["payment_mode"] in ("PREPAID_PENDING", "PREPAID"),
    ),
    (
        "CUSTOMER_REFUSED",
        ["Return it", "Confirm changes"],
        lambda s: s["status"] == "RTO_CONFIRMED",
    ),
    (
        "ADDRESS_ISSUE",
        [
            "Flat 302, Shanti Apartments, Sector 21, near SBI ATM, pincode 123456",
            "560038",
            "Confirm changes",
        ],
        lambda s: s["address"]["pincode"] == "560038"
        and "302" in s["address"]["line1"],
    ),
    ("FUTURE_DELIVERY_REQUESTED", ["STOP"], lambda s: s.get("opted_out")),
]
for reason, texts, check in cases:
    awb = next(x["awb"] for x in rows if x["reason_code"] == reason)
    start = post(path, awb=awb, tms_api_key=key)
    assert start["messages"][0]["text"]
    target = path + "/" + start["conversation_id"] + "/messages"
    for text in texts:
        assert post(target, text=text)["messages"][0]["text"]
    before = t.shipment(awb)
    assert check(before), reason
    assert post(target, text=texts[-1])["messages"] == []
    assert t.shipment(awb)["timeline"] == before["timeline"]
    print(reason, "verified with duplicate suppression", flush=True)
