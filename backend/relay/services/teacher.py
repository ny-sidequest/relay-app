"""Teacher portal: today, Step 1 teaching log, Step 2 homework, report and class page."""
from sqlmodel import Session, select

from .. import models as M
from ..engines import report as report_engine
from ..engines import suggestions as suggest_engine
from ..engines import teacher_log as log_engine
from ..engines.curriculum import Curriculum
from ..errors import conflict, missing
from ..providers import llm
from ..world import SAMPLE_LOGS, SAMPLE_OWN_QUESTION, TODAY
from . import common, notify

CONTINUITY_LINES = {"continues": "Picks up right after {last}", "revision": "Same part again", "gap": "{gap} chhoot gaya?"}


def profile(s: Session, teacher_id: str) -> M.Teacher:
    return common.get(s, M.Teacher, teacher_id, "Teacher")


def _assignments(s, teacher_id) -> list[M.Assignment]:
    return list(s.exec(select(M.Assignment).where(M.Assignment.teacher_id == teacher_id).order_by(M.Assignment.section_id)))


def _status(s, log: M.TeachingLog | None, subject: str) -> dict:
    if not log or log.status == "draft":
        return {"logged": False, "homework": None, "draft": bool(log)}
    hw, _ = common.homework_for(s, log.id)
    state = hw.status if hw and hw.status != "draft" else None
    if log.status == "no_class":
        state = "none"
    return {"logged": True, "no_class": log.status == "no_class",
            "homework": "log_only" if subject == "maths" else state, "draft": False}


def _progress(s, cur, a: M.Assignment) -> dict:
    leaf = cur.leaf_sections(a.subject_id)
    taught = {x for log in common.logs(s, a.id) if log.status == "confirmed" for x in log.sections_covered}
    furthest = max((leaf.index(x) for x in taught if x in leaf), default=None)
    return {"section": a.section_id, "total": len(leaf), "done": len(taught & set(leaf)),
            "at": cur.number(leaf[furthest]) if furthest is not None else None, "parts": [x in taught for x in leaf]}


def _completion(s, section_id: str, day: str) -> tuple[int, int]:
    students = common.roster(s, section_id)
    ids = [x.id for x in students]
    rows = s.exec(select(M.StudentDay).where(M.StudentDay.date == day, M.StudentDay.student_id.in_(ids)))
    return sum(r.state == "done" for r in rows), len(students)


def today(s: Session, cur: Curriculum, teacher_id: str) -> dict:
    teacher = profile(s, teacher_id)
    clock = common.now(s)
    tasks, results, progress = [], [], []
    for a in _assignments(s, teacher_id):
        period = s.exec(select(M.Period).where(M.Period.assignment_id == a.id, M.Period.day == TODAY.strftime("%a"))).first()
        log = common.log_on(s, a.id)
        past = common.history(s, a.id)
        tasks.append({"section": a.section_id, "period": period.number, "start": period.start,
                      "last_stop": common.section_view(cur, past[-1][-1]) if past else None,
                      **_status(s, log, a.subject_id)})
        progress.append(_progress(s, cur, a))
        if a.subject_id == "science":
            latest = _latest_reported(s, a.id, clock)
            if latest:
                done, total = _completion(s, a.section_id, latest.date)
                data = _report_data(s, cur, a, latest)
                reteach = (data["suggestion"] or {}).get("kind") == "reteach"
                results.append({"section": a.section_id, "done": done, "total": total, "date": latest.date,
                                "reteach": reteach, "note": "1 idea to re-teach" if reteach else "On track"})
    tasks.sort(key=lambda t: t["period"])
    chapter = cur.chapters["science" if teacher.subject_id == "science" else "maths"]
    return {"teacher": teacher.model_dump(), "date_label": common.long_date(TODAY), "clock": clock,
            "tasks": tasks, "left": sum(not t["logged"] for t in tasks), "results": results, "progress": progress,
            "chapter": {"number": chapter["number"], "title": chapter["title"]}}


