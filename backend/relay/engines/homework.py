"""Leg 2: the teacher's homework, answered by voice in English, with two verdicts per answer."""
import copy

from . import text as T
from .curriculum import Curriculum

MAX_TRIES = 3

_HINGLISH_NOUNS = {
    "patta": "leaf", "patte": "leaves", "patti": "leaf", "paudha": "plant", "paudhe": "plant", "ped": "tree",
    "ghar": "home", "paani": "water", "pani": "water", "dhoop": "sunlight", "hawa": "air", "jad": "root",
    "mitti": "soil", "khana": "food", "beej": "seed", "phool": "flower", "hara": "green", "tana": "stem",
}
_DESCRIPTORS = {"leaf": ["green", "flat", "broad"], "plant": ["green", "leaves"], "tree": ["green", "leaves"]}
_STOP = set("ka ki ke ek aur kya kaisa kaise hai hain dekho dekhiye batao bataiye likho apne tum aap se mein ko kyun "
            "the a an of in on is are your you what how why look at write say tell and it its one do does".split())


def custom_item(spoken: str) -> dict:
    """Build a rubric for the teacher's own question from its nouns."""
    words = [w for w in T.normalise(spoken).split() if w not in _STOP and len(w) > 2]
    english: list[str] = []
    for word in words:
        mapped = _HINGLISH_NOUNS.get(word, word)
        if mapped not in english:
            english.append(mapped)
    for word in list(english):
        english += [d for d in _DESCRIPTORS.get(word, []) if d not in english]
    synonyms = [h for h, e in _HINGLISH_NOUNS.items() if e in english]
    keywords = english + synonyms
    focus = next((w for w in english if w in _DESCRIPTORS), english[0] if english else "it")
    describing = _DESCRIPTORS.get(focus, [])
    model = f"The {focus} is {', '.join(describing[:2])} and {describing[2]}." if len(describing) == 3 else \
        f"I looked at the {focus} and noticed it."
    return {"prompt_en": spoken.strip(), "useful_words": (describing or english)[:3] or ["I", "see"],
            "idea_groups": [keywords or ["see"]], "min_groups": 1, "model_en": model, "keywords": keywords,
            "samples": {"pooja": [model], "riya": [model], "aman": ["Hara patta hai.", "Green leaf."]}}


def item_from_bank(cur: Curriculum, question_id: str) -> dict:
    bank = cur.question_bank.get(question_id)
    q = cur.questions[question_id]
    if bank:
        return dict(bank)
    rubric = q["answer_rubric"]
    return {"prompt_en": q["stem_paraphrase"], "useful_words": rubric["must_include"][:3],
            "idea_groups": [rubric["must_include"] + rubric.get("accept_synonyms", [])], "min_groups": 1,
            "model_en": ", ".join(rubric["must_include"]), "samples": {}}


def start(items: list[dict], levels: dict[str, int]) -> dict:
    """items: dicts with ref, concept_ids and rubric fields. Weakest concept goes first."""
    prepared = [{**i, "tries": 0, "said": [], "hit": [], "idea_ok": False, "english_ok": False,
                 "status": "pending", "verdict": None, "story": None} for i in items]
    prepared.sort(key=lambda i: min((levels.get(c, 5) for c in i["concept_ids"]), default=5))
    return {"items": prepared, "index": 0, "done": not prepared}


def judge(item: dict, said: str) -> dict:
    """Keyless verdicts: which idea groups were heard, and is this answer in English?"""
    if T.dont_know(said):
        return {"hit": [], "english_ok": False}
    norm = T.normalise(said)
    english_words = list(item["useful_words"]) + [k for g in item["idea_groups"] for k in g if k.isascii()]
    english_words = [w for w in english_words if T.is_english(w)]
    return {"hit": T.groups_hit(norm, item["idea_groups"]),
            "english_ok": T.is_english(said) and T.has_any(norm, english_words)}


def story_for(cur: Curriculum, item: dict, levels: dict[str, int], teacher_examples: list[str]) -> dict:
    """Pick the Hinglish story for the idea the child is still missing."""
    candidates = [c for c in item["concept_ids"] if c in cur.bank]
    for index, group in enumerate(item["idea_groups"]):
        if index in item["hit"]:
            continue
        for cid in candidates:
            core = [k for g in cur.bank[cid]["evidence"]["core"] for k in g]
            if any(T.has(T.normalise(k), word) for k in group for word in core):
                return _story(cur, cid, teacher_examples)
    if candidates:
        return _story(cur, min(candidates, key=lambda c: levels.get(c, 5)), teacher_examples)
    return {"concept_id": None, "text": "Chalo ek baar aur dhyaan se sawaal sunte hain, phir apne shabdon mein batao.",
            "example": None}


def _story(cur, concept_id, teacher_examples):
    return {"concept_id": concept_id, "text": cur.bank[concept_id]["story_hi"],
            "example": teacher_examples[0] if teacher_examples else None}


def answer(cur: Curriculum, state: dict, said: str, levels: dict, teacher_examples: list[str], verdict=None) -> dict:
    """Apply one answer to the current item. `verdict` may come from the AI judge."""
    if state["done"]:
        return state
    state = copy.deepcopy(state)
    item = state["items"][state["index"]]
    result = verdict or judge(item, said)
    item["tries"] += 1
    item["said"].append(said)
    item["hit"] = sorted(set(item["hit"]) | set(result["hit"]))
    item["idea_ok"] = len(item["hit"]) >= item["min_groups"]
    item["english_ok"] = bool(result["english_ok"])
    last = {"answer": said, "idea_ok": item["idea_ok"], "english_ok": item["english_ok"], "ref": item["ref"],
            "tries": item["tries"], "story_shown": False}
    if item["idea_ok"] and item["english_ok"]:
        item.update(status="done", verdict="passed", story=None)
    elif item["tries"] >= MAX_TRIES:
        item.update(status="done", verdict="moved_on", story=None)
    elif item["idea_ok"]:
        item.update(verdict="say_english", story=None)
    else:
        item.update(verdict="story_partial" if item["hit"] else "story", story=story_for(cur, item, levels, teacher_examples))
        last["story_shown"] = True
    state["last"] = last
    return state


def advance(state: dict) -> dict:
    """Move to the next question once the current one is finished."""
    state = copy.deepcopy(state)
    if not state["done"] and state["items"][state["index"]]["status"] == "done":
        if state["index"] + 1 >= len(state["items"]):
            state["done"] = True
        else:
            state["index"] += 1
    return state


def sample_answer(item: dict, persona: str) -> str:
    script = item.get("samples", {}).get(persona) or [item["model_en"]]
    return script[min(item["tries"], len(script) - 1)]
