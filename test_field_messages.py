"""Fresh synthetic customer messages. Freeze expectations before fixing failures."""
from datetime import date
import pytest
import agent


@pytest.fixture
def chat():
    return agent.new(dict(awb="SYNTHETIC", brand="Test", customer={}, attempt_no=1,
                          reason_code="CUSTOMER_NOT_REACHABLE", cod_amount=450,
                          address=dict(city="Hyderabad", line1="8, Test Road", pincode="500001"),
                          courier_remark=""))


def send(chat, text):
    agent.respond(chat, text, day=date(2026, 10, 14))


@pytest.mark.parametrize("text,language,day,slot,consent", [
    ("bhai kal dopher me bhejna pls", "hinglish", 15, "afternoon", "haanji"),
    ("aaj nahi, kal subha bhej do", "hinglish", 15, "morning", "ji haan"),
    ("kl mrng nhi, evening karna", "hinglish", 15, "evening", "haan"),
    ("kal shaam nahin subah pls", "hinglish", 15, "morning", "pakka"),
    ("परसों morning भेजना", "hi", 16, "morning", "जी हाँ"),
    ("कल नहीं, परसों शाम भेजो", "hi", 16, "evening", "ठीक है"),
    ("repu podduna pampandi pls", "tenglish", 15, "morning", "avunu andi"),
    ("repu kaadhu, ellundi evening kavali", "tenglish", 16, "evening", "sare"),
    ("ivala vaddu repu madhyanam", "tenglish", 15, "afternoon", "ok andi"),
    ("రేపు morning కాదు evening పంపండి", "te", 15, "evening", "అవును"),
    ("ఎల్లుండి afternoon please", "te", 16, "afternoon", "సరే"),
    ("naalaiku evening venam kaalai anuppunga", "ta", 15, "morning", "seri"),
    ("naalai madhiyam please", "ta", 15, "afternoon", "sari"),
    ("நாளை morning வேண்டாம் மாலை", "ta", 15, "evening", "சரி"),
    ("tmw evng pls", "en", 15, "evening", "yes please"),
    ("day after tomorrow afternoon please", "en", 16, "afternoon", "yes"),
])
def test_slot(chat,text,language,day,slot,consent):
    send(chat,text)
    assert chat["lang"] == language
    assert chat["confirm"] and not chat["jobs"]
    assert chat["plan"]["date"] == f"2026-10-{day}"
    assert chat["plan"]["slot"] == slot
    send(chat,consent)
    assert chat["outcome"] == "reattempt"
    send(chat,consent)
    assert len(chat["jobs"]) == 1 and chat["status"] == "Resolved"


@pytest.mark.parametrize("text",[
    "msg mat bhejna pls", "ab aur messages nahi chahiye", "ఇక మెసేజ్లు పంపకండి",
    "inka msgs pampoddu", "sms anuppatheenga please", "please unsubscribe me",
])
def test_mute(chat,text):
    send(chat,"tomorrow afternoon")
    send(chat,text)
    assert chat["status"] == "Muted"
    n=len(chat["events"])
    send(chat,"yes")
    assert len(chat["events"]) == n


@pytest.mark.parametrize("text",[
    "online mat karo cash dunga", "online payment nahi chahiye", "online payment vaddu COD kavali",
    "ఆన్లైన్ వద్దు cash", "online venam cash only", "no prepaid please",
])
def test_cash(chat,text):
    send(chat,"tomorrow morning and pay online")
    send(chat,text)
    assert not chat["plan"].get("prepaid")
    send(chat,"yes")
    assert chat["outcome"]=="reattempt"


@pytest.mark.parametrize("text",[
    "repu morning vaddu", "kal subah nahi", "not tomorrow morning", "நாளை காலை வேண்டாம்",
])
def test_retracted_slot(chat,text):
    send(chat,"tomorrow morning")
    send(chat,text)
    send(chat,"yes")
    assert not chat["jobs"]


@pytest.mark.parametrize("text",[
    "maine order hi nahi kiya", "nenu order cheyyaledu", "நான் order pannala", "నేను ఆర్డర్ పెట్టలేదు",
])
def test_not_ordered(chat,text):
    send(chat,text)
    assert not chat["jobs"] and chat["events"][-1]["phrase"]=="family"


@pytest.mark.parametrize("text",[
    "cancel mat karna bhai", "return cheyyakandi", "ரத்து செய்ய வேண்டாம்", "don't send it back",
])
def test_no_return(chat,text):
    send(chat,"return shipment")
    send(chat,text)
    send(chat,"yes")
    assert not chat["jobs"]
