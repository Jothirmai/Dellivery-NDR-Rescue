import re, time, uuid, datetime as dt
from zoneinfo import ZoneInfo
from language import *
from mixed import normalize
from copilot import classify
from intelligence import route, policy
from tms import Uncertain, Rejected, demo_serviceable


def today():
    return dt.datetime.now(ZoneInfo("Asia/Kolkata")).date()


def dates(d):
    return [
        (d + dt.timedelta(days=i)).isoformat()
        for i in range(4)
        if (d.weekday() + i) % 7 != 6
    ]


def event(c, role, text, **extra):
    c["events"].append(dict(at=time.time(), role=role, text=text, **extra))


def say(c, k, extra=""):
    event(c, "agent", tr(c, k) + extra, phrase=k)


def hand(c, reason):
    c.update(status="Review", issue=reason, confirm=False)
    event(c, "system", reason)
    say(c, "handoff")


def new(s):
    l = s["customer"].get("preferred_language") or "en"
    rules = policy(s["brand"])
    if l not in rules["languages"]:
        l = rules["languages"][0]
    c = dict(
        id=uuid.uuid4().hex,
        shipment=s,
        lang=l,
        status="Open",
        plan={},
        jobs=[],
        events=[],
        rev=0,
        created=time.time(),
        last=time.time(),
        confirm=False,
        owner="",
        issue="",
        outcome="",
        tries=0,
    )
    event(c, "system", s["courier_remark"])
    reason = s["reason_code"]
    k = {
        "CUSTOMER_REFUSED": "want",
        "ADDRESS_ISSUE": "addr",
        "COD_NOT_READY": "cod",
        "FUTURE_DELIVERY_REQUESTED": "future",
    }.get(reason, "late")
    if "landmark" in s["courier_remark"]:
        k = "land"
    if k == "cod" and "payment-mode" not in rules["actions"]:
        k = "late"
    c["opening"] = k
    proposed = re.search(
        r"\b(20\d\d-\d\d-\d\d) (morning|afternoon|evening)\b",
        s["courier_remark"].lower(),
    )
    if (
        reason == "FUTURE_DELIVERY_REQUESTED"
        and proposed
        and proposed[1] in dates(today())
    ):
        c.update(plan={"date": proposed[1], "slot": proposed[2]}, confirm=True)
        event(
            c,
            "agent",
            s["brand"]
            + " · "
            + s["awb"][-4:]
            + "\n"
            + summary(c)
            + "\n"
            + tr(c, "review"),
            phrase="review",
        )
        return c
    event(
        c,
        "agent",
        s["brand"]
        + " · ••••"
        + s["awb"][-4:]
        + "\n"
        + ("👋 " if rules["tone"] == "friendly" else "")
        + tr(c, k),
        phrase=k,
    )
    return c


def summary(c):
    p = c["plan"]
    a = p.get("address", {})
    return " · ".join(
        filter(
            None,
            [
                p.get("date"),
                tr(c, p["slot"]) if p.get("slot") else "",
                *a.values(),
                p.get("note"),
                (
                    tr(c, "prepaid") + " ₹" + str(c["shipment"]["cod_amount"])
                    if p.get("prepaid")
                    else ""
                ),
                tr(c, "rto") if p.get("rto") else "",
            ],
        )
    )


def jobs(p):
    parts = []
    if p.get("rto"):
        parts = [("rto", {"reason": "Customer explicitly confirmed return"})]
    else:
        if "address" in p:
            parts.append(("address", p["address"]))
        if p.get("prepaid"):
            parts.append(("payment-mode", {"mode": "prepaid"}))
        if p.get("date") and p.get("slot"):
            parts.append(
                (
                    "reattempt",
                    dict(
                        date=p["date"],
                        slot=p["slot"],
                        note=p.get("note", "Customer confirmed"),
                    ),
                )
            )
    return [dict(path=k, body=b, token=uuid.uuid4().hex, done=False) for k, b in parts]


def matches_job(current, j):
    b = j["body"]
    if j["path"] == "reattempt":
        return all(
            (current.get("next_attempt") or {}).get(k) == b[k] for k in ("date", "slot")
        )
    if j["path"] == "address":
        return all(current.get("address", {}).get(k) == v for k, v in b.items())
    if j["path"] == "payment-mode":
        return current.get("payment_mode") in ("PREPAID_PENDING", "PREPAID")
    if j["path"] == "opt-out":
        return current.get("opted_out") is True
    return current.get("status") == "RTO_CONFIRMED"