# ---- Step 1: teaching log ----
def card(cur: Curriculum, log: M.TeachingLog, subject: str, past: list[list[str]]) -> dict:
    chapter = cur.chapters[subject]
    leaf = cur.leaf_sections(subject)
    taught = [x for day in past for x in day]
    last = cur.number(max(taught, key=leaf.index)) if taught else None
    gap = ", ".join(cur.number(x) for x in log.gap_sections)
    return {"id": log.id, "status": log.status, "transcript": log.raw_transcript, "pages": log.pages,
            "chapter_number": chapter["number"],
            "sections": [common.section_view(cur, x) for x in log.sections_covered],
            "activities": [{k: cur.activities[x][k] for k in ("number", "title", "type", "what_happens")}
                           for x in log.activities_done],
            "examples": log.teacher_examples, "continuity": log.continuity,
            "gap_sections": [common.section_view(cur, x) for x in log.gap_sections],
            "continuity_line": CONTINUITY_LINES[log.continuity].format(last=last or "the start", gap=gap or "Kuch")}


def log_view(s: Session, cur: Curriculum, teacher_id: str, section_id: str) -> dict:
    a = common.assignment(s, teacher_id, section_id)
    past = common.history(s, a.id)
    log = common.log_on(s, a.id)
    last = common.section_view(cur, past[-1][-1]) if past else None
    if last:
        page = f" (p. {last['end_page']})" if last["end_page"] else ""
        ask = {"before": "Kal aap ", "bold": f"{last['number']} {last['short'].split(':')[0]}",
               "after": f"{page} tak the. Aaj {section_id} mein kya padhaya?"}
    else:
        ask = {"before": "", "bold": "", "after": f"Aaj {section_id} mein kya padhaya?"}
    if a.subject_id == "maths":
        sample = SAMPLE_LOGS["maths"].format(section=section_id)
    else:
        skipped = section_id == "7B" and common.meta(s).scenario == "skipped"
        sample = SAMPLE_LOGS["7B_skipped" if skipped else section_id]
    hw = common.homework_for(s, log.id)[0] if log else None
    return {"teacher": profile(s, teacher_id).model_dump(), "section": section_id, "subject": a.subject_id,
            "ask": ask, "sample": sample, "card": card(cur, log, a.subject_id, past) if log else None,
            "locked": bool(hw and hw.status != "draft"),
            "sections": [common.section_view(cur, x) for x in cur.leaf_sections(a.subject_id)]}


def _editable_log(s, assignment_id) -> M.TeachingLog | None:
    log = common.log_on(s, assignment_id)
    if log:
        hw, _ = common.homework_for(s, log.id)
        if hw and hw.status != "draft":
            raise conflict("Homework for this class has already been sent. Reset the demo to log it again.")
    return log


def parse_log(s: Session, cur: Curriculum, teacher_id: str, section_id: str, transcript: str) -> dict:
    a = common.assignment(s, teacher_id, section_id)
    log = _editable_log(s, a.id)
    parsed = llm.parse_log(cur, transcript, a.subject_id, section_id, profile(s, teacher_id))
    if parsed["intent"] == "question_or_other":
        return {"understood": False, "message": "Samajh nahi aaya. Topic ya page number bataiye."}
    log = log or M.TeachingLog(assignment_id=a.id, date=TODAY.isoformat())
    past = common.history(s, a.id)
    if parsed["intent"] == "no_class":
        continuity, gap = "revision", []
    else:
        continuity, gap = log_engine.continuity(cur, a.subject_id, past, parsed["sections_covered"])
    log.status, log.confirmed_at = "draft", None
    log.raw_transcript, log.pages = transcript.strip(), parsed["pages"]
    log.sections_covered, log.activities_done = parsed["sections_covered"], parsed["activities_done"]
    log.teacher_examples, log.continuity, log.gap_sections = parsed["teacher_examples"], continuity, gap
    s.add(log)
    s.flush()
    old_hw, old_items = common.homework_for(s, log.id)
    for row in old_items + ([old_hw] if old_hw else []):
        s.delete(row)
    return {"understood": True, "no_class": parsed["intent"] == "no_class", "log_id": log.id}


def get_log(s: Session, log_id: int) -> tuple[M.TeachingLog, M.Assignment]:
    log = common.get(s, M.TeachingLog, log_id, "Teaching log")
    return log, s.get(M.Assignment, log.assignment_id)


