"""Deterministic school, timetable and five school days of history."""
import random

from sqlmodel import Session

from . import models as M
from .engines import call as call_engine
from .engines import run as run_engine
from .engines.curriculum import Curriculum
from .world import HISTORY_DAYS, NO_CLASS_DAY, SCHOOL_NAME, TODAY, at

S, A, C, L = "sci7.ch10.s", "sci7.ch10.act", "sci7.ch10.c", "sci7.ch10.luol.q"

GIRLS = ("Anjali Kavita Neha Priya Sunita Rekha Pinky Khushboo Nisha Shivani Roshni Mamta Sapna Jyoti Arti Komal "
         "Seema Divya Payal Shabnam Rubina Gudiya Muskan Preeti Suman Kajal Archana Meena Pallavi Farheen Soni Renu").split()
BOYS = ("Rahul Vikas Sandeep Deepak Manoj Ajay Vivek Suraj Pankaj Arjun Rohit Sachin Nitin Faizan Gaurav Karan Mohit "
        "Ankit Sumit Prince Aditya Shubham Irfan Alok Dinesh Golu Himanshu Naveen Salman Rajesh Vishal Abhishek").split()
SURNAMES = ("Yadav Kumar Singh Gupta Verma Sharma Prasad Nishad Chauhan Maurya Ansari Khan Pandey Mishra Rajbhar "
            "Sahani Jaiswal Tiwari Paswan Kushwaha").split()
FATHERS = "Suresh Ramesh Mahesh Dinanath Shivkumar Ramlal Harish Kamlesh Santosh Munna".split()
MOTHERS = "Sunita Geeta Kiran Usha Shanti Rekha Phoolmati Savitri".split()

# The three heroes, plus three 7B classmates who appear in the "didn't finish" list.
NAMED_7B = [
    ("riya", "Riya Yadav", "f", 0.62, "riya", ("Suresh", "Papa")),
    ("aman", "Aman Kumar", "m", 0.22, "aman", ("Rajkumar", "Papa")),
    ("pooja", "Pooja Singh", "f", 0.93, "pooja", ("Meera", "Mummy")),
    ("ravi", "Ravi Prasad", "m", 0.40, "aman", ("Mahesh", "Papa")),
    ("sana", "Sana Ansari", "f", 0.45, "aman", ("Shabana", "Mummy")),
    ("imran", "Imran Khan", "m", 0.38, "aman", ("Salim", "Papa")),
]
SKIPPERS_7B = ("ravi", "sana", "imran")
# History completion counts (out of 30), Tue 24 .. Sat 28.
DONE_COUNTS = {"7B": [28, 27, 25, 27, 27], "7A": [29, 28, 27, 26, 27]}
HERO_MISSES = {"riya": set(), "pooja": set(), "aman": {2, 3, 4}, "sana": {4}}


def _logs(section: str) -> list[dict]:
    """Science history for one section."""
    ten_one = {"sections": [S + "10_1"], "activities": [A + "10_1"], "continuity": "continues",
               "custom": ["Ghar mein paudhe ko kya kya chahiye?", "Dhoop aur paani kyun zaroori hain?"]}
    starch = {"sections": [S + "10_2_1"], "activities": [A + "10_2"], "continuity": "continues"}
    again = {"sections": [S + "10_2_1"], "activities": [], "continuity": "revision", "questions": [L + "4"]}
    patches = {"sections": [S + "10_2_1"], "activities": [A + "10_3"], "continuity": "continues", "questions": [L + "6"]}
    if section == "7B":
        patches["questions"] = [L + "4"]
        again["questions"] = [L + "6"]
    return [ten_one, starch, again, {"no_class": True}, patches]


