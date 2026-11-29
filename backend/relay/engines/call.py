"""Leg 1, the Understanding Call (docs/understanding_call.md).

A small state machine: free recall -> "aur kya?" -> probes (open, hint, two choices) for up to
three missed concepts -> misconception trap -> stretch (only if score >= 60) -> close.
All functions are pure: they take and return plain dicts.
"""
import copy
import math

from . import text as T
from .curriculum import Curriculum

CREDIT = {"explains": (4, 1.0), "recalls": (3, 0.8), "prompt": (2, 0.6), "hint": (1, 0.35), "choice": (1, 0.2)}
MAX_PROBES = 3
STRETCH_REASONS = ["stomata", "chhed", "hawa", "air", "carbon dioxide", "co2", "carbon", "gas"]
CLOSE_LINE = "Shabaash! Ab homework English mein karte hain."


def score(concepts: list[dict]) -> int:
    """Weighted understanding %, rounded half up."""
    total = sum(c["weight"] for c in concepts)
    if not total:
        return 0
    return math.floor(100 * sum(c["weight"] * c["credit"] for c in concepts) / total + 0.5 + 1e-9)


def evidence(cur: Curriculum, concept_id: str, answer: str) -> str | None:
    """What an unprompted answer shows about a concept: 'explains', 'recalls' or None."""
    if T.dont_know(answer):
        return None
    rule = (cur.bank.get(concept_id) or {}).get("evidence")
    norm = T.normalise(answer)
    if not rule:
        kw = cur.concepts[concept_id]["keywords"]
        return "recalls" if T.has_any(norm, kw["en"] + kw["hinglish"] + kw["hi"]) else None
    if len(T.groups_hit(norm, rule["core"])) < len(rule["core"]):
        return None
    chunks = [T.normalise(s) for s in T.sentences(answer)] if rule.get("sentence") else [norm]
    full = any(len(T.groups_hit(c, rule["full"])) == len(rule["full"]) for c in chunks)
    return "explains" if full else "recalls"


def start(cur: Curriculum, new_ids: list[str], carried_ids: list[str], name: str) -> dict:
    new = [c for c in new_ids if c in cur.bank]
    carried = [c for c in carried_ids if c in cur.bank and c not in new]
    concepts = [{"id": c, "weight": 2 if c in new else 1, "level": 0, "credit": 0.0}
                for c in sorted(new + carried, key=list(cur.concepts).index)]
    state = {"name": name, "concepts": concepts, "recall": [], "queue": [], "misconceptions": [],
             "turns": [], "done": False, "stretch_done": False, "pct": 0}
    _ask(state, "recall", f"Namaste {name}! Aaj science mein kya padha? Apne shabdon mein batao.")
    return state


def _ask(state, phase, text, concept=None, step=None, choices=None):
    state["prompt"] = {"phase": phase, "text": text, "concept_id": concept, "step": step, "choices": choices}


def _concept(state, concept_id):
    return next((c for c in state["concepts"] if c["id"] == concept_id), None)


def _award(state, concept_id, kind) -> float:
    """Keep the best evidence per concept."""
    concept = _concept(state, concept_id)
    if not concept:
        return 0.0
    level, credit = CREDIT[kind]
    if credit > concept["credit"]:
        concept.update(level=level, credit=credit)
    return credit


def _trap_concept(cur, state) -> str | None:
    ids = [c["id"] for c in state["concepts"]]
    soil = [i for i in ids if i.endswith(".c2")]  # the "plants eat soil" trap
    heavy = [c["id"] for c in state["concepts"] if c["weight"] == 2]
    return next(iter(soil + heavy + ids), None)


def _probe_order(cur, state) -> list[str]:
    missed = [c for c in state["concepts"] if c["credit"] == 0]
    foundation = _trap_concept(cur, state)
    missed.sort(key=lambda c: (c["id"] != foundation, -c["weight"]))
    return [c["id"] for c in missed[:MAX_PROBES]]


def judge_choice(call: dict, answer: str) -> bool:
    """Accepts a spoken or typed pick between the two choices."""
    norm = T.normalise(answer)
    if norm in ("0", "1"):
        return int(norm) == call["correct_choice"]
    ordinals = [("pehla", "pehle", "first", "a", "ek"), ("doosra", "dusra", "second", "b", "do")]
    picked = [i for i, choice in enumerate(call["choices_hi"]) if T.normalise(choice) in norm]
    if not picked:
        words = [set(T.normalise(c).split()) for c in call["choices_hi"]]
        distinct = [words[0] - words[1], words[1] - words[0]]
        fillers = {"aur", "se", "mein", "andar", "bahar", "haan", "nahi"}
        picked = [i for i in (0, 1) if (distinct[i] - fillers) & set(norm.split())]
    if not picked:
        picked = [i for i in (0, 1) if norm.split()[:1] and norm.split()[0] in ordinals[i]]
    return picked == [call["correct_choice"]]


