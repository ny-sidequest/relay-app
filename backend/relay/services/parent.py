"""The parent's side: voice notes in, questions (by voice) out."""
from sqlmodel import Session, select

from .. import models as M
from ..engines import parent as parent_text
from ..engines import text as T
from ..engines.curriculum import Curriculum
from . import common, notify


def thread(s: Session, cur: Curriculum, guardian_id: str) -> dict:
    guardian = common.get(s, M.Guardian, guardian_id, "Parent")
    student = s.get(M.Student, guardian.student_id)
    rows = s.exec(select(M.Notification).where(M.Notification.to == "guardian",
                                               M.Notification.recipient_id == guardian_id,
                                               M.Notification.created_at <= common.now(s))
                  .order_by(M.Notification.created_at, M.Notification.id))
    return {"guardian": guardian.model_dump(), "child": student.name.split()[0], "student_id": student.id,
            "clock": common.now(s), "messages": [r.model_dump() for r in rows]}


def reply_to(s: Session, student: M.Student, question: str) -> str:
    """A short keyless answer from tonight's facts."""
    name, norm = student.name.split()[0], T.normalise(question)
    row = common.student_day(s, student.id)
    real = row if row and not row.simulated else None
    state = real.state if real else "done" if row and row.state == "done" else "not_started"
    streak = common.student_streak(s, student.id)
    if T.has_any(norm, ["kitna time", "kitni der", "minute", "how long"]):
        log = common.log_on(s, f"sharma-{student.section_id}")
        hw = common.homework_for(s, log.id)[0] if log else None
        if not hw or hw.status == "draft":
            return "Aaj ka homework abhi aaya nahi hai. Aate hi main bata dungi."
        return f"{name} ko lagbhag {hw.est_minutes} minute phone chahiye."
    if T.has_any(norm, ["roz", "streak", "din", "regular"]):
        return f"{name} lagatar {streak} din se padh {'rahi' if student.gender == 'f' else 'raha'} hai."
    if T.has_any(norm, ["samjha", "samajh", "kaisa", "kaisi", "padhai", "understand"]):
        if row and row.understanding_pct is not None:
            return f"Aaj ki class ke baare mein: {name} ne {parent_text.understanding_words(row.understanding_pct)}."
        return f"Abhi {name} se baat nahi hui. Phone milte hi pata chalega."
    status = {"done": "aaj ka homework poora ho gaya hai", "not_started": "aaj ka homework abhi baaki hai"}.get(
        state, "homework chal raha hai, abhi poora nahi hua")
    return f"{name} ka {status}. Aur kuch poochna ho toh bol ke poochiye."


def ask(s: Session, cur: Curriculum, guardian_id: str, question: str) -> dict:
    guardian = common.get(s, M.Guardian, guardian_id, "Parent")
    student = s.get(M.Student, guardian.student_id)
    count = len(s.exec(select(M.Notification).where(M.Notification.recipient_id == guardian_id)).all())
    now = common.now(s)
    notify.put(s, f"q:{guardian_id}:{count}", "guardian", guardian_id, "question", question, now)
    answer = reply_to(s, student, question)
    notify.put(s, f"a:{guardian_id}:{count}", "guardian", guardian_id, "answer", answer, now)
    return {"answer": answer}


def played(s: Session, notification_id: int) -> dict:
    note = common.get(s, M.Notification, notification_id, "Voice note")
    note.played_at = note.played_at or common.now(s)
    s.add(note)
    return {"played_at": note.played_at}
