"""Sample-data actions for the guided demo."""
from sqlmodel import Session

from ..engines.curriculum import Curriculum
from ..world import SAMPLE_LOGS, SAMPLE_OWN_QUESTION
from . import common, teacher

L = "sci7.ch10.luol.q"


def picks(s: Session) -> tuple[list[str], list[str], bool]:
    """(book questions, own questions, no homework) Sharma ji chooses in the current scenario."""
    scenario = common.meta(s).scenario
    if scenario == "no_homework":
        return [], [], True
    questions = [L + "4", L + "2"] + ([L + "5"] if scenario == "untaught" else [])
    return questions, [SAMPLE_OWN_QUESTION], False


def log(s: Session, cur: Curriculum, section: str = "7B") -> None:
    if common.log_on(s, f"sharma-{section}"):
        return
    key = "7B_skipped" if section == "7B" and common.meta(s).scenario == "skipped" else section
    teacher.parse_log(s, cur, "sharma", section, SAMPLE_LOGS[key])


def homework(s: Session, cur: Curriculum, send: bool = True, section: str = "7B") -> None:
    """Confirm the log and send (or draft) tonight's homework. Respects what the judge already did."""
    log(s, cur, section)
    row = common.log_on(s, f"sharma-{section}")
    if row.status == "draft":
        teacher.confirm_log(s, cur, row.id, None, None)
    hw, items = common.homework_for(s, row.id)
    if row.status != "confirmed" or (hw and hw.status != "draft"):
        return
    allowed = teacher.homework_view(s, cur, row.id)["hidden"]
    if items:
        questions = [i.question_id for i in items if i.source == "book"]
        own, none = [i.custom_text for i in items if i.source == "teacher"], False
    else:
        questions, own, none = picks(s)
    if send:  # drop anything untaught, as the warning suggests
        blocked = {f"{L}{n}" for n in allowed}
        taught = teacher._taught(s, row)
        questions = [q for q in questions if q not in blocked
                     and all(sec in taught for sec in cur.questions[q]["section_ids"])]
    teacher.save_homework(s, cur, row.id, questions, own, none, send)


def teach(s: Session, cur: Curriculum, section: str) -> None:
    homework(s, cur, True, section)