def confirm_log(s: Session, cur: Curriculum, log_id: int, continuity: str | None, sections: list[str] | None) -> dict:
    log, a = get_log(s, log_id)
    _editable_log(s, a.id)
    if sections is not None:
        unknown = set(sections) - set(cur.leaf_sections(a.subject_id))
        if unknown:
            raise missing("Section")
        log.sections_covered = sorted(sections, key=cur.leaf_sections(a.subject_id).index)
        _, log.gap_sections = log_engine.continuity(cur, a.subject_id, common.history(s, a.id), log.sections_covered)
    if continuity:
        log.continuity = continuity
        if continuity != "gap":
            log.gap_sections = []
    log.status = "confirmed" if log.sections_covered else "no_class"
    log.confirmed_at = common.now(s)
    s.add(log)
    s.flush()
    if a.subject_id == "science" and log.status == "no_class":
        s.add(M.Homework(teaching_log_id=log.id, status="none", approved_at=common.now(s), est_minutes=15))
        s.flush()
        notify.heads_up(s, a.section_id, 15, False)
    notify.tick(s, cur)
    return {"status": log.status, "section": a.section_id}


# ---- Step 2: homework ----
def _taught(s, log: M.TeachingLog) -> set[str]:
    return {x for day in common.history(s, log.assignment_id) for x in day} | set(log.sections_covered)


def _question_card(cur, qid: str, taught: set[str]) -> dict:
    q = cur.questions[qid]
    bank = cur.question_bank.get(qid, {})
    untaught = suggest_engine.untaught_sections(cur, qid, taught)
    names = [common.section_view(cur, x) for x in q["section_ids"]]
    warning = None
    if untaught:
        views = [common.section_view(cur, x) for x in untaught]
        warning = (f"Q{q['number']} {', '.join(v['short'].rstrip('?') for v in views).lower()} par hai "
                   f"({', '.join(v['number'] for v in views)}) — abhi padhaya nahi. Rakhein?")
    return {"key": qid, "source": "book", "question_id": qid, "number": q["number"], "page": q["page"],
            "section_label": f"{names[-1]['number']} {names[-1]['short'].split(':')[0]}", "text": q["stem_paraphrase"],
            "ask_label": bank.get("ask_label", "Asked as spoken"), "minutes": bank.get("minutes", 8), "warning": warning}


def homework_view(s: Session, cur: Curriculum, log_id: int) -> dict:
    log, a = get_log(s, log_id)
    if a.subject_id != "science":
        raise conflict("Maths is log-only in this prototype.")
    taught = _taught(s, log)
    found = suggest_engine.suggest(cur, taught, log.sections_covered)
    hw, items = common.homework_for(s, log.id)
    chosen = {i.question_id for i in items if i.source == "book"}
    if hw is None:
        defaults = [q for q in ("sci7.ch10.luol.q2", "sci7.ch10.luol.q4") if q in found["eligible"]]
        chosen = set(defaults or found["eligible"][:2])
    extra = [q for q in chosen if q not in found["eligible"]]
    cards = [{**_question_card(cur, q, taught), "selected": q in chosen} for q in found["eligible"][:4]]
    cards += [{**_question_card(cur, q, taught), "selected": True} for q in
              [x for x in found["eligible"][4:] if x in chosen] + sorted(extra)]
    own = [{"text": i.custom_text} for i in items if i.source == "teacher"]
    minutes = [c["minutes"] for c in cards if c["selected"]] + [5] * len(own)
    none = bool(hw and hw.status == "none")
    return {"log_id": log.id, "section": a.section_id, "teacher": profile(s, a.teacher_id).model_dump(),
            "status": hw.status if hw else "draft", "log_status": log.status, "questions": cards, "own": own,
            "hidden": [cur.questions[q]["number"] for q in found["hidden"] if q not in chosen],
            "none": none, "count": 0 if none else len(minutes),
            "minutes": suggest_engine.estimate([] if none else minutes), "families": len(common.roster(s, a.section_id)),
            "sample_own": SAMPLE_OWN_QUESTION}


