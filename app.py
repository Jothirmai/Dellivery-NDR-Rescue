from intelligence import credential
import json, os, logging, threading, statistics, hmac
from flask import session, Flask, request, abort, jsonify
from agent import *
from impact import economics
from tms import TMS, connect, digest
from copilot import suggest, translate_local

app = Flask(__name__)
public_demo = os.getenv("PUBLIC_DEMO") == "1" and not os.getenv("TMS_KEY")
app.secret_key = os.urandom(32)
app.config.update(SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=public_demo)


def desk_scope():
    if public_demo:
        return session["desk"]
    return tenant


app.config["MAX_CONTENT_LENGTH"] = 16000
logging.getLogger("werkzeug").disabled = True
live = TMS(os.environ["TMS_KEY"]) if os.getenv("TMS_KEY") else None
tenant = live.tenant if live else "demo"
sessions = {}
locks = [threading.RLock() for _ in range(127)]


def lock(k):
    return locks[hash(k) % len(locks)]


def recipient(c):
    return digest(c["shipment"]["customer"].get("phone") or c["shipment"]["awb"])


def persist(c):
    with connect() as db:
        db.execute(
            "update cases set state=? where id=?",
            (json.dumps(c, ensure_ascii=False), c["id"]),
        )
        if c["status"] == "Muted":
            db.execute(
                "insert or ignore into muted values(?,?)", (c["tenant"], recipient(c))
            )


def load(cid, scope):
    with connect() as db:
        row = db.execute(
            "select state from cases where id=? and tenant=?", (cid, scope)
        ).fetchone()
        if not row:
            abort(404)
        c = json.loads(row[0])
        if db.execute(
            "select 1 from muted where tenant=? and recipient=?", (scope, recipient(c))
        ).fetchone():
            c["status"] = "Muted"
            c["confirm"] = False
        return c


def start(s, scope):
    c = new(s)
    c["tenant"] = scope
    with connect() as db:
        if db.execute(
            "select 1 from muted where tenant=? and recipient=?", (scope, recipient(c))
        ).fetchone():
            c.update(status="Muted", events=[])
        db.execute(
            "insert or ignore into cases values(?,?,?,?)",
            (c["id"], scope, s["awb"], json.dumps(c, ensure_ascii=False)),
        )
        return db.execute(
            "select id from cases where tenant=? and awb=?", (scope, s["awb"])
        ).fetchone()[0]


def seed(scope="demo"):
    for i, (reason, brand, lang, msg) in enumerate(
        [
            (
                "CUSTOMER_NOT_REACHABLE",
                "Wakefit",
                "en",
                "Nobody called me. Can I speak to someone?",
            ),
            ("COD_NOT_READY", "boAt", "en", "I already paid online."),
            ("ADDRESS_ISSUE", "Myntra", "hi", "पता गलत है।"),
            ("CUSTOMER_REFUSED", "Nykaa", "en", "I never ordered this."),
            ("FUTURE_DELIVERY_REQUESTED", "Bewakoof", "ta", "நாளை மாலை"),
            (
                "CUSTOMER_NOT_REACHABLE",
                "Urban Ladder",
                "hinglish",
                "Kal shaam bhej dena",
            ),
            ("ADDRESS_ISSUE", "Mamaearth", "en", "Near Apollo Pharmacy"),
            ("COD_NOT_READY", "Noise", "en", "Pay online"),
            ("CUSTOMER_REFUSED", "Lenskart", "en", "Return it"),
            ("FUTURE_DELIVERY_REQUESTED", "Wakefit", "en", ""),
            ("ADDRESS_ISSUE", "boAt", "ta", ""),
            ("CUSTOMER_NOT_REACHABLE", "Myntra", "en", ""),
        ]
    ):
        s = dict(
            awb=f"DLV204{8124+i}",
            brand=brand,
            reason_code=reason,
            courier_remark=reason.replace("_", " ").capitalize(),
            attempt_no=i % 2 + 1,
            payment_mode="COD",
            cod_amount=499 + i * 100,
            customer=dict(preferred_language=lang),
            address=dict(line1="24, Park Road", city="Chennai", pincode="600020"),
        )
        c = load(start(s, scope), scope)
        if len(c["events"]) != 2 or not msg or c.get("seeded"):
            continue
        c["seeded"] = True
        c["seeding"] = True
        if i == 0:
            respond(c, "Nobody called me")
            respond(c, "Human support please")
        else:
            respond(c, msg)
        if i in [5, 7, 8]:
            respond(c, "confirm")
        c.pop("seeding", None)
        persist(c)


