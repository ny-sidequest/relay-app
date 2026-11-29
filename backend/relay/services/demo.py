"""The guided demo: nine scenes, six scenarios, all driven by the same services a user calls."""
from sqlmodel import Session

from ..engines.curriculum import Curriculum
from ..providers import llm
from ..world import CLOCKS, SAMPLE_LOGS, SAMPLE_OWN_QUESTION, TODAY, at
from . import common, notify, student, teacher

L = "sci7.ch10.luol.q"
LABELS = ["Problem", "2:00 PM", "Homework", "4:00 PM", "Phone free", "Same sitting", "9:00 PM", "Next day 8 AM", "Recap"]
SCENARIOS = ("normal", "skipped", "no_homework", "struggling", "no_response", "untaught")
LAST = len(LABELS) - 1
PHONE_FREE = at(TODAY, "19:00")  # when the family phone frees up in the story


def hero(s: Session) -> str:
    return "aman" if common.meta(s).scenario == "struggling" else "riya"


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
    if items:
        questions = [i.question_id for i in items if i.source == "book"]
        own, none = [i.custom_text for i in items if i.source == "teacher"], False
    else:
        questions, own, none = picks(s)
    if send:  # drop anything untaught, as the warning suggests
        taught = teacher._taught(s, row)
        questions = [q for q in questions if set(cur.questions[q]["section_ids"]) <= taught]
    teacher.save_homework(s, cur, row.id, questions, own, none, send)


def teach(s: Session, cur: Curriculum, section: str) -> None:
    homework(s, cur, True, section)


def _advance_clock(s: Session, cur: Curriculum, key: str) -> None:
    _advance_clock_to(s, cur, CLOCKS[key])


def _advance_clock_to(s: Session, cur: Curriculum, when: str) -> None:
    """The demo clock only moves forward."""
    meta = common.meta(s)
    if meta.clock < when:
        meta.clock = when
        s.add(meta)
        s.flush()
    notify.tick(s, cur)


def _play(s: Session, cur: Curriculum, who: str, until_call_ends: bool = False, run_questions: int | None = None) -> None:
    """Act as the child, using sample answers."""
    student.start_session(s, cur, who)
    for _ in range(60):
        view = student.view(s, cur, who)
        state, day = view["state"], view["day_id"]
        if state == "done":
            return
        if state == "leg1":
            if not view["call"]["done"]:
                student.call_turn(s, cur, day, view["call"]["sample"])
            elif until_call_ends:
                return
            else:
                student.advance(s, cur, day)
        elif state == "leg2":
            if view["homework"]["item"]["status"] == "done":
                student.advance(s, cur, day)
            else:
                student.homework_answer(s, cur, day, view["homework"]["sample"])
        else:
            if run_questions is not None and view["run"]["asked"] >= run_questions:
                return
            student.run_answer(s, cur, day, view["run"]["sample"])


def act(s: Session, cur: Curriculum, scene: int) -> None:
    """Perform one scene's action. Safe to repeat."""
    with llm.keyless():
        _act(s, cur, scene)


def _act(s: Session, cur: Curriculum, scene: int) -> None:
    scenario, who = common.meta(s).scenario, hero(s)
    if is_done(s, cur, scene):
        return
    if scene == 1:
        log(s, cur)
    elif scene == 2:
        homework(s, cur, send=scenario != "untaught")
    elif scene == 3:
        homework(s, cur, send=True)
        _advance_clock(s, cur, "16:00")
    elif scene == 4:
        if scenario == "no_response":
            _advance_clock(s, cur, "20:00")
            return
        _advance_clock_to(s, cur, PHONE_FREE)
        if scenario == "no_homework":
            _play(s, cur, who, run_questions=3)
        else:
            _play(s, cur, who, until_call_ends=True)
    elif scene == 5:
        _play(s, cur, who)
    elif scene == 6:
        _advance_clock(s, cur, "21:00")
    elif scene == 7:
        _advance_clock(s, cur, "next")


