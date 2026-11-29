"""Voice-note text for parents. Plain words, no scores."""

TOPIC_HI = {"c1": "dhoop-paani", "c2": "patte", "c3": "chlorophyll", "c4": "carbon dioxide", "c5": "oxygen",
            "c6": "equation", "c7": "stomata", "c8": "xylem", "c9": "phloem", "c10": "saans"}


def topic(concept_id: str | None) -> str | None:
    return TOPIC_HI.get(concept_id.split(".")[-1]) if concept_id else None


def understanding_words(pct: int) -> str:
    if pct >= 70:
        return "achhi tarah samjha"
    if pct >= 40:
        return "aadha se zyada samjha"
    return "abhi aur practice chahiye"


def heads_up(name: str, minutes: int) -> str:
    return (f"Namaste! Aaj {name} ko science ka homework mila hai. Usse lagbhag {minutes} minute phone chahiye hoga. "
            "Aaj jab bhi aap free hon, phone de dijiye.")


def nudge(name: str) -> str:
    return f"{name} ka homework abhi baaki hai. Jab bhi ho sake, phone de dijiye."


def day_summary(name: str, gender: str, done: bool, pct: int | None, fixed: str | None, english: bool,
                streak: int, weak: str | None = None) -> str:
    she = gender == "f"
    if not done:
        started = f" Baat-cheet mein {name} ne {_clause(pct)}." if pct is not None else ""
        return (f"Aaj ki report: {name} ka science homework abhi poora nahi hua.{started} "
                "Kal jab ho sake, thodi der phone de dijiye. Aap poochhiye, aaj class mein kya hua.")
    parts = [f"Aaj ki report: {name} ne science ka homework poora kiya."]
    if pct is not None:
        parts.append(f"Aaj ki class {name} ne {_clause(pct)}." if pct >= 40 else f"Aaj ki class par {name} ko abhi aur practice chahiye.")
        if weak and pct < 70:
            parts.append(f"{weak.capitalize()} par thoda aur kaam chahiye.")
    if fixed:
        parts.append(f"{fixed.capitalize()} wala sawaal pehle galat tha, phir khud sahi kiya.")
    if english:
        parts.append("English mein jawab diya.")
    praise = "khud koshish karne ke liye" if fixed else "poora homework karne ke liye"
    parts.append(f"{praise.capitalize()} {'usse' if she else 'use'} shabaash boliye!")
    if streak >= 2:
        parts.append(f"{streak} din se roz padh {'rahi' if she else 'raha'} hai.")
    return " ".join(parts)


def _clause(pct: int) -> str:
    return understanding_words(pct)