@app.post("/api/demo")
def fresh_case():
    if live:
        abort(404)
    variants = {
        "late": "CUSTOMER_NOT_REACHABLE",
        "addr": "ADDRESS_ISSUE",
        "cod": "COD_NOT_READY",
        "want": "CUSTOMER_REFUSED",
        "future": "FUTURE_DELIVERY_REQUESTED",
    }
    choice = body().get("journey")
    if choice not in variants:
        abort(400)
    shipment = dict(
        awb="DLV" + str(uuid.uuid4().int)[:11],
        brand="Bewakoof",
        reason_code=variants[choice],
        courier_remark=variants[choice].replace("_", " ").capitalize(),
        attempt_no=1,
        payment_mode="COD",
        cod_amount=1299,
        customer=dict(preferred_language="en"),
        address=dict(line1="302, Green Heights", city="Bengaluru", pincode="560038"),
    )
    return jsonify(id=start(shipment, desk_scope()))


@app.before_request
def guard():
    if request.path == "/healthz":
        return
    if request.path.startswith("/api/eval/"):
        if os.getenv("ENABLE_EVAL") != "1":
            abort(404)
    elif public_demo:
        if "desk" not in session and (
            request.path == "/" or request.path.startswith("/api/")
        ):
            session["desk"] = "visitor-" + uuid.uuid4().hex
            seed(session["desk"])
    elif os.getenv("OPS_PASSWORD"):
        if not request.authorization or not hmac.compare_digest(
            request.authorization.password or "", os.environ["OPS_PASSWORD"]
        ):
            return "Sign in", 401, {"WWW-Authenticate": 'Basic realm="Pilot"'}
    if request.method == "POST" and not request.is_json:
        abort(415)


@app.errorhandler(Uncertain)
@app.errorhandler(Rejected)
def unavailable(e):
    return {"error": "Transport service unavailable"}, 503


@app.get("/")
def index():
    return app.send_static_file("index.html")


def body():
    d = request.get_json()
    if not isinstance(d, dict):
        abort(400)
    return d


def validtext(d):
    x = d.get("text")
    if not isinstance(x, str) or not 0 < len(x.strip()) <= 1600:
        abort(400)
    return x


@app.post("/api/eval/conversations")
def create():
    d = body()
    key = d.get("tms_api_key")
    awb = d.get("awb")
    if (
        not isinstance(key, str)
        or not re.fullmatch(r"[!-~]{1,512}", key)
        or not isinstance(awb, str)
        or not re.fullmatch("[a-zA-Z0-9_-]{1,80}", awb)
    ):
        abort(400)
    t = TMS(key)
    scope = "eval-" + t.tenant
    s = t.find(awb)
    if not s:
        abort(404)
    current = t.shipment(awb)
    if current.get("opted_out"):
        with connect() as db:
            db.execute(
                "insert or ignore into muted values(?,?)",
                (scope, recipient({"shipment": s})),
            )
    cid = start(s, scope)
    sessions[cid] = t
    c = load(cid, scope)
    return replies(c, len(c["events"]) if c["status"] == "Muted" else 0)


def replies(c, n):
    return jsonify(
        conversation_id=c["id"],
        messages=[
            dict(text=e["text"]) for e in c["events"][n:] if e["role"] == "agent"
        ],
    )


@app.post("/api/eval/conversations/<cid>/messages")
def send(cid):
    t = sessions.get(cid)
    if not t:
        abort(404)
    with lock(cid):
        c = load(cid, "eval-" + t.tenant)
        n = len(c["events"])
        if c["status"] == "Submitting":
            return {"error": "Reconciliation required"}, 409
        respond(c, validtext(body()), t, lambda: persist(c))
        persist(c)
        return replies(c, n)


