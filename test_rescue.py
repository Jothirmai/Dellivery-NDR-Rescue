import datetime as dt
from unittest.mock import Mock
import requests, pytest
import agent, tms, app

DAY = dt.date(2026, 10, 14)


@pytest.fixture
def case():
    return agent.new(
        dict(
            awb="TEST1234",
            brand="Test",
            reason_code="CUSTOMER_NOT_REACHABLE",
            customer={},
            attempt_no=1,
            address=dict(line1="123, Test St", city="Test", pincode="560038"),
            cod_amount=125,
            courier_remark="",
        )
    )


def turn(c, x, t=None):
    agent.respond(c, x, t, day=DAY)


def test_correction(case):
    turn(case, "Tomorrow morning")
    turn(case, "Yes but evening")
    assert not case["jobs"] and case["plan"]["slot"] == "evening"
    turn(case, "Yes")
    turn(case, "Yes")
    assert len(case["jobs"]) == 1 and case["jobs"][0]["done"]


def test_sunday(case):
    turn(case, "Sunday evening")
    assert not case["confirm"]
    turn(case, "Friday")
    assert case["confirm"] and case["plan"] == dict(date="2026-10-16", slot="evening")


def test_mixed(case):
    turn(case, "Pay online, tomorrow evening, flat 302 near SBI ATM")
    turn(case, "yes")
    assert [j["path"] for j in case["jobs"]] == ["address", "payment-mode", "reattempt"]


def test_upi(case):
    turn(case, "UPI chalega?")
    assert not case["confirm"] and case["events"][-1]["phrase"] == "upi"


def test_negation(case):
    turn(case, "I want to return it")
    turn(case, "Don't return it")
    turn(case, "yes")
    assert not case["jobs"]


def test_wrong_number(case):
    turn(case, "Wrong number")
    assert case["status"] == "Review" and not case["jobs"]


def test_takeover_stop(case):
    case["status"] = "Human"
    turn(case, "Friday evening")
    assert case["events"][-1]["role"] == "customer"
    turn(case, "STOP")
    n = len(case["events"])
    turn(case, "yes")
    agent.tick(case, case["last"] + 8000)
    assert len(case["events"]) == n and case["jobs"][0]["path"] == "opt-out"


def test_reminder(case):
    for sec in [3600, 3601, 5000, 7200]:
        agent.tick(case, case["last"] + sec)
    assert (
        sum(e.get("phrase") == "remind" for e in case["events"]) == 1
        and case["status"] == "Review"
    )


def test_lost_response(case, monkeypatch):
    client = tms.TMS("fake")
    keys = []
    effects = set()

    def request(method, url, **kwargs):
        response = Mock(status_code=200)
        if method == "POST":
            k = kwargs["headers"]["Idempotency-Key"]
            keys.append(k)
            effects.add(k)
            if len(keys) == 1:
                raise requests.Timeout()
        response.json.return_value = {"status": "NDR"}
        return response

    monkeypatch.setattr(tms.requests, "request", request)
    monkeypatch.setattr(tms, "throttle", lambda tenant: None)
    monkeypatch.setattr(tms.time, "sleep", lambda _: None)
    turn(case, "Tomorrow evening", client)
    turn(case, "yes", client)
    assert len(keys) == 2 and len(effects) == 1 and case["status"] == "Resolved"


def test_lost_all_responses(case):
    client = Mock()
    client.shipment.side_effect = [
        {"status": "NDR"},
        {"next_attempt": dict(date="2026-10-15", slot="evening")},
    ]
    client.write.side_effect = tms.Uncertain()
    turn(case, "tomorrow evening", client)
    turn(case, "yes", client)
    assert case["outcome"] == "reattempt"


def test_pagination():
    t = tms.TMS("fake")
    t.call = Mock(
        side_effect=[{"data": [1], "next_page": 3}, {"data": [2], "next_page": None}]
    )
    assert list(t.feed()) == [[1], [2]] and "page=3" in t.call.call_args.args[0]


