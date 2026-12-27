"""Exercise synthetic conversations without sending any personal data."""
import os
from datetime import date, timedelta, datetime
from zoneinfo import ZoneInfo

import requests

base = os.environ["BASE"].rstrip("/")
today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
offset = 2 if today.weekday() == 5 else 1
day = (today + timedelta(days=offset)).isoformat()
samples = [
    ("రేపు" if offset == 1 else "ఎల్లుండి", "సాయంత్రం", "అవును", "te"),
    ("repu" if offset == 1 else "ellundi", "evng", "avunu", "tenglish"),
    ("kl" if offset == 1 else "parso", "shaam", "haan ji", "hinglish"),
    ("naalaikku" if offset == 1 else "naalai marunaal", "maalai", "aama", "ta"),
]
for first, slot, approval, lang in samples:
    with requests.Session() as session:
        r = session.post(base + "/api/demo", json={"journey": "late"}, timeout=90)
        r.raise_for_status()
        url = base + "/api/cases/" + r.json()["id"]
        state = session.get(url, timeout=45).json()
        for step, message in enumerate([first, slot, approval]):
            r = session.post(url, json={"op":"customer", "text":message, "rev":state["rev"]}, timeout=45)
            r.raise_for_status()
            state = r.json()
            assert state["lang"] == lang, (lang, step)
            if step == 0:
                assert state["plan"]["date"] == day and not state["confirm"]
            elif step == 1:
                assert state["plan"]["slot"] == "evening" and state["confirm"]
            else:
                assert state["outcome"] == "reattempt"
        print(lang, "passed")
