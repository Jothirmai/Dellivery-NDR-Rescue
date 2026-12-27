"""Optional Gemini classifier. Only a closed vocabulary crosses the network."""

import os, re, json, threading, time
import requests
from pathlib import Path

DEFAULT = {
    "tone": "neutral",
    "actions": ["address", "reattempt", "payment-mode", "rto"],
    "languages": ["en", "hi", "hinglish", "ta", "te", "tenglish"],
}
CONFIG = json.loads(Path(__file__).with_name("brands.json").read_text())


def policy(brand):
    return {**DEFAULT, **CONFIG.get(brand, {})}


# Features are matched here. Shipments, names, addresses and quoted text never
# enter the request builder. Output can only select a clarification template.
FEATURES = {
    "NEGATION": r"\b(no|not|never|cannot|can't|dont|won't|nahi|mat|nahin)\b|नहीं|இல்லை",
    "BUSY": "busy|meeting|work|college|office|vyast|काम|வேலை",
    "TRAVEL": "away|out of town|travel|vacation|another city|बाहर|வெளியூர்",
    "AVAILABILITY": "home|available|free|ghar|घर|வீட்ட",
    "MONEY": "pay|cash|money|rupee|paisa|paise|पैसे|பணம்",
    "PAY_LATER": "later|salary|payday|baad|बाद|பிறகு",
    "SHIFT": "shifted|moved|relocat|wrong place|pin code|building|landmark|पता|முகவரி",
    "MISSING": "missing|incomplete|lost|galat|गलत|தவறு",
    "FAMILY": "family|brother|mother|sister|bhai|परिवार|குடும்ப",
    "RECOGNIZE": "remember|recognize|placed|bought|ordered|खरीदा|வாங்க",
    "HUMAN": "person|talk|someone|manager|staff|बात|பேச",
    "BILLING": "charged|debited|deducted|twice|transaction|duplicate|कट गए|பிடித்தம்",
    "QUESTION": "how|when|why|where|kaise|kya|कब|எப்படி",
}
CHOICES = ["late", "addr", "cod", "family", "handoff", "redirect"]
mutex = threading.Lock()
calls = []


def credential():
    key = os.getenv("GEMINI_API_KEY")
    path = os.getenv("GEMINI_KEY_FILE")
    if not key and path:
        try:
            key = Path(path).read_text().strip()
        except (OSError, UnicodeError):
            return None
    return key


def route(x):
    key = credential()
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
    if not key or not re.fullmatch("gemini-[a-z0-9.-]+", model):
        return
    features = [
        (m.start(), tag)
        for tag, pattern in FEATURES.items()
        for m in re.finditer(pattern, x, re.I)
    ]
    if not features:
        return
    tags = [tag for _, tag in sorted(features)[:20]]
    with mutex:
        now = time.monotonic()
        calls[:] = [t for t in calls if now - t < 60]
        if len(calls) >= 4:
            return
        calls.append(now)
    prompt = (
        "Classify delivery intent tags. Return late for TRAVEL, BUSY or AVAILABILITY, addr for SHIFT or MISSING, cod for MONEY or PAY_LATER, family for FAMILY or RECOGNIZE. HUMAN or BILLING always overrides other tags with handoff. Use redirect only without a matching category. Tags: "
        + " ".join(tags)
    )
    try:
        response = requests.post(
            "https://generativelanguage.googleapis.com/v1beta/models/"
            + model
            + ":generateContent",
            headers={"x-goog-api-key": key},
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "temperature": 0,
                    "responseMimeType": "text/x.enum",
                    "responseSchema": {"type": "STRING", "enum": CHOICES},
                },
            },
            timeout=4,
            allow_redirects=False,
        )
        if response.status_code == 200:
            result = response.json()["candidates"][0]["content"]["parts"][0][
                "text"
            ].strip()
            if result in CHOICES:
                return result
    except (
        requests.RequestException,
        ValueError,
        TypeError,
        AttributeError,
        KeyError,
        IndexError,
    ):
        pass