def test_stale_and_pause(case, monkeypatch, tmp_path):
    monkeypatch.setattr(tms, "DB", str(tmp_path / "isolated.db"))
    with tms.connect() as db:
        db.executescript(
            "create table cases(id text primary key,tenant text,awb text,state text,unique(tenant,awb)); create table muted(tenant text,recipient text,primary key(tenant,recipient));"
        )
    monkeypatch.delenv("OPS_PASSWORD", raising=False)
    cid = app.start(case["shipment"], app.tenant)
    endpoint = "/api/cases/" + cid
    client = app.app.test_client()

    def post(op, **kw):
        return client.post(endpoint, json=dict(op=op, **kw))

    assert post("claim").status_code == 200
    assert post("claim", user="Rohit").status_code == 409
    assert post("customer", rev=0, text="yes").status_code == 409
    assert (
        post("customer", rev=1, text="hello").json["events"][-1]["role"] == "customer"
    )
    assert post("reply", text="Thanks").json["events"][-1]["role"] == "operator"


def test_return_is_not_scheduling_consent(case):
    turn(case, "Tomorrow morning")
    turn(case, "return it")
    assert case["plan"] == {"rto": True} and case["jobs"] == []
    turn(case, "yes")
    assert case["outcome"] == "rto"


def test_existing_proposal(case):
    s = case["shipment"]
    s.update(
        reason_code="FUTURE_DELIVERY_REQUESTED",
        courier_remark=agent.dates(agent.today())[-1] + " evening",
    )
    assert agent.new(s)["confirm"]


def test_supervisor_assignment_and_privacy(case, monkeypatch, tmp_path):
    monkeypatch.setattr(tms, "DB", str(tmp_path / "desk.db"))
    with tms.connect() as db:
        db.executescript(
            "create table cases(id text primary key,tenant text,awb text,state text,unique(tenant,awb)); create table muted(tenant text,recipient text,primary key(tenant,recipient));"
        )
    monkeypatch.delenv("OPS_PASSWORD", raising=False)
    cid = app.start(case["shipment"], app.tenant)
    endpoint = "/api/cases/" + cid
    client = app.app.test_client()

    def post(op, user, text, rev):
        return client.post(endpoint, json=dict(op=op, user=user, text=text, rev=rev))

    assert post("customer", "Aisha", "Already paid", 0).json["status"] == "Review"
    assert post("assign", "Aisha", "Rohit", 1).status_code == 409
    assert post("assign", "Fatima", "Rohit", 0).status_code == 409
    assigned = post("assign", "Fatima", "Rohit", 1).json
    assert assigned["owner"] == "Rohit" and assigned["status"] == "Human"
    assert "pay again" in assigned["copilot"]["draft"]
    assert post("note", "Kavya", "Private", 2).status_code == 409
    assert post("resume", "Rohit", "", 2).status_code == 409
    assert post("assign", "Fatima", "Aisha", 2).status_code == 200
    assert post("reply", "Rohit", "Stale message", 3).status_code == 409


@pytest.mark.parametrize(
    "action", ["reply", "STOP", "takeover", "end", "timeout", "support", "stop"]
)
def test_voice(case, action):
    start = case["last"]

    def choose(choice):
        return agent.voice_action(case, choice, start + 5401, None, lambda: None)

    assert not choose("answer")
    assert agent.voice_action(case, "enable", start, None, lambda: None)
    agent.tick(case, start + 3601)
    agent.voice_tick(case, start + 5399)
    assert case["voice"] == "waiting"
    if action == "reply":
        turn(case, "Tomorrow morning")
    if action == "STOP":
        turn(case, "STOP")
    if action == "takeover":
        case.update(status="Human", owner="Aisha")
    agent.voice_tick(case, start + 5400)
    if action in ("reply", "STOP", "takeover"):
        assert case["voice"] == "cancelled"
    elif action == "timeout":
        agent.voice_tick(case, start + 5450)
        assert case["voice"] == "missed"
    elif action == "end":
        assert choose("end") and case["voice"] == "declined"
    else:
        assert choose("answer") and choose(action)
        assert case["status"] == ("Review" if action == "support" else "Muted")
    assert not choose("enable")
    assert not choose("answer")
    assert sum(e.get("phrase") == "remind" for e in case["events"]) == 1


@pytest.mark.parametrize(
    "day,slot,consent",
    [
        ("Tomorrow", "Evening", "Yes please"),
        ("Kal", "shaam", "haan ji"),
        ("कल", "शाम", "हाँ जी"),
        ("நாளை", "மாலை", "ஆமாம்"),
    ],
)
def test_collect_slot_after_day(case, day, slot, consent):
    turn(case, day)
    assert case["events"][-1]["phrase"] == "slot" and not case["confirm"]
    turn(case, slot)
    assert case["confirm"] and not case["jobs"]
    turn(case, consent)
    assert case["outcome"] == "reattempt" and case["plan"]["slot"] == "evening"
    turn(case, consent)
    assert case["status"] == "Resolved"


