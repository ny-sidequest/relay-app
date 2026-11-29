"""Fill in the evening for classmates nobody is playing. Deterministic."""
import hashlib

from sqlmodel import Session

from .. import models as M
from ..engines import call as call_engine
from ..engines.curriculum import Curriculum
from ..world import TODAY, at
from . import common

# Children out of 30 who understood each idea on a typical day (matches the approved report design).
UNDERSTOOD = {"c2": 27, "c3": 24, "c4": 19, "c6": 16, "c5": 12}
REGULAR_SKIPPERS = ("ravi", "sana", "imran")
SIMULATED_FINISHERS_SKIP = 3
CREDIT = {0: 0.0, 1: 0.35, 2: 0.6, 3: 0.8, 4: 1.0}


def noise(student_id: str, salt: str) -> float:
    digest = hashlib.sha256(f"{student_id}:{salt}:{TODAY}".encode()).digest()
    return digest[0] / 255


def peer_height(student: M.Student) -> int:
    """Tonight's Relay Run height for a classmate who isn't being played."""
    return max(0, min(15, int(student.ability * 11 + noise(student.id, "run") * 5 - 1)))


def today_concepts(s: Session, cur: Curriculum, section_id: str) -> tuple[list[str], list[str]]:
    """(new today, carried over from the last taught day)."""
    log = common.log_on(s, f"sharma-{section_id}")
    if not log or log.status != "confirmed":
        return [], []
    new = cur.concepts_for(log.sections_covered)
    previous = common.history(s, f"sharma-{section_id}")
    carried = [c for c in cur.concepts_for(previous[-1]) if c not in new] if previous else []
    return new, carried


def evening(s: Session, cur: Curriculum, section_id: str, include_pooja: bool = False) -> None:
    students = common.roster(s, section_id)
    new, carried = today_concepts(s, cur, section_id)
    others = [x for x in students if x.id not in ("riya", "aman", "pooja")]
    skip = {x.id for x in others if x.id in REGULAR_SKIPPERS} or \
        {x.id for x in sorted(others, key=lambda x: (x.ability, x.id))[:SIMULATED_FINISHERS_SKIP]}
    finishers = [x for x in others if x.id not in skip]
    levels: dict[str, dict] = {x.id: {} for x in finishers}
    for cid in new + carried:
        ranked = sorted(finishers, key=lambda x: -(x.ability + 0.25 * noise(x.id, cid)))
        target = UNDERSTOOD.get(cid.split(".")[-1], 19)
        cut = max(0, min(len(ranked), target - 2))
        for index, student in enumerate(ranked):
            strong = noise(student.id, cid + "x")
            levels[student.id][cid] = (4 if strong > 0.25 else 3) if index < cut else (1 if strong > 0.5 else 0)
    soil = next((c for c in new + carried if c.endswith(".c2")), None)
    confused = {x.id for x in sorted(finishers, key=lambda x: (x.ability, x.id))[:5]}

    pooja = [x for x in students if x.id == "pooja"] if include_pooja else []
    for student in others + pooja:
        if common.student_day(s, student.id):
            continue
        if student.id in skip:
            s.add(M.StudentDay(student_id=student.id, date=TODAY.isoformat(), simulated=True))
            continue
        mine = levels.get(student.id) or {c: 4 if c.endswith((".c2", ".c3", ".c4")) else 3 for c in new + carried}
        pct = call_engine.score([{"weight": 2 if c in new else 1, "credit": CREDIT[v]} for c, v in mine.items()]) \
            if mine else None
        flags = [{"concept_id": soil, "belief": cur.concepts[soil]["misconceptions"][0]["belief"]}] \
            if soil and student.id in confused else []
        s.add(M.StudentDay(student_id=student.id, date=TODAY.isoformat(), state="done", simulated=True,
                           understanding_pct=pct, concept_levels=mine, misconceptions=flags,
                           height=peer_height(student), finished_at=at(TODAY, "19:40")))
    s.flush()