def answer(cur: Curriculum, state: dict, said: str, judge=None) -> dict:
    """Apply one spoken answer. `judge(concept_id, said)` may override keyless evidence (AI mode)."""
    if state["done"]:
        return state
    state = copy.deepcopy(state)
    prompt = state["prompt"]
    phase, cid, step = prompt["phase"], prompt["concept_id"], prompt["step"]
    help_level, credit, ack = "none", 0.0, ""
    look = judge or (lambda c, a: evidence(cur, c, a))

    if phase in ("recall", "more"):
        if not T.dont_know(said):
            state["recall"].append(said)
        joined = ". ".join(state["recall"])
        for concept in state["concepts"]:
            kind = look(concept["id"], joined) if joined else None
            if kind:
                before = concept["credit"]
                credit += max(0.0, _award(state, concept["id"], kind) - before)
        if phase == "recall":
            _ask(state, "more", "Achha! Aur kya?")
        else:
            state["queue"] = _probe_order(cur, state)
            _next_probe(cur, state)
    elif phase == "probe":
        bank = cur.bank[cid]["call"]
        help_level = {"open": "probe", "hint": "hint", "choice": "choice"}[step]
        if step == "choice":
            ok = judge_choice(bank, said)
        else:
            ok = look(cid, said) is not None
        if ok:
            credit = _award(state, cid, {"open": "prompt", "hint": "hint", "choice": "choice"}[step])
            ack = "Wah, sahi!"
            _next_probe(cur, state)
        elif step == "open":
            ack = "Koi baat nahi, ek hint."
            _ask(state, "probe", bank["hint_hi"], cid, "hint")
        elif step == "hint":
            ack = "Chalo, do mein se chuno."
            options = bank["choices_hi"]
            _ask(state, "probe", f"{options[0]}, ya {options[1]}?", cid, "choice", options)
        else:
            ack = "Theek hai, baad mein samjhenge."
            _next_probe(cur, state)
    elif phase == "trap":
        verdict = T.agreement(said)
        if verdict == "agree":
            belief = next((m["belief"] for m in cur.concepts[cid].get("misconceptions", [])),
                          cur.bank[cid]["call"]["trap_hi"])
            state["misconceptions"].append({"concept_id": cid, "belief": belief})
            ack = "Achha, isko homework mein dekhenge."
        else:
            ack = "Bilkul theek pakda!" if verdict == "disagree" else "Koi baat nahi."
        _after_trap(cur, state)
    elif phase == "stretch":
        spec = cur.meta["stretch"]
        norm = T.normalise(said)
        if not T.dont_know(said) and T.has_any(norm, spec["accept"]) and T.has_any(norm, STRETCH_REASONS):
            for target in spec["credit_concepts"]:
                if _concept(state, target):
                    credit = _award(state, target, "explains")
            ack = "Kya baat hai! Bahut achha socha."
        else:
            ack = "Achhi koshish!"
        _close(state)

    state["turns"].append({"phase": "recall" if phase == "more" else phase, "concept_id": cid,
                           "prompt": prompt["text"], "answer": said, "help_level": help_level,
                           "credit": round(credit, 2), "ack": ack})
    state["pct"] = score(state["concepts"])
    return state


def _next_probe(cur, state):
    if state["queue"]:
        cid = state["queue"].pop(0)
        _ask(state, "probe", cur.bank[cid]["call"]["open_probe_hi"], cid, "open")
        return
    cid = _trap_concept(cur, state)
    if cid:
        _ask(state, "trap", cur.bank[cid]["call"]["trap_hi"], cid)
    else:
        _close(state)


def _after_trap(cur, state):
    spec = cur.meta["stretch"]
    applies = any(_concept(state, c) for c in spec["credit_concepts"])
    if applies and score(state["concepts"]) >= spec["min_score_pct"]:
        state["stretch_done"] = True
        _ask(state, "stretch", spec["prompt_hi"], spec["credit_concepts"][0])
    else:
        _close(state)


def _close(state):
    state["done"] = True
    _ask(state, "close", CLOSE_LINE)


def sample_answer(cur: Curriculum, persona: str, prompt: dict) -> str:
    """The scripted 'Use sample answer' line for a persona."""
    script = cur.meta["personas"][persona]
    phase, cid, step = prompt["phase"], prompt["concept_id"], prompt["step"]
    if phase == "recall":
        return script["free_recall"]
    if phase == "more":
        return "Bas itna hi yaad hai."
    if phase == "trap":
        return script["trap"]
    if phase == "stretch":
        return script.get("stretch", "Pata nahi.")
    if phase == "probe":
        scripted = script.get("probe_answers", {}).get(cid, {}).get(step)
        if step == "choice":
            call = cur.bank[cid]["call"]
            pick = scripted if scripted is not None else (call["correct_choice"] if persona != "aman" else 1)
            return call["choices_hi"][pick]
        if scripted is not None:
            return scripted
        return "Pata nahi." if persona == "aman" else cur.bank[cid]["model_sentence_en"]
    return ""