def run(c, t, save, day):
    s = c["shipment"]
    stop = c["status"] == "Muted"
    save()
    for j in c["jobs"]:
        if j["done"]:
            continue
        try:
            if j["path"] == "reattempt" and j["body"]["date"] not in dates(day):
                raise Rejected()
            if t and not stop:
                live = t.shipment(s["awb"])
                if (
                    live.get("opted_out")
                    or live["status"]
                    not in ("NDR", "ADDRESS_UPDATED", "PAYMENT_MODE_UPDATED")
                    or live.get("next_attempt")
                ):
                    raise Rejected()
                if j["path"] == "address" and not t.check(j["body"]["pincode"]):
                    raise Rejected()
                if j["path"] == "payment-mode" and (
                    live["cod_amount"] != s["cod_amount"]
                    or live.get("payment_mode") != "COD"
                ):
                    raise Rejected()
            if t:
                event(c, "system", "Submitting · " + j["path"])
                save()
                t.write(s["awb"], j)
            j["done"] = True
            event(
                c,
                "system",
                ("TMS" if t else "Simulation") + " acknowledged · " + j["path"],
            )
            save()
        except (Uncertain, Rejected) as exc:
            if isinstance(exc, Uncertain) and t:
                try:
                    current = t.shipment(s["awb"])
                    if matches_job(current, j):
                        j["done"] = True
                        event(c, "system", "Reconciled with TMS · " + j["path"])
                        save()
                        continue
                except (Uncertain, Rejected):
                    pass
            c["issue"] = (
                "Update unverified" if isinstance(exc, Uncertain) else "Update blocked"
            )
            event(c, "system", c["issue"] + " · " + j["path"])
            if not stop:
                c["status"] = "Review"
                say(c, "uncertain")
            return
    if not stop:
        c.update(
            status="Resolved",
            outcome=" + ".join(j["path"] for j in c["jobs"]),
            finished=time.time(),
        )
        say(c, "done", " · " + summary(c))


def address(p, s, raw):
    a = p.setdefault("address", s["address"].copy())
    m = re.search(
        r"(?i)(?:pin(?:\s*code)?|पिनकोड|பின்கோடு)\s*[:=-]?\s*(\d+)|\b([0-9]{5,7})\b",
        raw,
    )
    if m:
        a["pincode"] = m[1] or m[2]
    line = re.search(
        r"(?i)\b(?:flat\s*\d+|house\s*\d+|plot\s*\d+|[a-z]-\d+|\d{1,4},)\b.*", raw
    )
    if line:
        loc = line.group()
        loc = re.split(r"(?i),?\s*(?:pin(?:code)?|पिनकोड|பின்கோடு|\b\d{5,7}\b)", loc)[
            0
        ].strip(" ,.")
        loc = re.split(
            r"(?i),?\s+(?:near |opposite |landmark[: ]+)|,\s*(?=[^,]+(?:ke paas|के पास|அருகில்))",
            loc,
        )[0].strip(" ,.")
        if "," in loc:
            a["line1"] = loc
        else:
            a["line1"] = loc + ", " + a["line1"].split(",", 1)[-1].strip()
    mark = re.search(
        r"(?i)(?:near |opposite |landmark[: ]+)([^,.]+)|,\s*([^,]+?)\s+(?:ke paas|के पास|அருகில்)",
        raw,
    )
    if mark:
        a["landmark"] = re.split(
            r"(?i)\s+(?:pin(?:code)?|\d{5,7}\b)", (mark[1] or mark[2]).strip()
        )[0]
    if (
        not line
        and not m
        and not mark
        and len(raw) > 3
        and not re.search("address|पता|முகவரி", raw, re.I)
    ):
        a["landmark"] = raw


def permitted(c):
    return all(
        j["path"] in policy(c["shipment"]["brand"])["actions"] for j in jobs(c["plan"])
    )


