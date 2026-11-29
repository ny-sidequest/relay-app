"""Keyless text handling for Hindi / Hinglish / English speech transcripts."""
import re
from functools import lru_cache

# Common Devanagari words a child or teacher is likely to say, mapped to Roman.
DEVANAGARI = {
    "पत्ता": "patta", "पत्ते": "patte", "पत्तों": "patton", "पत्ती": "patti", "पौधा": "paudha", "पौधे": "paudhe",
    "पानी": "paani", "धूप": "dhoop", "सूरज": "suraj", "रोशनी": "roshni", "हवा": "hawa", "खाना": "khana", "भोजन": "bhojan",
    "मिट्टी": "mitti", "जड़": "jad", "नली": "nali", "हरा": "hara", "हरे": "hare", "रसोई": "rasoi", "सांस": "saans",
    "ऊर्जा": "urja", "छेद": "chhed", "बाहर": "bahar", "ऑक्सीजन": "oxygen", "कार्बन": "carbon",
    "डाइऑक्साइड": "dioxide", "क्लोरोफिल": "chlorophyll", "ग्लूकोज": "glucose", "स्टार्च": "starch",
    "हाँ": "haan", "हां": "haan", "नहीं": "nahi", "नही": "nahi", "पता": "pata", "सही": "sahi", "गलत": "galat",
    "बनाते": "banate", "बनाता": "banata", "लेते": "lete", "लेता": "leta", "चाहिए": "chahiye", "में": "mein",
    "से": "se", "है": "hai", "हैं": "hain", "और": "aur", "आज": "aaj", "पढ़ाया": "padhaya", "पेज": "page",
}

_DONT_KNOW = ("pata nahi", "nahi pata", "pata nahin", "nahin pata", "dont know", "do not know", "no idea",
              "maloom nahi", "nahi maloom", "yaad nahi", "nahi yaad", "samajh nahi", "पता नहीं")

_HINDI_MARKERS = set(
    "hai hain tha thi the nahi nahin milega milegi milta milti milte khana khaana paani pani dhoop dhup zyada jyada "
    "se ki ka ke ko mein aur toh wala wali wale banta banti banate banata banega patta patte patton hawa leta lete "
    "deta dete pata haan kyunki yeh woh kya kaise hota hoti hote chahiye hum paudha paudhe pehla sirf hara mitti "
    "jad saans andar bahar nikalta nikalti garam thanda do ek".split()
)


def normalise(text: str) -> str:
    """Lowercase, strip punctuation and romanise common Devanagari words."""
    s = (text or "").lower().replace("₂", "2").replace("’", "").replace("'", "")
    s = re.sub(r"\bco\s+2\b", "co2", s)
    # Keep Devanagari vowel signs (they are not \w in Python), drop the danda.
    s = re.sub(r"[^\wऀ-ॣ०-ॿ]+", " ", s)
    return " ".join(DEVANAGARI.get(word, word) for word in s.split())


@lru_cache(maxsize=4096)
def _pattern(keyword: str) -> re.Pattern | None:
    k = normalise(keyword)
    if not k:
        return None
    plural = "s?" if k.isascii() and len(k) > 2 else ""
    return re.compile(rf"(?<!\S){re.escape(k)}{plural}(?!\S)")


def has(text_norm: str, keyword: str) -> bool:
    p = _pattern(keyword)
    return bool(p and p.search(text_norm))


def has_any(text_norm: str, keywords) -> bool:
    return any(has(text_norm, k) for k in keywords)


def hits(text_norm: str, keywords) -> list[str]:
    """Distinct keywords present. Keywords that normalise to the same word count once."""
    seen: dict[str, str] = {}
    for k in keywords:
        if has(text_norm, k):
            seen.setdefault(normalise(k).rstrip("s"), k)
    return list(seen.values())


def groups_hit(text_norm: str, groups) -> list[int]:
    return [i for i, group in enumerate(groups) if has_any(text_norm, group)]


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"[.!?।\n]+", text or "") if s.strip()]


def dont_know(text: str) -> bool:
    n = normalise(text)
    return not n or any(normalise(p) in n for p in _DONT_KNOW)


def agreement(text: str) -> str:
    """'agree', 'disagree' or 'unsure' for a yes/no trap. The first yes/no word wins."""
    if dont_know(text):
        return "unsure"
    yes = {"haan", "ha", "han", "yes", "sahi", "ji", "yeah", "correct", "bilkul"}
    no = {"nahi", "nahin", "no", "galat", "wrong", "not", "na"}
    words = normalise(text).split()
    for i, word in enumerate(words):
        if word in yes:
            # "sahi nahi hai" is a disagreement
            return "disagree" if words[i + 1 : i + 2] in (["nahi"], ["nahin"]) else "agree"
        if word in no and not (word == "na" and i == len(words) - 1):
            return "disagree"
    return "unsure"


def is_english(text: str) -> bool:
    """Mostly-English check: no Devanagari and few Hindi function words."""
    if re.search(r"[ऀ-ॿ]", text or ""):
        return False
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    if not words:
        return False
    return sum(w in _HINDI_MARKERS and w != "do" for w in words) / len(words) < 0.25