@pytest.mark.parametrize("text", ["Return it!", "send it back.", "confirm return!"])
def test_return_overrides_pending(case, text):
    turn(case, "Tomorrow evening")
    turn(case, text)
    assert not case["jobs"] and case["plan"] == {"rto": True}
    turn(case, "Confirm delivery!")
    assert not case["jobs"] and not case["plan"]


@pytest.mark.parametrize(
    "text",
    [
        "Please STOP",
        "Opt out",
        "don’t send me messages",
        "मैसेज मत करो",
        "தொடர்பு கொள்ள வேண்டாம்",
    ],
)
def test_stop_paraphrases(case, text):
    turn(case, text)
    assert case["status"] == "Muted"


@pytest.mark.parametrize(
    "text",
    ["I do not want to pay online", "online nahi", "I don't want prepaid", "Cash only"],
)
def test_remove_prepaid(case, text):
    turn(case, "Pay online tomorrow evening")
    turn(case, text)
    assert "prepaid" not in case["plan"]
    turn(case, "yes")
    assert case["outcome"] == "reattempt"


def test_no_stale_slot(case):
    turn(case, "tomorrow evening")
    turn(case, "not evening")
    turn(case, "yes")
    assert not case["jobs"] and "slot" not in case["plan"]


def test_short_pin(case):
    turn(case, "Flat 35 near school, pin 1234")
    assert case["badpin"] and not case["confirm"]


def test_retry_after(monkeypatch):
    first = Mock(status_code=429, headers={"Retry-After": "3"})
    second = Mock(status_code=200, content=b"{}")
    second.json.return_value = {"serviceable": True}
    send = Mock(side_effect=[first, second])
    sleep = Mock()
    monkeypatch.setattr(requests, "request", send)
    monkeypatch.setattr(tms.time, "sleep", sleep)
    monkeypatch.setattr(tms, "throttle", lambda key: None)
    assert tms.TMS("test").check("560038")
    sleep.assert_called_once_with(3)


@pytest.mark.parametrize("request_text,lang,offset,slot,approval", [
    ("Repu evening delivery cheyandi", "tenglish", 1, "evening", "avunu"),
    ("రేపు ఉదయం", "te", 1, "morning", "అవును"),
    ("రేపు కాదు, ఎల్లుండి సాయంత్రం", "te", 2, "evening", "సరే"),
    ("repu kaadu ellundi mrng", "tenglish", 2, "morning", "sare"),
    ("kl nhi parso shaam", "hinglish", 2, "evening", "confirm krdo"),
    ("naalaikku kaalai", "ta", 1, "morning", "aama"),
    ("tmrw evng", "en", 1, "evening", "👍🏽"),
])
def test_mixed_booking(case,request_text,lang,offset,slot,approval):
    turn(case,request_text)
    assert case["lang"] == lang and case["confirm"] and not case["jobs"]
    assert case["plan"]["date"] == (DAY + dt.timedelta(days=offset)).isoformat()
    assert case["plan"]["slot"] == slot
    assert case["events"][-2]["role"] == "system"
    assert any(e["text"] == request_text for e in case["events"])
    turn(case,approval)
    assert case["outcome"] == "reattempt"
    turn(case,approval)
    assert len(case["jobs"]) == 1 and case["status"] == "Resolved"


@pytest.mark.parametrize("message", [
    "messages pampakandi", "సందేశాలు వద్దు", "msg mat bhejo", "msgs venam",
])
def test_mixed_stop(case,message):
    turn(case,"Tomorrow morning")
    turn(case,message)
    assert case["status"] == "Muted"
    assert [j["path"] for j in case["jobs"]] == ["opt-out"]


@pytest.mark.parametrize("text",["cancel cheyakandi", "return vaddu", "క్యాన్సిల్ చేయకండి", "cancel pannadhinga"])
def test_mixed_do_not_return(case,text):
    turn(case,"return it")
    turn(case,text)
    turn(case,"yes")
    assert not case["jobs"] and not case["plan"].get("rto")


def test_telugu_cash_correction(case):
    turn(case,"pay online tomorrow evening")
    turn(case,"online vaddu")
    assert not case["plan"].get("prepaid")
    turn(case,"avunu")
    assert case["outcome"] == "reattempt"


def test_translation_coverage():
    from language import BOOK, LANG
    for values in BOOK.values():
        assert len(values) == len(LANG) and all(values)