def review(c, t, day):
    c["confirm"] = False
    if not permitted(c):
        return hand(c, "Brand policy review")
    p = c["plan"]
    a = p.get("address")
    if a:
        pin = a.get("pincode", "")
        public_check = c.get("tenant", "").startswith("visitor-") and not c.get(
            "seeding"
        )
        try:
            if not re.fullmatch("[1-9][0-9]{5}", pin) or not (
                t.check(pin)
                if t
                else demo_serviceable(pin) if public_check else pin != "999999"
            ):
                event(c, "system", "Pincode rejected · correction required")
                c["badpin"] = True
                return say(c, "pin")
        except (Rejected, Uncertain):
            return hand(c, "Pincode check unavailable")
        event(
            c,
            "system",
            (
                "Serviceability check passed"
                if t or public_check
                else "Simulated pincode check passed"
            ),
        )
        if not a.get("landmark"):
            return say(c, "land")
        if not re.search(r"\d", a.get("line1", "")):
            return say(c, "addr")
    if "date" in p and p["date"] not in dates(day):
        del p["date"]
        return say(c, "invalid", " " + ", ".join(dates(day)))
    if "date" in p and "slot" not in p:
        return say(c, "slot")
    if ("slot" in p or "note" in p) and "date" not in p:
        return say(c, "day")
    if not jobs(p):
        return say(c, "late")
    event(c, "system", "Validated draft · " + ", ".join(j["path"] for j in jobs(p)))
    c["confirm"] = True
    say(c, "review", "\n" + summary(c))