def is_done(s: Session, cur: Curriculum, scene: int) -> bool:
    meta = common.meta(s)
    row = common.log_on(s, "sharma-7B")
    hw, items = common.homework_for(s, row.id) if row else (None, [])
    sent = bool(hw and hw.status != "draft") or bool(row and row.status == "no_class")
    day = common.student_day(s, hero(s))
    day = None if day and day.simulated else day
    if scene == 1:
        return row is not None
    if scene == 2:
        return sent or (meta.scenario == "untaught" and any(i.question_id == L + "5" for i in items))
    if scene == 3:
        return sent and meta.clock >= CLOCKS["16:00"]
    if scene == 4:
        if meta.scenario == "no_response":
            return meta.clock >= CLOCKS["20:00"]
        if not day or day.state == "not_started":
            return False
        if meta.scenario == "no_homework":
            return day.state == "done" or day.progress["run"]["asked"] >= 3
        return day.state != "leg1" or day.progress["call"]["done"]
    if scene == 5:
        return bool(day and day.state == "done")
    if scene == 6:
        return meta.clock >= CLOCKS["21:00"]
    if scene == 7:
        return meta.clock >= CLOCKS["next"]
    return True


def goto(s: Session, cur: Curriculum, scene: int) -> None:
    """Jump to a scene, first completing everything before it."""
    for earlier in range(1, scene):
        act(s, cur, earlier)
    meta = common.meta(s)
    meta.scene = scene
    s.add(meta)


def _story(s: Session, cur: Curriculum, scene: int, done: bool) -> tuple[str, str]:
    """(headline, narration) for a scene, using what actually happened in this sandbox."""
    scenario, who = common.meta(s).scenario, hero(s)
    name = "Aman" if who == "aman" else "Riya"
    their = "his" if who == "aman" else "her"
    row = common.log_on(s, "sharma-7B")
    hw = common.homework_for(s, row.id)[0] if row else None
    minutes = hw.est_minutes if hw else None
    day = common.student_day(s, who)
    day = None if day and day.simulated else day
    pct = day.understanding_pct if day else None

    if scene == 0:
        return ("Two kids. Same class, same teacher, same book.",
                "One goes home to a parent who asks \"aaj kya padha?\" The other goes home to parents who never studied. "
                "Relay is that parent.")
    if scene == 1:
        extra = " Today she skips a section, and Relay notices: \"10.2.2 chhoot gaya?\"" if scenario == "skipped" else \
            " Relay maps it to Ch 10 sections, pages and demos, and checks it continues from last time."
        return "Sharma ji logs 7B by voice", "A WhatsApp nudge opens her task. She speaks for 20 seconds." + extra
    if scene == 2:
        if scenario == "no_homework":
            return "No homework today", "She taps \"No homework today\". Children still get a Relay Run on what they learnt."
        if scenario == "untaught":
            return ("Relay catches an untaught question",
                    "She also asks for Q5, on respiration. 7B has not studied it, so Relay warns her before anything is sent.")
        return ("She approves tonight's homework",
                "Relay suggests book questions only from topics already taught. She ticks two, adds one by voice, and sends.")
    if scene == 3:
        lead = "She removes Q5 and sends. " if scenario == "untaught" else ""
        ask = f"\"{name} ko aaj {minutes} minute phone chahiye, jab bhi free hon de dijiye.\"" if minutes else \
            "How long the child needs the phone, whenever it is free."
        return f"{name}'s parent hears it as a voice note", f"{lead}No reading, no reply needed: {ask}"
    if scene == 4:
        if scenario == "no_response":
            return "8 PM: still not started", f"{name}'s homework is waiting, so Relay sends one gentle reminder. No blame, no reply needed."
        if scenario == "no_homework":
            return (f"{name} starts a Relay Run", "No homework from Ma'am, so tonight is a short adaptive run in English.")
        found = f" It estimates {pct}% of today's lesson understood, concept by concept." if pct is not None else \
            " Relay checks what the child says against what Sharma ji taught today."
        return f"{name} taps Start Science homework", f"Leg 1 is a baat-cheet in {their} own language.{found}"
    if scene == 5:
        batons = f" Result: {day.height} batons." if day and day.state == "done" else ""
        if scenario == "no_homework":
            return "The run adapts", f"Correct answers climb, misses bring a story and an easier rung.{batons}"
        lead = f"The phone is free now, so {name} does all three legs. " if scenario == "no_response" else ""
        return ("Leg 2 and 3, in English", f"{lead}Ma'am's homework, answered by voice in English. A wrong answer gets a short "
                                           f"story using the teacher's own example. Then a Relay Run that climbs or steps down.{batons}")
    if scene == 6:
        return ("The parent gets the day-end summary",
                "It arrives as soon as the work is finished, or at 9 PM at the latest: done or not, how well it landed in plain words, one thing to praise, and the streak. "
                "The parent knows, without reading a word.")
    if scene == 7:
        if done:
            data = teacher.report(s, cur, "sharma", "7B")
            if data["ready"] and data["bars"]:
                weakest = data["bars"][-1]
                return ("Sharma ji sees the whole class",
                        f"{data['finished']}/{data['total']} finished. {data['total'] - weakest['understood']} missed "
                        f"\"{weakest['label']}\". Relay suggests the next step before the next lesson.")
        return "Sharma ji sees the whole class", "Next morning, a report: who finished, who understood what, and what to do next."
    return ("Everyone carries their leg of the relay",
            "Teacher logs. Parent knows. Child practises what was missed. 6.37 crore children study in Classes 6–8.")