def save_homework(s: Session, cur: Curriculum, log_id: int, question_ids: list[str], own: list[str],
                  none: bool, send: bool) -> dict:
    log, a = get_log(s, log_id)
    if a.subject_id != "science":
        raise conflict("Maths is log-only in this prototype.")
    if log.status != "confirmed":
        raise conflict("Confirm the teaching log first.")
    if any(q not in cur.questions or cur.questions[q].get("set_kind") != "lets_enhance" for q in question_ids):
        raise missing("Question")
    hw, items = common.homework_for(s, log.id)
    if hw and hw.status != "draft":
        raise conflict("Homework has already been sent.")
    hw = hw or M.Homework(teaching_log_id=log.id)
    s.add(hw)
    s.flush()
    for row in items:
        s.delete(row)
    own = [t.strip() for t in own if t.strip()]
    for order, qid in enumerate(question_ids):
        s.add(M.HomeworkItem(homework_id=hw.id, source="book", question_id=qid, order=order))
    for order, text in enumerate(own, len(question_ids)):
        from ..engines.homework import custom_item

        s.add(M.HomeworkItem(homework_id=hw.id, source="teacher", custom_text=text, order=order,
                             keywords=custom_item(text)["keywords"]))
    empty = none or not (question_ids or own)
    minutes = [] if empty else [cur.question_bank.get(q, {}).get("minutes", 8) for q in question_ids] + [5] * len(own)
    hw.est_minutes = suggest_engine.estimate(minutes)
    hw.status = "draft"
    if send:
        hw.status = "none" if empty else "assigned"
        hw.approved_at = common.now(s)
    elif none:
        hw.status = "draft"
    s.add(hw)
    s.flush()
    if send:
        notify.heads_up(s, a.section_id, hw.est_minutes, hw.status == "assigned")
        notify.tick(s, cur)
    return {"status": hw.status, "minutes": hw.est_minutes}


def add_by_voice(s: Session, cur: Curriculum, log_id: int, spoken: str) -> dict:
    """'Q5 bhi de do' picks book questions; anything else becomes the teacher's own question."""
    view = homework_view(s, cur, log_id)
    chosen = [q["question_id"] for q in view["questions"] if q["selected"]]
    own = [o["text"] for o in view["own"]]
    refs = suggest_engine.question_refs(cur, spoken)
    if refs:
        chosen += [q for q in refs if q not in chosen]
    else:
        own.append(spoken)
    save_homework(s, cur, log_id, chosen, own, False, False)
    return {"added": refs or [spoken]}


# ---- report and class page ----
def _latest_reported(s, assignment_id: str, clock: str) -> M.TeachingLog | None:
    ready = [x for x in common.logs(s, assignment_id) if x.status == "confirmed" and common.report_time(x.date) <= clock]
    return ready[-1] if ready else None


def _report_data(s, cur, a: M.Assignment, log: M.TeachingLog) -> dict:
    students = common.roster(s, a.section_id)
    rows = {r.student_id: r for r in s.exec(select(M.StudentDay).where(M.StudentDay.date == log.date))}
    new = cur.concepts_for(log.sections_covered)
    past = common.history(s, a.id, log.date)
    carried = [c for c in cur.concepts_for(past[-1]) if c not in new] if past else []
    day = common.date.fromisoformat(log.date)
    days = []
    for student in students:
        row = rows.get(student.id)
        days.append({"name": student.name.split()[0], "done": bool(row and row.state == "done"),
                     "pct": (row.understanding_pct or 0) if row else 0, "levels": row.concept_levels if row else {},
                     "misconceptions": row.misconceptions if row else [],
                     "streak": common.student_streak(s, student.id, day)})
    leaf = cur.leaf_sections(a.subject_id)
    taught = _taught(s, log)
    furthest = max((leaf.index(x) for x in taught if x in leaf), default=-1)
    following = leaf[furthest + 1] if furthest + 1 < len(leaf) else None
    seen = {c for d in days for c in d["levels"]}
    return report_engine.build(cur, days, [c for c in new + carried if c in seen], log.sections_covered,
                               following, log.teacher_examples)


def report(s: Session, cur: Curriculum, teacher_id: str, section_id: str) -> dict:
    a = common.assignment(s, teacher_id, section_id)
    if a.subject_id != "science":
        raise conflict("Maths is log-only in this prototype.")
    clock = common.now(s)
    log = _latest_reported(s, a.id, clock)
    if not log:
        return {"ready": False, "section": section_id}
    arrives = common.datetime.fromisoformat(common.report_time(log.date))
    nudged = s.exec(select(M.Notification).where(M.Notification.kind == "nudge")).first()
    return {"ready": True, "section": section_id, "log_id": log.id, "choice": log.next_step_choice,
            "arrived": arrives.strftime("%a %-d %b · 8:00 AM").upper(),
            "set_on": common.datetime.fromisoformat(log.date).strftime("%a %-d %b"),
            "chapter_number": cur.chapters["science"]["number"],
            "reminded": bool(nudged) and log.date == TODAY.isoformat(), **_report_data(s, cur, a, log)}


