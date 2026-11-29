"""Leg 3, Relay Run: an adaptive ladder (rungs r1 to r4) in English."""
import copy
from datetime import date, timedelta

from . import text as T
from .curriculum import Curriculum

MIN_QUESTIONS, MAX_QUESTIONS = 6, 8
DUE_DAYS = {0: 1, 1: 1, 2: 2, 3: 4, 4: 7}
TITLES = [(14, "Relay Star"), (8, "Patta Expert"), (4, "Patta Explorer"), (0, "Naya Dhaavak")]


def start_rung(level: int) -> int:
    return 1 if level <= 1 else 2 if level == 2 else 3


def start(cur: Curriculum, today_levels: dict[str, int], due_levels: dict[str, int]) -> dict:
    """today_levels: concept -> call level. due_levels: spaced-review concept -> mastery level.

    Equal levels keep the order of `today_levels`, so callers list today's new concepts first.
    """
    order = list(cur.concepts).index
    gaps = sorted((c for c, lvl in today_levels.items() if lvl < 4 and c in cur.bank), key=today_levels.get)
    review = sorted((c for c in due_levels if c not in today_levels and c in cur.bank), key=lambda c: (due_levels[c], order(c)))
    queue = [{"concept_id": c, "kind": "gap", "start": start_rung(today_levels[c])} for c in gaps]
    queue += [{"concept_id": c, "kind": "review", "start": start_rung(due_levels[c])} for c in review]
    reserve = [c for c, lvl in today_levels.items() if lvl >= 4 and c in cur.bank]
    state = {"queue": queue, "reserve": reserve, "index": -1, "asked": 0, "results": {}, "done": False,
             "padded": False, "last": None, "rung": 1, "misses": 0, "english_nudge": False}
    _next_concept(cur, state)
    return state


def _next_concept(cur, state):
    state["index"] += 1
    if state["index"] >= len(state["queue"]) and state["asked"] < MIN_QUESTIONS and not state["padded"]:
        state["padded"] = True
        queued = {q["concept_id"] for q in state["queue"]}
        extra = [{"concept_id": c, "kind": "stretch", "start": 4} for c in state["reserve"] if c not in queued]
        extra += [{"concept_id": c, "kind": "stretch", "start": r["height"] + 1}
                  for c, r in state["results"].items() if 0 < r["height"] < 4]
        # Strong children may only have mastered concepts: climb them from r3.
        if state["asked"] + len(extra) < MIN_QUESTIONS:
            extra += [{"concept_id": c, "kind": "stretch", "start": 3} for c in state["reserve"]]
        state["queue"] += extra
    if state["index"] >= len(state["queue"]) or state["asked"] >= MAX_QUESTIONS:
        state["done"] = True
        return
    entry = state["queue"][state["index"]]
    state.update(rung=entry["start"], misses=0)
    state["results"].setdefault(entry["concept_id"], {"height": 0, "tries": 0, "misses": 0, "weak": False, "kind": entry["kind"]})


def current(cur: Curriculum, state: dict) -> dict | None:
    if state["done"]:
        return None
    entry = state["queue"][state["index"]]
    item = cur.bank[entry["concept_id"]]["run"][f"r{state['rung']}"]
    return {"concept_id": entry["concept_id"], "kind": entry["kind"], "rung": state["rung"], "number": state["asked"] + 1,
            "type": item["type"], "q": item["q"], "options": item.get("options")}


def judge(item: dict, said: str) -> bool:
    if T.dont_know(said):
        return False
    norm = T.normalise(said)
    if item["type"] == "mcq":
        named = [i for i, option in enumerate(item["options"]) if T.has(norm, option)]
        if named:
            return named == [item["answer"]]
        words = norm.split()
        if words[:1] == ["option"]:
            words = words[1:]
        spoken = {"a": 0, "b": 1, "c": 2, "bee": 1, "be": 1, "see": 2, "first": 0, "second": 1, "third": 2}
        return bool(words) and spoken.get(words[0]) == item["answer"]
    return len(T.hits(norm, item["keywords"])) >= item.get("min_hits", 1)


def answer(cur: Curriculum, state: dict, said: str, correct: bool | None = None) -> dict:
    if state["done"]:
        return state
    state = copy.deepcopy(state)
    question = current(cur, state)
    cid, rung = question["concept_id"], question["rung"]
    item = cur.bank[cid]["run"][f"r{rung}"]
    ok = judge(item, said) if correct is None else correct
    english = T.is_english(said)
    result = state["results"][cid]
    last = {"concept_id": cid, "rung": rung, "q": item["q"], "answer": said, "correct": ok, "english_ok": english,
            "story": None, "say_english": None}
    if ok and not english and not state["english_nudge"]:
        # Right idea in Hindi: one free retry in English.
        state["english_nudge"] = True
        last["say_english"] = cur.bank[cid]["model_sentence_en"]
        state["last"] = last
        return state
    state["english_nudge"] = False
    state["asked"] += 1
    result["tries"] += 1
    if ok:
        result["height"] = max(result["height"], rung)
        if rung >= 3:
            _next_concept(cur, state)
        else:
            state["rung"] = rung + 1
    else:
        result["misses"] += 1
        state["misses"] += 1
        last["story"] = cur.bank[cid]["story_hi"]
        if state["misses"] >= 2:
            result["weak"] = True
            _next_concept(cur, state)
        else:
            state["rung"] = max(1, rung - 1)
    if state["asked"] >= MAX_QUESTIONS:
        state["done"] = True
    state["last"] = last
    return state


def summary(cur: Curriculum, state: dict) -> dict:
    tried = {c: r for c, r in state["results"].items() if r["tries"]}
    height = sum(r["height"] for r in tried.values())
    title = next(t for floor, t in TITLES if height >= floor)
    shaky = sorted(tried, key=lambda c: (not tried[c]["weak"], tried[c]["misses"] == 0, tried[c]["height"]))
    revisit = None
    if shaky:
        cid = shaky[0]
        why = "We'll practise this again tomorrow." if tried[cid]["weak"] else \
            "You got it after another try, so we'll check once more tomorrow." if tried[cid]["misses"] else \
            "One more climb tomorrow."
        revisit = {"concept_id": cid, "question": cur.bank[cid]["call"]["open_probe_hi"], "why": why}
    return {"batons": height, "title": title, "revisit": revisit,
            "track": [{"concept_id": c, "label": cur.label(c), "kind": r["kind"], "height": r["height"],
                       "misses": r["misses"], "weak": r["weak"]} for c, r in tried.items()]}


def next_due(today: date, level: int, weak: bool = False) -> date:
    return today + timedelta(days=1 if weak else DUE_DAYS[level])


def sample_answer(cur: Curriculum, state: dict, persona: str) -> str:
    question = current(cur, state)
    if not question:
        return ""
    cid, rung = question["concept_id"], question["rung"]
    answers = cur.bank[cid].get("run_answers") or []
    right = answers[rung - 1] if len(answers) >= rung else cur.bank[cid]["model_sentence_en"]
    missed = state["results"][cid]["misses"]
    if persona == "aman":
        return right if rung == 1 and missed else "I don't know."
    # Riya slips once, on her first oxygen question, so the story-and-retry path shows in the demo.
    if persona == "riya" and cid.endswith(".c5") and not missed:
        return "I don't know."
    return right
