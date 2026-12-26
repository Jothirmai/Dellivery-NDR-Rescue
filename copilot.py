"""Local multilingual nearest-prototype model. Only recommends phrases."""

import math, re
from collections import Counter
from language import BOOK, LANG, tr

PROTOTYPES = {
    "late": [
        "please try again",
        "deliver tomorrow",
        "kal bhejo",
        "phir se delivery",
        "कल डिलीवरी",
        "நாளை டெலிவரி",
        "bring my parcel",
    ],
    "addr": [
        "incorrect location",
        "change house number",
        "wrong address",
        "pata badal gaya",
        "नया पता",
        "முகவரி தவறு",
    ],
    "cod": [
        "no cash",
        "short of cash",
        "pay online",
        "paisa nahi",
        "पैसे नहीं",
        "பணம் இல்லை",
    ],
    "family": [
        "not my order",
        "i never purchased this",
        "maine nahi mangaya",
        "मैंने नहीं मंगाया",
        "ஆர்டர் செய்யவில்லை",
    ],
    "dispute": [
        "nobody called",
        "rider never came",
        "no attempt",
        "call nahi aaya",
        "फ़ोन नहीं आया",
        "அழைப்பு வரவில்லை",
    ],
    "handoff": [
        "speak to somebody",
        "human support",
        "talk to staff",
        "किसी से बात",
        "உதவி வேண்டும்",
    ],
}


def features(s):
    s = " " + s.casefold() + " "
    return Counter(s[i : i + 3] for i in range(len(s) - 2))


vectors = [
    (features(phrase), k) for k, examples in PROTOTYPES.items() for phrase in examples
]


def classify(text):
    v = features(text)
    return (
        max(
            (
                sum(n * v[g] for g, n in p.items())
                / math.sqrt(
                    sum(i * i for i in p.values()) * sum(i * i for i in v.values())
                ),
                k,
            )
            for p, k in vectors
        )
        if text
        else (0, "redirect")
    )


def suggest(c):
    latest = next(
        (e["text"] for e in reversed(c["events"]) if e["role"] == "customer"), ""
    )
    score, key = classify(latest)
    hint = key if score > 0.34 else c["opening"]
    if c["issue"].startswith("Payment"):
        hint = (
            "verify"
            if "paid" in latest.lower() or "deducted" in latest.lower()
            else "handoff"
        )
    p = c["plan"]
    if c["status"] == "Resolved":
        advice = "Check the acknowledged action in Timeline before arranging any further changes."
    elif c["status"] in ("Closed", "Muted"):
        advice = "No more outreach. Keep this conversation closed."
    elif c["issue"].startswith("Payment"):
        advice = "Pause collection. Verify payment and recipient details with support before requesting money."
    elif c["issue"].startswith("Update"):
        advice = (
            "Check the TMS timeline for a matching change. Avoid a second submission."
        )
    elif c.get("dispute"):
        advice = "Check the reported attempt with the courier. Ask whether a new slot would help."
    elif c["issue"] == "No response":
        advice = (
            "One reminder already sent. Check shipment eligibility before following up."
        )
    elif c["status"] == "Review":
        advice = "Take over and review the latest message before replying."
    elif p:
        advice = "Review the draft against the customer's last message. Confirm only with explicit consent."
    else:
        advice = (
            "Check the latest response and clarify any missing details."
            if c["owner"]
            else "Let the assistant collect the customer’s preference."
        )
    return dict(
        advice=advice,
        hint=hint,
        meaning=BOOK[hint][0],
        draft=tr(c, hint),
        phrases=[
            dict(en=row[0], local=row[LANG.index(c["lang"])])
            for k, row in BOOK.items()
            if k
            in (
                "late",
                "slot",
                "day",
                "land",
                "pin",
                "addr",
                "want",
                "cod",
                "handoff",
                "wait",
                "redirect",
                "safe",
            )
        ],
    )


def translate_local(text, source, target):
    """Optional offline Argos language packs, never download or send chat content."""
    if source == target:
        return text
    if "hinglish" in (source, target):
        raise LookupError()
    try:
        from argostranslate import translate

        langs = {v.code: v for v in translate.get_installed_languages()}
        return langs[source].get_translation(langs[target]).translate(text)
    except Exception:
        raise LookupError() from None