def state(s: Session, cur: Curriculum) -> dict:
    meta = common.meta(s)
    scene, who, scenario = meta.scene, hero(s), meta.scenario
    done = is_done(s, cur, scene)
    name = "Aman" if who == "aman" else "Riya"
    guardian = notify.guardian_of(s, who)

    if scene == 0:
        teacher_route = "/wa/teacher/sharma"
    elif scene == 1:
        teacher_route = "/teacher/sharma/log/7B"
    elif scene == 2:
        teacher_route = "/teacher/sharma/homework/7B"
    elif scene < 7:
        teacher_route = "/teacher/sharma"
    else:
        teacher_route = "/teacher/sharma/report/7B" if done else "/wa/teacher/sharma"

    home = f"/student/{who}"
    day = common.student_day(s, who)
    started = bool(day and not day.simulated and day.state != "not_started")
    after_four = scene > 4 or (scene == 4 and done)
    student_route = f"{home}/{'run' if scene >= 5 else 'call'}" if started and after_four else home

    active = {0: "all", 1: "teacher", 2: "teacher", 3: "parent", 4: "student", 5: "student", 6: "parent",
              7: "teacher", 8: "all"}[scene]
    if scene == 4 and scenario == "no_response":
        active = "parent"
    who_label = {"teacher": "Teacher", "parent": "Parent", "student": "Student", "all": ""}[active]
    headline, narration = _story(s, cur, scene, done)
    kicker = " · ".join(x for x in (f"Scene {scene} of {LAST}", LABELS[scene], who_label) if x)
    labels = list(LABELS)
    if scenario == "no_response":
        labels[4] = "8:00 PM"
    return {"scene": scene, "labels": labels, "kicker": kicker, "headline": headline, "narration": narration,
            "done": done, "scenario": scenario, "active": active, "clock": meta.clock,
            "phones": [
                {"key": "teacher", "role": "Teacher", "where": "Sharma ji · portal", "route": teacher_route},
                {"key": "student", "role": "Student", "where": f"{name} · 7B", "route": student_route},
                {"key": "parent", "role": "Parent", "where": f"{guardian.relation} · WhatsApp",
                 "route": f"/parent/{guardian.id}?text=1"},
            ]}