def public(c):
    s = c["shipment"]
    priority = (
        0
        if c["issue"].startswith(("Payment", "Update"))
        else (
            1
            if c["status"] in ("Review", "Human")
            else 2 if c.get("dispute") else 3 if c["status"] == "Open" else 4
        )
    )
    if c["status"] not in ("Open", "Human", "Review"):
        priority = 4
    return dict(
        rev=c["rev"],
        id=c["id"],
        awb=s["awb"],
        brand=s["brand"],
        reason=s["reason_code"],
        amount=s["cod_amount"],
        lang=c["lang"],
        status=c["status"],
        issue=c["issue"],
        owner=c["owner"],
        last=c["last"],
        priority=priority,
        outcome=c["outcome"],
        dispute=c.get("dispute", False),
    )


@app.get("/healthz")
def health():
    with connect() as db:
        db.execute("select 1 from cases limit 1")
    return {
        "ok": True,
        "evaluation": os.getenv("ENABLE_EVAL") == "1",
        "gemini_configured": bool(credential()),
    }


@app.post("/api/impact")
def impact():
    d = body()
    try:
        return economics(d.get("spend"), d.get("rescues"))
    except ValueError:
        abort(400)


@app.after_request
def privacy(response):
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/api/cases")
def cases():
    with connect() as db:
        rows = [
            json.loads(r[0])
            for r in db.execute(
                "select state from cases where tenant=?", (desk_scope(),)
            )
        ]
    resolved = [c for c in rows if c["status"] == "Resolved" and c.get("finished")]
    return jsonify(
        rows=sorted(map(public, rows), key=lambda c: (c["priority"], c["last"])),
        live=bool(live),
        gemini=bool(credential()),
        dates=dates(today()),
        today=today().isoformat(),
        median=round(
            statistics.median([c["finished"] - c["created"] for c in resolved] or [0])
        ),
    )


@app.route("/api/cases/<cid>", methods=["GET", "POST"])
def detail(cid):
    with lock(cid):
        c = load(cid, desk_scope())
        if c.get("voice"):
            old = len(c["events"])
            voice_tick(c, time.time())
            if len(c["events"]) != old:
                persist(c)
        if request.method == "POST":
            d = body()
            op = d.get("op")
            user = d.get("user", "Aisha")
            if user not in ("Aisha", "Kavya", "Rohit", "Fatima"):
                abort(400)
            if c["status"] == "Muted":
                abort(409)
            if op == "voice":
                if d.get("rev") != c["rev"] or not voice_action(
                    c, d.get("text"), time.time(), live, lambda: persist(c)
                ):
                    abort(409)
            elif op == "address":
                if d.get("rev") != c["rev"] or c["status"] != "Open":
                    abort(409)
                fields = d.get("fields", {})
                if not isinstance(fields, dict):
                    abort(400)
                address = {}
                for field in ("line1", "landmark", "pincode"):
                    value = fields.get(field)
                    if not isinstance(value, str) or not 0 < len(value.strip()) <= 140:
                        abort(400)
                    address[field] = value.strip()
                address["city"] = c["shipment"]["address"]["city"]
                c.update(confirm=False, last=time.time())
                c["plan"].pop("rto", None)
                c["plan"]["address"] = address
                event(c, "customer", ", ".join(address.values()))
                review(c, live, today())
            elif op == "customer":
                x = validtext(d)
                if c["status"] == "Submitting" or (
                    d.get("rev") != c["rev"] and not x.lower().startswith("stop")
                ):
                    abort(409)
                respond(c, x, live, lambda: persist(c))
            elif op == "claim" and c["status"] in ["Open", "Review"] and not c["owner"]:
                c.update(owner=user, status="Human", confirm=False)
                event(c, "system", user + " took over · automation paused")
            elif (
                op == "assign"
                and user == "Fatima"
                and c["status"] in ("Human", "Review")
            ):
                target = d.get("text")
                if (
                    target not in ("Aisha", "Kavya", "Rohit", "Fatima")
                    or d.get("rev") != c["rev"]
                ):
                    abort(409)
                event(
                    c,
                    "system",
                    f'Fatima assigned {target} · previous owner {c["owner"] or "Unassigned"}',
                )
                c.update(status="Human", owner=target, confirm=False)
            elif op == "note" and c["owner"] == user and c["status"] == "Human":
                event(c, "system", user + " · " + validtext(d))
            elif c["owner"] == user and c["status"] == "Human":
                if (
                    op == "resume"
                    and not c["jobs"]
                    and not c["issue"].startswith("Payment")
                ):
                    c.update(
                        owner="", status="Open", tries=0, issue="", last=time.time()
                    )
                    event(c, "system", user + " resumed automation")
                    if c["plan"]:
                        review(c, live, today())
                elif op == "resolve" and not any(not j["done"] for j in c["jobs"]):
                    c.update(status="Closed", owner="", confirm=False, issue="")
                    event(
                        c, "system", user + " closed support case · no shipment change"
                    )
                elif op == "reply":
                    message = validtext(d)
                    if re.search(
                        r"refund|discount|free delivery|రిఫండ్|డిస్కౌంట్|రాయితీ|రీఫండ్|रिफंड|रिफ़ंड|छूट|தள்ளுபடி|பணத்தை திரும்ப",
                        message,
                        re.I,
                    ):
                        abort(422)
                    event(c, "operator", message)
                else:
                    abort(409)
            else:
                abort(409)
            voice_tick(c, time.time())
            if op != "customer":
                c["rev"] += 1
            persist(c)
        s = c["shipment"]
        return jsonify(
            **public(c),
            voice=c.get("voice") if voice_ready(c) else None,
            can_voice=voice_ready(c) and not c.get("voice"),
            events=c["events"],
            address=s["address"],
            payment=s.get("payment_mode", "COD"),
            attempt=s["attempt_no"],
            confirm=c["confirm"],
            plan=c["plan"],
            opening=c["opening"],
            can_resume=not c["jobs"] and not c["issue"].startswith("Payment"),
            can_close=all(j["done"] for j in c["jobs"]),
            copilot=suggest(c),
            summary=summary(c),
        )


