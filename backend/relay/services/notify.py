"""Notifications and the demo clock: whatever is due by "now" gets created exactly once."""
from sqlmodel import Session, select

from .. import models as M
from ..engines import parent as parent_text
from ..engines.curriculum import Curriculum
from ..world import CLOCKS, TODAY, at
from . import common, simulate

NUDGE_AT, SUMMARY_AT, REPORT_AT = CLOCKS["20:00"], CLOCKS["21:00"], CLOCKS["next"]


def put(s: Session, key: str, to: str, recipient: str, kind: str, text: str, visible_at: str, link: str | None = None):
    """Create a notification, or refresh its text if the facts changed."""
    row = s.exec(select(M.Notification).where(M.Notification.key == key)).first()
    if row is None:
        s.add(M.Notification(key=key, to=to, recipient_id=recipient, kind=kind, text=text, audio_text=text,
                             link=link, created_at=visible_at))
    elif row.text != text:
        row.text = row.audio_text = text
        row.played_at = None
        s.add(row)
    s.flush()


def guardian_of(s: Session, student_id: str) -> M.Guardian:
    return s.exec(select(M.Guardian).where(M.Guardian.student_id == student_id)).one()


def heads_up(s: Session, section_id: str, minutes: int, has_homework: bool) -> None:
    visible = max(common.now(s), CLOCKS["16:00"])
    for student in common.roster(s, section_id):
        name = student.name.split()[0]
        text = parent_text.heads_up(name, minutes)
        if not has_homework:
            text = text.replace("science ka homework mila hai", "science ki thodi practice karni hai")
        put(s, f"hw:{TODAY}:{student.id}", "guardian", guardian_of(s, student.id).id, "hw_heads_up", text, visible)


def day_summary(s: Session, cur: Curriculum, student: M.Student, visible_at: str) -> None:
    row = common.student_day(s, student.id)
    done = bool(row and row.state == "done")
    fixed, english, weak = None, False, None
    if row:
        attempts = list(s.exec(select(M.Attempt).where(M.Attempt.student_day_id == row.id).order_by(M.Attempt.id)))
        english = any(a.english_ok and a.idea_ok for a in attempts) or (row.simulated and done)
        for a in attempts:
            if a.idea_ok and a.tries > 1:
                state = row.progress.get("hw") or {}
                item = next((i for i in state.get("items", []) if i["ref"] == a.item_ref), None)
                concept = (item or {}).get("last_story_concept") or (a.item_ref if a.leg == "run" else None)
                fixed = parent_text.topic(concept) or fixed
                if fixed:
                    break
        if row.concept_levels:
            weak = parent_text.topic(min(row.concept_levels, key=row.concept_levels.get))
    text = parent_text.day_summary(student.name.split()[0], student.gender, done,
                                   row.understanding_pct if row else None, fixed, english,
                                   common.student_streak(s, student.id), weak)
    put(s, f"sum:{TODAY}:{student.id}", "guardian", guardian_of(s, student.id).id, "day_summary", text, visible_at)


def tick(s: Session, cur: Curriculum) -> None:
    clock = common.now(s)
    sections = []
    for section_id in ("7A", "7B"):
        log = common.log_on(s, f"sharma-{section_id}")
        if not log or log.status == "draft":
            continue
        hw, _ = common.homework_for(s, log.id)
        if log.status == "confirmed" and (not hw or hw.status == "draft"):
            continue
        sections.append(section_id)
    if clock >= NUDGE_AT:
        for section_id in sections:
            simulate.evening(s, cur, section_id, include_pooja=clock >= REPORT_AT)
            for student in common.roster(s, section_id):
                row = common.student_day(s, student.id)
                if row is None or row.state == "not_started":
                    put(s, f"nudge:{TODAY}:{student.id}", "guardian", guardian_of(s, student.id).id, "nudge",
                        parent_text.nudge(student.name.split()[0]), NUDGE_AT)
    if clock >= SUMMARY_AT:
        for section_id in sections:
            for student in common.roster(s, section_id):
                existing = s.exec(select(M.Notification).where(M.Notification.key == f"sum:{TODAY}:{student.id}")).first()
                row = common.student_day(s, student.id)
                if existing is None or (row and row.simulated and row.state == "done"):
                    day_summary(s, cur, student, existing.created_at if existing else SUMMARY_AT)
    if clock >= REPORT_AT and sections:
        put(s, f"treport:sharma:{TODAY}", "teacher", "sharma", "teacher_report",
            "Namaste Sharma ji 🙏 Report ready: kal ka homework", at(TODAY.replace(month=12, day=1), "08:00"),
            link=f"/teacher/sharma/report/{'7B' if '7B' in sections else sections[0]}")