def populate(s: Session, cur: Curriculum) -> None:
    rng = random.Random(30112026)
    s.add(M.School(id="gcv", name=SCHOOL_NAME))
    for sec in ("7A", "7B"):
        s.add(M.ClassSection(id=sec, school_id="gcv"))
    s.add(M.Subject(id="science", name="Science", chapter_id="sci7.ch10"))
    s.add(M.Subject(id="maths", name="Maths", chapter_id="math7.ch8"))
    s.add(M.Teacher(id="sharma", name="Mrs Sharma", honorific="Sharma ji", subject_id="science"))
    s.add(M.Teacher(id="verma", name="Mr Verma", honorific="Verma ji", subject_id="maths"))
    times = {2: "09:35", 3: "10:20", 4: "11:25", 5: "12:10"}
    for teacher, subject, slots in (("sharma", "science", {"7A": 3, "7B": 5}), ("verma", "maths", {"7A": 2, "7B": 4})):
        for sec, number in slots.items():
            aid = f"{teacher}-{sec}"
            s.add(M.Assignment(id=aid, teacher_id=teacher, section_id=sec, subject_id=subject))
            for day in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat"):
                s.add(M.Period(section_id=sec, day=day, number=number, start=times[number], assignment_id=aid))

    students = _students(s, rng)
    _science_history(s, cur, students, rng)
    _maths_history(s)
    _today_7a(s, cur)
    s.add(M.Notification(key="tnudge:sharma", to="teacher", recipient_id="sharma", kind="teacher_nudge",
                         text="Namaste Sharma ji 🙏 Aaj 2 classes log karni hain", link="/teacher/sharma",
                         created_at=at(TODAY, "14:00")))
    s.add(M.Notification(key="tnudge:verma", to="teacher", recipient_id="verma", kind="teacher_nudge",
                         text="Namaste Verma ji 🙏 Aaj 2 classes log karni hain", link="/teacher/verma",
                         created_at=at(TODAY, "14:00")))
    s.add(M.Notification(key="treport:sharma:2026-11-28", to="teacher", recipient_id="sharma", kind="teacher_report",
                         text="Namaste Sharma ji 🙏 Report ready: Saturday ka homework", link="/teacher/sharma/report/7B",
                         created_at=at(TODAY, "08:00")))
    s.add(M.SandboxMeta())


def _students(s, rng) -> list[M.Student]:
    out, used = [], {n for _, n, *_ in NAMED_7B}
    girls, boys = rng.sample(GIRLS, len(GIRLS)), rng.sample(BOYS, len(BOYS))

    def fresh(pool):
        first = pool.pop()
        name = f"{first} {rng.choice(SURNAMES)}"
        while name in used:
            name = f"{first} {rng.choice(SURNAMES)}"
        used.add(name)
        return name

    for sec in ("7A", "7B"):
        rows = list(NAMED_7B) if sec == "7B" else []
        while len(rows) < 30:
            gender = "f" if len(rows) % 2 else "m"
            ability = round(rng.uniform(0.35, 0.95), 2)
            persona = "pooja" if ability > 0.8 else "aman" if ability < 0.45 else "riya"
            name = fresh(girls if gender == "f" else boys)
            dad = rng.random() < 0.7
            guardian = (rng.choice(FATHERS if dad else MOTHERS), "Papa" if dad else "Mummy")
            rows.append((f"s{sec.lower()}_{len(rows) + 1:02d}", name, gender, ability, persona, guardian))
        for roll, (sid, name, gender, ability, persona, (gname, relation)) in enumerate(rows, 1):
            student = M.Student(id=sid, name=name, section_id=sec, roll=roll, gender=gender, ability=ability, persona=persona)
            out.append(student)
            s.add(student)
            n = len(out)
            s.add(M.Guardian(id=f"g_{sid}", student_id=sid, name=f"{gname} ji", relation=relation,
                             phone=f"+91-90000-000{n:02d}", reads_text=sid not in ("pooja",) and n % 7 == 0))
    return out


