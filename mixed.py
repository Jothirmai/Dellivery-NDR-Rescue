"""Normalize a working copy only. Keep customer input intact in the timeline."""
import re
import unicodedata


# Match phrases before individual words. Unicode-aware word boundaries in
# Python split some Indic combining marks, so use explicit separators.
ALIASES = {
    "day after tomorrow": r"ellundi|yellundi|ఎల్లుండి|ఎల్లుండి రోజు|naalai marunaal|परसो",
    "tomorrow": r"repu|reypu|repati|రేపు|రేపటి|kl|tmrw|tmw|tomo|naalaikku|naaliku|naalai|nalai",
    "today": r"ivvala|ivala|ee roju|ఈ రోజు|ఈరోజు|నేడు|inniku|innaiku",
    "morning": r"udayam|pod+d?h?una|ఉదయం|పొద్దున|kaalai|mrng|morn|subeh",
    "afternoon": r"madhya+h?nam|మధ్యాహ్నం|మధ్యాహ్నము|madhiyam|dophr|dop[ae]h[ae]r",
    "evening": r"sa+yantram|sa+yanthram|సాయంత్రం|సాయంకాలం|maalai|evng|eve|shyaam",
    "nahi": r"nhi|nahin|nai|kaadu|kadu|కాదు|வேணாம்|vendam|venam|vaddu|vaddhu|వద్దు",
    "online": r"ఆన్‌లైన్|ఆన్లైన్|ఆన్ లైన్|ఆన్‌లైన్‌లో",
    "cash": r"నగదు|క్యాష్",
    "address": r"చిరునామా|అడ్రస్",
    "refund": r"రిఫండ్|డబ్బు తిరిగి",
    "discount": r"డిస్కౌంట్|రాయితీ",
    "human support": r"agent se baat|support kavali|మనిషితో మాట్లాడాలి|సహాయం కావాలి",
    "call before arrival": r"vache mundu call|వచ్చే ముందు కాల్|pehle call karna",
}
RULES = [(re.compile(r"(?<!\S)(?:" + variants + r")(?=$|[\s,.!?।])"), word)
         for word, variants in ALIASES.items()]


def normalize(text):
    text = unicodedata.normalize("NFC", text.casefold().replace("’", "'"))
    text = "".join(str(unicodedata.decimal(ch)) if ch.isdecimal() else ch for ch in text)
    text = " ".join(text.split())
    plain = text.rstrip(" !.।,")
    if re.match(r"^(?:please )?(?:stop\b(?! (?:delivery|the delivery|wasting))|unsubscribe|opt[ -]?out)", text):
        return "stop"
    if re.fullmatch(r"(?:avunu(?: andi)?|ok andi|sare|అవును|సరే|ఖరారు చేయండి|confirm chey+andi|confirm kar ?do|confirm krdo|ha+n? ?ji|ji ha+n|जी हा[ँं]|pakka|theek hai ji|aama|seri|sari|ok nga|confirm pannunga|👍[🏻-🏿]?)", plain):
        return "yes"
    if re.search(r"(?:messages?|msgs?|sms|మెసేజ్(?:లు)?|సందేశాలు) (?:inka )?(?:pampakandi|pampod+u|nahi chahiye|nhi chahiye|vaddu|vaddhu|వద్దు|పంపొద్దు|పంపకండి|mat bhej|band kar|venam|vendam|anuppatheenga)", text):
        return "stop"
    # A denial takes precedence over an embedded positive return phrase.
    if re.search(r"\b(?:do not|don['’]?t|never|please do not) (?:want to )?(?:send (?:it|this|the parcel|my order) back|return|cancel)\b|(?:ரத்து|திருப்பி) (?:செய்ய|அனுப்ப) (?:வேண்டாம்|வேணாம்)", text):
        return "do not cancel"
    if re.search(r"(?:cancel|return|rto|క్యాన్సిల్|రిటర్న్) (?:chey+akandi|vaddu|vaddhu|వద్దు|చేయకండి|mat|nhi|nahi|venam|vendam|pannadhinga)", text):
        return "do not cancel"
    if re.search(r"(?:order|ఆర్డర్) (?:chey+aledu|pettaledu|చేయలేదు|పెట్టలేదు|pannala|nhi kiya)", text):
        return "never ordered"
    if re.search(r"already (?:pay chesa|paid|payment chesa)|డబ్బులు కట్టాను|చెల్లించాను|payment kar diya|already pay panniten", text):
        return "already paid"
    if re.search(r"raaledu|రాలేదు|call cheyaledu|call nahi aaya|కాల్ చేయలేదు|call pannala", text):
        return "nobody called"
    if re.fullmatch(r"(?:(?:order|parcel|ఆర్డర్|పార్సెల్) )?(?:vaddu|vaddhu|వద్దు|vendam|venam|nhi chahiye)|(?:cancel|return|రిటర్న్|క్యాన్సిల్) (?:chey+andi|చేయండి|pannunga|kar ?do|krdo)", plain):
        return "cancel"
    for pattern, canonical in RULES:
        text = pattern.sub(canonical, text)
    # Preserve any date and slot in the same message when COD is retained.
    text = re.sub(r"\b(online|prepaid|upi)\s+(?:payment|pay|mode)\s+(?:nahi|mat)\b", "keep cod", text)
    # Treat "repu kaadu ellundi" and "kal nhi parso" as corrections.
    text = re.sub(r"\b(tomorrow|kal|aaj|today|parso\w*|morning|evening|afternoon|subah|shaam) (?:nahi|not)\s*[,;]?\s+(?=day after tomorrow|parso|tomorrow|kal|aaj|today|morning|evening|afternoon|subah|shaam)", "", text)
    return text
