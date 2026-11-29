"""The teacher's next-morning report."""
from .curriculum import Curriculum

REAL_UNDERSTOOD_LEVEL = 2


def build(cur: Curriculum, days: list[dict], concept_ids: list[str], sections_today: list[str],
          next_section: str | None, examples: list[str]) -> dict:
    """days: one dict per student: name, done, pct, levels, misconceptions, streak."""
    finished = [d for d in days if d["done"]]
    assessed = [d for d in days if d["levels"]]
    bars = [{"concept_id": c, "label": cur.label(c),
             "understood": sum(d["levels"].get(c, 0) >= REAL_UNDERSTOOD_LEVEL for d in assessed)}
            for c in concept_ids]
    bars.sort(key=lambda b: -b["understood"])
    counts: dict[str, dict] = {}
    for day in assessed:
        for flag in day["misconceptions"]:
            entry = counts.setdefault(flag["concept_id"], {**flag, "count": 0})
            entry["count"] += 1
    total = len(days)
    suggestion = None
    if bars and assessed:
        weakest = bars[-1]
        missed = len(assessed) - weakest["understood"]
        if weakest["understood"] < 0.7 * total:
            example = f' Try your example: "{examples[0]}".' if examples else ""
            story = cur.bank.get(weakest["concept_id"], {}).get("story_hi", "")
            suggestion = {"kind": "reteach", "concept_id": weakest["concept_id"],
                          "title": f"5-minute re-teach: {weakest['label']}",
                          "body": f"{missed} of {total} have not got this yet.{example}", "story": story}
        else:
            suggestion = {"kind": "move_on", "concept_id": None, "title": "The class is ready to move on",
                          "body": f"Even the hardest idea, {weakest['label']}, reached {weakest['understood']} of {total}.",
                          "story": ""}
        suggestion["next_section"] = cur.number(next_section) if next_section else None
    return {
        "total": total, "finished": len(finished),
        "average": round(sum(d["pct"] for d in finished) / len(finished)) if finished else 0,
        "on_streak": sum(d["streak"] >= 2 for d in days),
        "bars": bars, "misconceptions": sorted(counts.values(), key=lambda m: -m["count"]),
        "unfinished": [d["name"] for d in days if not d["done"]],
        "suggestion": suggestion,
        "sections": [cur.number(s) for s in sections_today],
    }