@app.post("/api/translate/<cid>")
def translate(cid):
    c = load(cid, desk_scope())
    d = body()
    if d.get("incoming"):
        text = next(
            (e["text"] for e in reversed(c["events"]) if e["role"] == "customer"), ""
        )
        pair = (c["lang"], "en")
    else:
        text = validtext(d)
        pair = ("en", c["lang"])
    try:
        return jsonify(text=translate_local(text, *pair))
    except LookupError:
        return jsonify(
            text="Offline language pack unavailable. Use translated replies or a language specialist.",
            unavailable=True,
        )


def worker():
    while True:
        try:
            with connect() as db:
                ids = db.execute(
                    "select id,tenant from cases where json_extract(state,'$.status') in ('Open','Submitting')"
                ).fetchall()
            for cid, scope in ids:
                with lock(cid):
                    c = load(cid, scope)
                    n = len(c["events"])
                    if c["status"] == "Submitting":
                        c.update(status="Review", issue="Update unverified")
                        event(
                            c,
                            "system",
                            "Interrupted action · check TMS before proceeding",
                        )
                    else:
                        tick(c, time.time())
                        voice_tick(c, time.time())
                    if len(c["events"]) != n:
                        persist(c)
        except Exception:
            logging.warning("Worker cycle interrupted")
        time.sleep(15)


def poll():
    while True:
        try:
            for page in live.feed():
                for s in page:
                    start(s, tenant)
        except Exception:
            logging.warning("Feed unavailable, retrying")
        time.sleep(90)


if __name__ == "__main__":
    if live:
        if not os.getenv("OPS_PASSWORD"):
            raise SystemExit("Set OPS_PASSWORD for sandbox access")
        threading.Thread(target=poll, daemon=True).start()
    elif not public_demo:
        seed()
    threading.Thread(target=worker, daemon=True).start()
    from waitress import serve

    serve(
        app,
        threads=12,
        max_request_body_size=16384,
        expose_tracebacks=False,
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", 8000)),
    )