def _science_history(s, cur, students, rng):
    for section in ("7A", "7B"):
        roster = [x for x in students if x.section_id == section]
        logs = _logs(section)
        taught: list[str] = []
        missed_by_day = []
        for index, (day, spec) in enumerate(zip(HISTORY_DAYS, logs)):
            if spec.get("no_class"):
                s.add(M.TeachingLog(assignment_id=f"sharma-{section}", date=day.isoformat(), status="no_class",
                                    raw_transcript="Aaj test tha.", confirmed_at=at(day, "14:00"), continuity="revision"))
            else:
                log = M.TeachingLog(assignment_id=f"sharma-{section}", date=day.isoformat(), status="confirmed",
                                    sections_covered=spec["sections"], activities_done=spec["activities"],
                                    continuity=spec["continuity"], confirmed_at=at(day, "14:00"))
                s.add(log)
                s.flush()
                items = [("book", q, None) for q in spec.get("questions", [])] + [("teacher", None, t) for t in spec.get("custom", [])]
                hw = M.Homework(teaching_log_id=log.id, status="assigned" if items else "none",
                                approved_at=at(day, "14:05"), est_minutes=25 if items else 15)
                s.add(hw)
                s.flush()
                for order, (source, qid, text) in enumerate(items):
                    s.add(M.HomeworkItem(homework_id=hw.id, source=source, question_id=qid, custom_text=text, order=order))
                taught += [c for c in cur.concepts_for(spec["sections"]) if c not in taught]

            # Who skipped: fixed pupils first, then fill to the day's completion count.
            skip_count = 30 - DONE_COUNTS[section][index]
            skip = [x.id for x in roster if index in HERO_MISSES.get(x.id, set())]
            pool = [x.id for x in roster if x.id not in skip and x.id not in ("riya", "pooja", "aman", "sana")]
            rng.shuffle(pool)
            if index == 4:  # Saturday: keep the "didn't finish" regulars on a streak break
                pool.sort(key=lambda i: i not in SKIPPERS_7B)
            skip += pool[: max(0, skip_count - len(skip))]
            missed_by_day.append(set(skip))
            for student in roster:
                done = student.id not in missed_by_day[index]
                levels = {c: _level(student, rng) for c in taught} if done else {}
                pct = call_engine.score([{"weight": 1, "credit": {0: 0, 1: .35, 2: .6, 3: .8, 4: 1}[v]} for v in levels.values()]) if done else None
                s.add(M.StudentDay(student_id=student.id, date=day.isoformat(), state="done" if done else "not_started",
                                   understanding_pct=pct, concept_levels=levels, simulated=True,
                                   height=int(student.ability * 14) if done else 0,
                                   finished_at=at(day, "19:30") if done else None))
        for student in roster:
            for concept in taught:
                level = {"riya": {C + "1": 3, C + "2": 3, C + "3": 2}, "aman": {C + "1": 1, C + "2": 1, C + "3": 0},
                         "pooja": {C + "1": 4, C + "2": 4, C + "3": 4}}.get(student.id, {}).get(concept)
                level = _level(student, rng) if level is None else level
                last = HISTORY_DAYS[-1]
                due = TODAY if concept.endswith(".c1") else run_engine.next_due(last, level)
                s.add(M.ConceptMastery(student_id=student.id, concept_id=concept, level=level,
                                       last_seen=last.isoformat(), due_on=due.isoformat()))


def _level(student, rng) -> int:
    return max(0, min(4, int(student.ability * 4 + rng.uniform(-0.6, 1.1))))


def _maths_history(s):
    for section in ("7A", "7B"):
        for day in HISTORY_DAYS:
            quiet = day == NO_CLASS_DAY
            s.add(M.TeachingLog(assignment_id=f"verma-{section}", date=day.isoformat(),
                                status="no_class" if quiet else "confirmed", confirmed_at=at(day, "13:00"),
                                sections_covered=[] if quiet else ["math7.ch8.s8_1"],
                                continuity="revision" if day.day > 24 else "continues"))


def _today_7a(s, cur):
    """7A is one step ahead: already logged and sent today."""
    log = M.TeachingLog(assignment_id="sharma-7A", date=TODAY.isoformat(), status="confirmed",
                        sections_covered=[S + "10_2_2", S + "10_2_3"], activities_done=[A + "10_4", A + "10_5"],
                        teacher_examples=["patta ek rasoi hai"], pages="143-146", continuity="continues",
                        raw_transcript="7A mein air wala part aur equation karaya, page 143 se 146.",
                        confirmed_at=at(TODAY, "10:58"))
    s.add(log)
    s.flush()
    hw = M.Homework(teaching_log_id=log.id, status="assigned", approved_at=at(TODAY, "11:00"), est_minutes=30)
    s.add(hw)
    s.flush()
    for order, number in enumerate((2, 4)):
        s.add(M.HomeworkItem(homework_id=hw.id, source="book", question_id=f"{L}{number}", order=order))
