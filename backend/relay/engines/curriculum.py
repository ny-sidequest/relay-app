"""In-memory view of the curriculum graph (chapters, sections, concepts, questions, bank)."""
import json
from pathlib import Path

SUBJECT_FILES = {"science": "sci7_ch10.json", "maths": "math7_ch8.json"}
BANK_FILE, EXTRA_FILE = "sci7_ch10_bank.json", "sci7_ch10_relay.json"


def rows_from_files(seed_dir: Path) -> list[dict]:
    """Flatten the seed JSON into rows: {kind, id, parent, order, data}."""
    read = lambda name: json.loads((seed_dir / name).read_text(encoding="utf-8"))
    rows: list[dict] = []

    def add(kind, id_, parent, data):
        rows.append({"kind": kind, "id": id_, "parent": parent, "order": len(rows), "data": data})

    for subject, filename in SUBJECT_FILES.items():
        ch = read(filename)
        heavy = ("sections", "concepts", "activities", "question_sets")
        add("chapter", ch["id"], subject, {k: v for k, v in ch.items() if k not in heavy})
        for kind, key in (("section", "sections"), ("concept", "concepts"), ("activity", "activities")):
            for item in ch.get(key, []):
                add(kind, item["id"], ch["id"], item)
        for qset in ch.get("question_sets", []):
            for question in qset["questions"]:
                add("question", question["id"], ch["id"], {**question, "set_kind": qset["kind"]})

    bank, extra = read(BANK_FILE), read(EXTRA_FILE)
    for cid, entry in {**extra["concepts"], **bank["concepts"]}.items():
        add("bank", cid, bank["chapter_id"], {**entry, "run_answers": extra["run_answers"].get(cid, []),
                                              "evidence": extra["evidence"].get(cid)})
    for qid, entry in extra["questions"].items():
        add("bank", "q:" + qid, bank["chapter_id"], entry)
    add("bank", "meta", bank["chapter_id"], {"stretch": bank["stretch"], "personas": bank["personas"]})
    return rows


class Curriculum:
    def __init__(self, rows: list[dict]):
        rows = sorted(rows, key=lambda r: r["order"])
        pick = lambda kind: {r["id"]: r["data"] for r in rows if r["kind"] == kind}
        self.chapters = {r["parent"]: r["data"] for r in rows if r["kind"] == "chapter"}
        chapter_subject = {c["id"]: s for s, c in self.chapters.items()}
        self.sections = pick("section")
        self.concepts = pick("concept")
        self.activities = pick("activity")
        self.questions = pick("question")
        bank = pick("bank")
        self.meta = bank.pop("meta")
        self.question_bank = {k[2:]: v for k, v in bank.items() if k.startswith("q:")}
        self.bank = {k: v for k, v in bank.items() if not k.startswith("q:")}
        self._subject_of = {r["id"]: chapter_subject.get(r["parent"]) for r in rows if r["kind"] != "chapter"}

    @classmethod
    def from_files(cls, seed_dir: Path) -> "Curriculum":
        return cls(rows_from_files(seed_dir))

    def subject_of(self, item_id: str) -> str:
        return self._subject_of[item_id]

    def leaf_sections(self, subject: str) -> list[str]:
        """Teachable sections in book order (parents like 10.2 are skipped)."""
        ids = [i for i in self.sections if self.subject_of(i) == subject]
        parents = {self.sections[i].get("parent_id") for i in ids}
        return [i for i in ids if i not in parents]

    def number(self, section_id: str) -> str:
        return self.sections[section_id]["number"]

    def concepts_for(self, section_ids: list[str]) -> list[str]:
        out: list[str] = []
        for sid in section_ids:
            out += [c for c in self.sections[sid].get("concept_ids", []) if c not in out]
        # Maths sections list concept ids too; science concept order follows ids.
        return sorted(out, key=lambda c: list(self.concepts).index(c))

    def label(self, concept_id: str) -> str:
        if concept_id in self.bank:
            return self.bank[concept_id]["label_en"]
        return self.concepts[concept_id]["statement"]
