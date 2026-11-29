"""Lookups shared by the services."""
from datetime import date, datetime, timedelta

from sqlmodel import Session, select

from .. import models as M
from ..engines import homework as homework_engine
from ..engines.curriculum import Curriculum
from ..engines.streak import school_day_before, streak
from ..errors import missing
from ..world import SHORT_TITLES, TODAY


def get(s: Session, model, key, what: str):
    row = s.get(model, key)
    if row is None:
        raise missing(what)
    return row


def meta(s: Session) -> M.SandboxMeta:
    return s.get(M.SandboxMeta, 1)


def now(s: Session) -> str:
    return meta(s).clock


def day_label(iso: str) -> str:
    return datetime.fromisoformat(iso).strftime("%a %-d").upper()


def long_date(day: date) -> str:
    return day.strftime("%A, %-d %B")


def report_time(log_date: str) -> str:
    """A log's report arrives the next school day at 8 AM."""
    day = date.fromisoformat(log_date) + timedelta(days=1)
    if day.weekday() == 6:
        day += timedelta(days=1)
    return f"{day.isoformat()}T08:00"


def assignment(s: Session, teacher_id: str, section_id: str) -> M.Assignment:
    return get(s, M.Assignment, f"{teacher_id}-{section_id}", "Class for this teacher")


def logs(s: Session, assignment_id: str, upto: str = TODAY.isoformat()) -> list[M.TeachingLog]:
    return list(s.exec(select(M.TeachingLog).where(M.TeachingLog.assignment_id == assignment_id,
                                                   M.TeachingLog.date <= upto).order_by(M.TeachingLog.date, M.TeachingLog.id)))


def log_on(s: Session, assignment_id: str, day: str = TODAY.isoformat()) -> M.TeachingLog | None:
    return s.exec(select(M.TeachingLog).where(M.TeachingLog.assignment_id == assignment_id,
                                              M.TeachingLog.date == day)).first()


def history(s: Session, assignment_id: str, before: str = TODAY.isoformat()) -> list[list[str]]:
    """Sections taught in each confirmed log before a date, oldest first."""
    return [log.sections_covered for log in logs(s, assignment_id, before)
            if log.date < before and log.status == "confirmed"]


def homework_for(s: Session, log_id: int) -> tuple[M.Homework | None, list[M.HomeworkItem]]:
    hw = s.exec(select(M.Homework).where(M.Homework.teaching_log_id == log_id)).first()
    if not hw:
        return None, []
    items = s.exec(select(M.HomeworkItem).where(M.HomeworkItem.homework_id == hw.id).order_by(M.HomeworkItem.order))
    return hw, list(items)


def rubric(cur: Curriculum, item: M.HomeworkItem, today_concepts: list[str]) -> dict:
    """A homework row as the engine wants it."""
    if item.source == "book":
        q = cur.questions[item.question_id]
        return {**homework_engine.item_from_bank(cur, item.question_id), "ref": item.question_id,
                "source": "book", "concept_ids": q["concept_ids"], "number": q["number"], "page": q["page"]}
    return {**homework_engine.custom_item(item.custom_text), "ref": f"own:{item.id}", "source": "teacher",
            "concept_ids": today_concepts, "number": None, "page": None, "minutes": 5}


def short_title(cur: Curriculum, section_id: str) -> str:
    number = cur.number(section_id)
    return SHORT_TITLES.get(number, cur.sections[section_id]["title"])


def section_view(cur: Curriculum, section_id: str) -> dict:
    sec = cur.sections[section_id]
    pages = sec.get("pages") or {}
    first, last = pages.get("start"), pages.get("end")
    span = None if not first else f"p. {first}" if not last or last == first else f"pp. {first}–{last}"
    return {"id": section_id, "number": sec["number"], "title": sec["title"], "short": short_title(cur, section_id),
            "pages": span, "end_page": last}


def done_dates(s: Session, student_id: str) -> set[date]:
    rows = s.exec(select(M.StudentDay).where(M.StudentDay.student_id == student_id, M.StudentDay.state == "done"))
    return {date.fromisoformat(r.date) for r in rows}


def student_streak(s: Session, student_id: str, day: date = TODAY) -> int:
    return streak(done_dates(s, student_id), day)


def student_day(s: Session, student_id: str, day: str = TODAY.isoformat()) -> M.StudentDay | None:
    return s.exec(select(M.StudentDay).where(M.StudentDay.student_id == student_id, M.StudentDay.date == day,
                                             M.StudentDay.subject == "science")).first()


def roster(s: Session, section_id: str) -> list[M.Student]:
    return list(s.exec(select(M.Student).where(M.Student.section_id == section_id).order_by(M.Student.roll)))


def previous_school_day(day: date) -> date:
    return school_day_before(day)