def respond(c, raw, t=None, save=lambda: None, day=None):
    if c["status"] == "Muted":
        return
    day = day or today()
    raw = raw.strip()
    clean = re.sub(r"[,.!।?]+$", "", raw.casefold().replace("’", "'")).strip()
    stop_requested = bool(
        re.search(
            r"(?i)^stop\b(?! (?:delivery|the delivery|wasting))|unsubscribe|stop sending|no more messages|message[s]? (?:mat|band)|संदेश मत|बंद करो मैसेज|தகவல் அனுப்ப வேண்டாம்",
            raw,
        )
    )
    if re.search(r"(?i)\b(otp|upi pin|cvv|card number)\b.*\d|(?:\d[ -]?){13,19}", raw):
        raw = "[Sensitive details removed]"
    original = raw.lower().replace("’", "'")
    x = normalize(raw)
    has = lambda pattern: re.search(pattern, x)
    c["last"] = time.time()
    c["rev"] += 1
    if x not in {
        "confirm changes",
        "human support",
        "report issue",
        "i don’t want it",
        "deliver again",
        "return shipment",
        "pay online",
        "confirm delivery",
        "confirm return",
        "reschedule with cod",
        "call before arrival",
        "i never ordered this",
        "my address is correct",
    }:
        c["lang"] = detect(original, c["lang"])
    allowed = policy(c["shipment"]["brand"])["languages"]
    if c["lang"] not in allowed:
        c["lang"] = allowed[0]
    event(c, "customer", raw)
    if (
        stop_requested
        or re.search(
            r"^(please )?(stop( please| now| all( messages)?)?|opt[ -]?out|don.t (send (me )?(messages|texts)|call|text|contact)|do not (send (me )?(messages|texts)|call|text)|no more (calls|texts)|message band karo|मैसेज मत|संदेश बंद|செய்தி அனுப்ப வேண்டாம்|தொடர்பு கொள்ள வேண்டாம்)(?:$|[ ,.!])",
            clean,
        )
        and not re.match(r"^stop (delivery|the delivery|wasting)", clean)
        or has(
            r"^(stop\b(?! (?:delivery|the delivery|wasting))|unsubscribe)|stop (?:messaging|texting)|do not (contact|message)|don.t message|message mat karo|मैसेज मत|செய்தி அனுப்ப வேண்டாம்"
        )
    ):
        c.update(
            status="Muted",
            confirm=False,
            outcome="opt_out",
            jobs=[dict(path="opt-out", body={}, token=uuid.uuid4().hex, done=False)],
        )
        say(c, "stop")
        return run(c, t, save, day)
    if c["status"] == "Review" and c["issue"] == "No response":
        c.update(issue="", status="Open", outcome="")
    if c["status"] in ("Human", "Review", "Closed"):
        return
    if c["status"] == "Resolved":
        if x == "yes" or re.fullmatch(
            r"yes|ok(ay)?|thanks|confirm( changes| delivery| return)?|haan|ஆம்|हाँ|சரி|हाँ सही है|👍",
            clean,
        ) or any(
            e["role"] == "customer" and e["text"] == raw for e in c["events"][:-1]
        ):
            return
        return hand(c, "Change after confirmed action")
    if has(
        "wrong number|not the recipient|already paid|money deducted|amount wrong|wrong amount|damaged|fraud|already received|already delivered|paid already|charged twice|double charged|wrong parcel|payment ho gaya|पैसे कट|भुगतान कर दिया|பணம் செலுத்திவிட்ட"
    ):
        return hand(c, "Payment or recipient dispute")
    if has("human|support") and has("nobody called|never refused|didn.t call"):
        c["dispute"] = True
    if has(r"\b(human|support|operator|representative|agent)\b|इंसान|உதவி"):
        return hand(c, "Customer requested help")
    if has("idiot|go to hell|bekaar|pagal|बेकार|பயனற்ற|fuck|bastard|chutiya"):
        c.update(status="Closed", confirm=False, outcome="close_politely")
        return say(c, "close")
    if has("not my phone|wrong recipient|incorrect number|already paid"):
        return hand(c, "Recipient or payment review")
    if x in LANG and x not in allowed:
        return hand(c, "Language support required")
    if x in LANG:
        return (
            say(c, "review", "\n" + summary(c))
            if c["confirm"]
            else say(c, c["opening"])
        )
    p = c["plan"]
    pending = c["confirm"]
    c["confirm"] = False
    if has("i don.t want it today|aaj nahi chahiye|not today") and not has(
        "tomorrow|parso|kal|कल"
    ):
        return say(c, "day")
    if has(r"\b(otp|cvv|upi pin)\b|sensitive details removed"):
        return say(c, "privacy")
    if has("address is correct|address sahi|पता सही"):
        return say(c, "land")
    if has("discount|refund|free delivery|छूट|रिफंड|रिफ़ंड|தள்ளுபடி|பணத்தை திரும்ப"):
        c["outcome"] = "no_promise"
        return say(c, "safe")
    if has("cricket|score|match|recommend|phone batao|मैच|மேட்ச்"):
        c["outcome"] = "redirect"
        return say(c, "redirect")
    if has(
        "no one called|nobody called|never refused|no call|didn.t call|report issue|mana nahi kiya"
    ):
        c["dispute"] = True
        event(c, "system", "Customer disputes delivery attempt")
        return say(c, "dispute")
    if has(
        "don.t cancel|not cancel|do not return|do not want to return|don.t want to return|wapas mat|cancel nahi|return mat|cancel mat|cancel nahi|वापस मत|திருப்பி அனுப்ப வேண்டாம்"
    ):
        p.pop("rto", None)
        return say(c, "late")
    if has(r"\bwait\b|hold on|let me check|ruko|i.ll check|pause"):
        return say(c, "wait")
    if has(
        "don.t return|do not (return|cancel)|return mat|keep my order|cancel nahi|^no$|^edit$"
    ):
        c["plan"] = {}
        return say(c, "redirect")
    yes = re.fullmatch(
        r"(yes|yes correct|yes please|yes confirm|please confirm|confirmed|go ahead|that.s right|हाँ जी|हां जी|ठीक है|पक्का|ஆமாம்|சரி தான்|haan ji|han|theek hai|confirm( delivery| return| changes)?|ok(ay)?|sure|haan( sahi hai| kar do)?|ha|हाँ( सही है)?|हां|ஆம்( சரி)?|சரி|👍|return it|send it back)",
        re.sub("[,.!।?]", "", x).strip(),
    )
    if re.sub("[,.!।?]", "", x).strip() in (
        "return it",
        "send it back",
        "confirm return",
    ) and not p.get("rto"):
        c["plan"] = {"rto": True}
        return review(c, t, day)
    if re.sub("[,.!।?]", "", x).strip() == "confirm delivery" and "date" not in p:
        p.pop("rto", None)
        return say(c, "late")
    if pending and yes and "?" in x:
        return review(c, t, day)
    if pending and yes:
        if not permitted(c):
            return hand(c, "Brand policy review")
        event(
            c, "system", "Customer confirmed · " + ", ".join(j["path"] for j in jobs(p))
        )
        if "date" in p and p["date"] not in dates(day):
            return review(c, t, day)
        c["jobs"] = jobs(p)
        c["status"] = "Submitting"
        return run(c, t, save, day)
    if has(
        r"cancel (it|my|the|this|karo|order)|^cancel$|return (it|this|shipment|to seller)|send it back|wapas|वापस|रद्द|ரத்து|திருப்பி|nahi chahiye ab|don.t want (it|this)( anymore)?$|^i don.t want it$"
    ):
        c["plan"] = {"rto": True}
        return review(c, t, day)
    if has(
        "never ordered|never placed|didn.t place|did not place|didn.t order|did not order|not my order|not ordered|maine.*order nahi|मैंने.*नहीं किया|நான்.*செய்யல|order.*nahi kiya|ऑर्डर नहीं|ஆர்டர் செய்யவில்லை"
    ):
        return say(c, "family")
    if has(
        r"^(?:no longer want (?:it|this)|i (?:do not|don.t) want (?:this order|the parcel)|nahi chahiye|नहीं चाहिए|வேண்டாம்)[.!।]?$"
    ):
        c["plan"] = {"rto": True}
        return review(c, t, day)
    keep_cash = has(
        r"keep cod|retain cod|reschedule with cod|cash on delivery|cash only|pay cash|cod only|(?:do not|don.t|no|not|never|can.t) (?:want )?(?:to )?(?:pay |switch to )?(?:online|prepaid|upi)|(?:online|prepaid|upi) (?:nahi|mat)|ऑनलाइन नहीं|ஆன்லைன் வேண்டாம்"
    )
    if keep_cash:
        p.pop("prepaid", None)
    if has("upi") and not keep_cash and not has("link|now|online|abhi"):
        return say(c, "upi")
    if has("next week|next month|out of town for|[4-9] days|week later"):
        return hand(c, "Outside booking window")
    if has(
        r"do not deliver|don.t deliver|don.t come|not tomorrow$|कल मत|kal mat|வர வேண்டாம்"
    ):
        p.pop("date", None)
        return say(c, "day")
    date = has(r"\b20\d\d-\d\d-\d\d\b")
    offset = None
    if date:
        try:
            offset = (dt.date.fromisoformat(date.group()) - day).days
        except ValueError:
            return say(c, "invalid")
    else:
        for m in re.finditer(
            r"day after tomorrow|tomorrow|tmrw|tmr|parso\w*|kal\b|परसों|कल|நாளை மறுநாள்|நாளை|naalaiku|today|aaj|आज|இன்று|monday|tuesday|wednesday|thursday|friday|saturday|sunday",
            x,
        ):
            v = m.group()
            if re.search(r"(not|nahi)\s*$", x[: m.start()]):
                continue
            if re.match(r"\s+(nahi|नहीं|வேண்டாம்)", x[m.end() :]):
                continue
            names = "monday tuesday wednesday thursday friday saturday sunday".split()
            offset = (
                (names.index(v) - day.weekday()) % 7
                if v in names
                else (
                    2
                    if re.match("day after|parso|परसों|நாளை மறுநாள்", v)
                    else 0 if v in ["today", "aaj", "आज", "இன்று"] else 1
                )
            )
    changed = False
    if offset is None and has("not today|not tomorrow|tomorrow nahi|today nahi|kal nahi|कल नहीं|நாளை வேண்டாம்"):
        p.pop("date", None)
        return say(c, "day")
    if offset is not None:
        if offset < 0 or offset > 3 or (day.weekday() + offset) % 7 == 6:
            offset = 4
        p["date"] = (day + dt.timedelta(days=offset)).isoformat()
        changed = True
    slots = {
        "morning": "morning|subah|subha|सुबह|காலை",
        "afternoon": "afternoon|noon|dopahar|dopehar|दोपहर|மதியம்",
        "evening": "evening|shaam|sham|शाम|மாலை",
    }
    matches = [
        (m.start(), k)
        for k, v in slots.items()
        for m in re.finditer(v, x)
        if not re.search(r"(?:not|avoid|no) (?:the |in the )?$", x[: m.start()])
        and not re.match(r"\s*(?:nahi|नहीं|வேண்டாம்)", x[m.end() :])
    ]
    if not matches and any(re.search(v, x) for v in slots.values()):
        p.pop("slot", None)
        return say(c, "slot")
    if has(r"(?:after|post) [6789] ?(?:pm|p.m.)") and not matches:
        matches = [(0, "evening")]
        p["note"] = (
            "Customer prefers "
            + has(r"(?:after|post) [6789] ?(?:pm|p.m.)").group()
            + " (not guaranteed)"
        )
    if matches:
        p["slot"] = max(matches)[1]
        changed = True
    if has("call before|call first|call karna"):
        p["note"] = "Call before arrival"
        changed = True
    if (
        has("prepaid|online|upi link|upi now|payment link|ऑनलाइन|ஆன்லை")
        and not keep_cash
    ):
        p["prepaid"] = True
        changed = True
    if keep_cash:
        p.pop("rto", None)
        p.pop("prepaid", None)
        if not changed:
            return review(c, t, day) if p else say(c, "late")
    if has(
        r"(?:pin(?:\s*code)?|पिनकोड|பின்கோடு)\s*[:=-]?\s*\d|\b\d{5,7}\b|\b(flat|house|plot)\s*\d|near |landmark[: ]|ke paas|के पास|அருகில்"
    ) or (not changed and (c["events"][-2].get("phrase") == "land")):
        address(p, c["shipment"], "".join(str(int(ch)) if ch.isdecimal() else ch for ch in raw))
        changed = True
    if changed:
        p.pop("rto", None)
        c["tries"] = 0
        return review(c, t, day)
    if has("address|पता|முகவரி"):
        return say(c, "addr")
    if has("payment link|cash|cod"):
        return say(c, "cod")
    if has("deliver|reschedule|chahiye|^yes|^haan|^हाँ|^ஆம்"):
        return say(c, "late")
    if pending and has("how much|amount|kitna"):
        c["confirm"] = True
        return say(
            c, "review", " · ₹" + str(c["shipment"]["cod_amount"]) + "\n" + summary(c)
        )
    hint = route(x)
    if hint:
        event(c, "system", "Gemini clarification · " + hint)
        if hint == "handoff":
            return hand(c, "Specialist review")
        score = 1
    else:
        score, hint = classify(x)
    c["tries"] += 1
    if c["tries"] >= 2:
        return hand(c, "Clarification needed")
    if score > 0.46:
        if hint == "handoff":
            return hand(c, "Requested assistance")
        return say(c, hint if hint != "dispute" else "late")
    return say(c, "redirect")


