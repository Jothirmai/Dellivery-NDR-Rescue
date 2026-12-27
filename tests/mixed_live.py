"""Exercise synthetic conversations without sending any personal data."""
import os
from datetime import timedelta, datetime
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
        # Requests does not make Chromium's secure-cookie exception for
        # localhost. Limit the exception to this disposable local test jar.
        if base == "http://localhost:8000":
            for cookie in session.cookies:
                if cookie.name == "session":
                    cookie.secure = False
        response = session.get(url, timeout=45)
        response.raise_for_status()
        state = response.json()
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


# Safety tests run only in isolated synthetic desks, never on real shipments.
for followup, expected in [
    ("don't send it back", "keep"),
    ("ரத்து செய்ய வேண்டாம்", "keep"),
    ("inka msgs pampoddu", "mute"),
    ("ab aur messages nahi chahiye", "mute"),
    ("online payment vaddu COD kavali", "cash"),
    ("online payment nahi chahiye", "cash"),
]:
    with requests.Session() as session:
        r = session.post(base + "/api/demo", json={"journey": "late"}, timeout=90)
        r.raise_for_status()
        if base == "http://localhost:8000":
            for cookie in session.cookies:
                if cookie.name == "session":
                    cookie.secure = False
        url = base + "/api/cases/" + r.json()["id"]
        state = session.get(url, timeout=45).json()
        start = "return shipment" if expected == "keep" else day + " morning pay online"
        for message in [start, followup, "yes"]:
            r = session.post(url, json={"op":"customer", "text":message, "rev":state["rev"]}, timeout=45)
            r.raise_for_status()
            state = r.json()
            if message == start:
                assert state["confirm"]
            elif expected == "mute":
                assert state["status"] == "Muted"
                break
        if expected == "keep":
            assert not state["plan"].get("rto") and state["status"] != "Resolved"
        if expected == "cash":
            assert state["outcome"] == "reattempt" and not state["plan"].get("prepaid")
print("Six mixed-language safety checks passed")
