"""Which book questions can be assigned, given what the class has been taught."""
import re

from .curriculum import Curriculum

BASE_MINUTES = 15  # call (5) + Relay Run (10)


def untaught_sections(cur: Curriculum, question_id: str, taught: set[str]) -> list[str]:
    return [s for s in cur.questions[question_id].get("section_ids", []) if s not in taught]


def suggest(cur: Curriculum, taught: set[str], today: list[str]) -> dict:
    """Book questions whose sections are all taught; today's topics first."""
    eligible, hidden = [], []
    for qid, q in cur.questions.items():
        if q.get("set_kind") != "lets_enhance":
            continue
        (hidden if untaught_sections(cur, qid, taught) else eligible).append(qid)
    eligible.sort(key=lambda i: (not set(cur.questions[i]["section_ids"]) & set(today), cur.questions[i]["number"]))
    return {"eligible": eligible, "hidden": hidden}


def question_refs(cur: Curriculum, spoken: str) -> list[str]:
    """'homework Q5 aur Q2' -> question ids."""
    numbers = re.findall(r"(?:\bq|question|sawaal|sawal)\s*(?:number\s*)?(\d{1,2})", spoken, re.I)
    wanted = {int(n) for n in numbers}
    return [i for i, q in cur.questions.items() if q.get("set_kind") == "lets_enhance" and q["number"] in wanted]


def estimate(item_minutes: list[int]) -> int:
    """Phone minutes tonight, rounded to the nearest 5."""
    return int((BASE_MINUTES + sum(item_minutes) + 2) // 5 * 5)