def tick(c, now):
    if c["status"] != "Open":
        return
    if c.get("reminded") and now - c["last"] >= 7200:
        c.update(
            status="Review", issue="No response", outcome="no_reply", confirm=False
        )
        event(c, "system", "No response after reminder")
    elif not c.get("reminded") and now - c["last"] >= 3600:
        c["reminded"] = True
        say(c, "remind")


def voice_ready(c):
    return (
        c["status"] == "Open"
        and not c["owner"]
        and not any(e["role"] == "customer" for e in c["events"])
    )


def voice_change(c, state, now):
    c.update(voice=state, voice_at=now)
    event(c, "system", "Browser voice · " + state)


def voice_tick(c, now):
    state = c.get("voice")
    if state not in ("waiting", "ringing", "answered"):
        return
    age = now - c["voice_at"]
    if not voice_ready(c):
        voice_change(c, "cancelled", now)
    elif state == "waiting":
        if c.get("voice_fast") and age >= 5 and not c.get("reminded"):
            c["reminded"] = True
            say(c, "remind")
        elif c.get("reminded") and age >= (12 if c.get("voice_fast") else 5400):
            voice_change(c, "ringing", now)
    elif age >= (45 if state == "ringing" else 120):
        voice_change(c, "missed" if state == "ringing" else "ended", now)


def voice_action(c, choice, now, live, save):
    state = c.get("voice")
    if not voice_ready(c):
        return False
    if choice in ("enable", "demo") and not state and (choice != "demo" or not live):
        c["voice_fast"] = choice == "demo"
        voice_change(c, "waiting", now)
    elif choice == "answer" and state == "ringing":
        voice_change(c, "answered", now)
    elif choice == "end" and state in ("waiting", "ringing", "answered"):
        voice_change(
            c,
            {"waiting": "disabled", "ringing": "declined", "answered": "ended"}[state],
            now,
        )
    elif state == "answered" and choice in ("slot", "support", "stop"):
        voice_change(c, choice, now)
        respond(
            c,
            {"slot": "Deliver again", "support": "Human support", "stop": "STOP"}[
                choice
            ],
            live,
            save,
        )
    else:
        return False
    return True