def choose_next(s: Session, log_id: int, choice: str) -> dict:
    log, _ = get_log(s, log_id)
    log.next_step_choice = choice
    s.add(log)
    return {"choice": choice}


def class_page(s: Session, cur: Curriculum, teacher_id: str, section_id: str) -> dict:
    a = common.assignment(s, teacher_id, section_id)
    all_logs = [x for x in common.logs(s, a.id) if x.status != "draft"]
    leaf = cur.leaf_sections(a.subject_id)
    when: dict[str, list] = {}
    for log in all_logs:
        for sec in log.sections_covered:
            when.setdefault(sec, []).append(common.date.fromisoformat(log.date))
    furthest = max((leaf.index(x) for x in when if x in leaf), default=-1)
    chapter_map = []
    for index, sec in enumerate(leaf):
        dates = sorted(set(when.get(sec, [])))
        label = "" if not dates else dates[0].strftime("%a %-d") if len(dates) == 1 else \
            f"{dates[0].strftime('%a')}–{dates[-1].strftime('%a')}"
        status = "done" if dates else "next" if index == furthest + 1 else "skipped" if index < furthest else "todo"
        chapter_map.append({**common.section_view(cur, sec), "status": status,
                            "when": label or {"next": "Next", "skipped": "Skipped"}.get(status, "")})
    clock = common.now(s)
    recent = []
    for log in all_logs[-5:]:
        numbers = [cur.number(x) for x in log.sections_covered]
        what = "No class" if not numbers else numbers[0] if len(numbers) == 1 else f"{numbers[0]}–{numbers[-1]}"
        if log.activities_done and len(numbers) == 1:
            what += f" · Activity {cur.activities[log.activities_done[0]]['number']}"
        done, total = _completion(s, a.section_id, log.date)
        known = a.subject_id == "science" and (log.date < TODAY.isoformat() or common.report_time(log.date) <= clock or done)
        recent.append({"day": common.day_label(log.date), "what": what,
                       "tag": "NO CLASS" if log.status == "no_class" else log.continuity.upper(),
                       "done": f"{done}/{total}" if known else "—" if a.subject_id == "maths" else "tonight"})
    chapter = cur.chapters[a.subject_id]
    return {"teacher": profile(s, teacher_id).model_dump(), "section": section_id, "subject": a.subject_id,
            "students": len(common.roster(s, section_id)), "chapter": chapter, "map": chapter_map,
            "done": sum(m["status"] == "done" for m in chapter_map), "recent": recent,
            "needs_word": _needs_word(s, cur, a) if a.subject_id == "science" else [],
            "classes": [x.section_id for x in _assignments(s, teacher_id)]}


def _needs_word(s, cur, a: M.Assignment) -> list[dict]:
    """The two children who most need attention: most missed days, then a freshly broken streak."""
    recent = [x.date for x in common.logs(s, a.id) if x.date < TODAY.isoformat()][-5:]
    found = []
    for student in common.roster(s, a.section_id):
        done = {r.date for r in s.exec(select(M.StudentDay).where(M.StudentDay.student_id == student.id,
                                                                  M.StudentDay.state == "done"))}
        missed = sum(d not in done for d in recent)
        if not missed:
            continue
        broke = recent[-1] not in done and recent[-2] in done
        weak = s.exec(select(M.ConceptMastery).where(M.ConceptMastery.student_id == student.id,
                                                     M.ConceptMastery.level <= 1)).all()
        names = [cur.label(m.concept_id) for m in sorted(weak, key=lambda m: m.level)[:2] if m.concept_id in cur.bank]
        reason = f"missed homework {missed} of {len(recent)} days" if missed > 1 else "streak just broke"
        found.append((-missed, not broke, student.id not in ("aman", "sana"), student.roll,
                      {"id": student.id, "name": student.name.split()[0], "reason": reason, "weak": names}))
    return [item[-1] for item in sorted(found, key=lambda f: f[:4])[:2]]


def whatsapp(s: Session, teacher_id: str) -> dict:
    teacher = profile(s, teacher_id)
    rows = s.exec(select(M.Notification).where(M.Notification.to == "teacher", M.Notification.recipient_id == teacher_id,
                                               M.Notification.created_at <= common.now(s))
                  .order_by(M.Notification.created_at, M.Notification.id))
    return {"teacher": teacher.model_dump(), "messages": [r.model_dump() for r in rows]}
