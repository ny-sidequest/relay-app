# Relay — Curriculum Foundation Layer (v1)

Everything in Relay traces back to one source of truth: the NCERT textbook, broken into IDs. The teacher's WhatsApp message, the child's homework, the parent's voice note and the teacher's report all point at the same IDs. That is what makes the accountability chain traceable.

Built from a full read of two current NCERT chapters (2026-27 reprints):
- **Science** — *Curiosity* (Grade 7), Ch 10 **Life Processes in Plants**, pp. 137–152 (`gecu110.pdf`)
- **Maths** — *Ganita Prakash* Part 1 (Grade 7), Ch 8 **Working with Fractions**, from p. 173 (`gegp108.pdf`)

> Note: NCERT replaced the old Class 7 books. "Nutrition in Plants" (old Ch 1) no longer exists; photosynthesis now lives in Curiosity Ch 10.

---

## 1. What we learned from reading the chapters

| Finding | Why it matters for Relay |
|---|---|
| **Science chapters are numbered to 3 levels** (10.2.1, 10.2.2…) with page ranges, and every **Activity is numbered** (10.1–10.8). | A teacher's "aaj kahan tak padhaya" maps cleanly to section IDs and pages. |
| **Science homework lives at the end**: *Let Us Enhance Our Learning* = 10 numbered questions (pp. 150–152), many with sub-parts (i)(ii)(iii). | "Q1–3" alone is ambiguous. We resolve it to `LUOL.q1–q3` and show the actual question on the Lesson Card. |
| **End questions cover the whole chapter.** Q5 is about respiration (10.4); Q3 needs transport (10.3). | If a teacher assigns a question whose topic isn't taught yet, Relay should flag it ("Q5 respiration par hai, woh abhi padhaya nahi — rakhein?"). That's an accountability check. |
| **Many end questions depend on figures or tables** (Q1 table; Q6–Q8 experiment figures). | Every question gets a `voice_mode`: ask as-is, split into spoken parts, or describe the set-up verbally first. |
| **Maths homework lives inside the chapter**: *Figure it Out* sets after sections (4 sets in Ch 8), each numbered from 1. | Maths references need the set: "Figure it Out ka pehla set, Q1–2" → `fio1.q1–q2`. Page numbers disambiguate. |
| **"In a Nutshell" (p. 150) is literally the concept list** (6 points). | Our concept IDs are anchored to NCERT's own summary, not invented. |
| **The textbook voices the misconceptions itself** — e.g. a child in 10.1 says "plants take up food from the soil through their roots"; the coloured-leaves box addresses "only green leaves make food". | Misconception-targeted questions come straight from the book. Great for quiz design and judging answers. |
| **NCERT recommends evaluation questions resemble "Let Us Enhance Our Learning."** (Curiosity preface) | Our homework style is aligned with how NCERT wants children assessed. |
| **Many activities are teacher demonstrations** (10.2, 10.4, 10.6, 10.8). | The teacher can say "starch test dikhaya" → we know the child *saw* it and can ask them to describe what happened. |

---

## 2. The five layers

```
L0  CURRICULUM GRAPH   (static, from NCERT)        book → chapter → section → concept → items (activities, questions)
L1  TEACHING LOG       (daily, from teacher WA)    class-section + date → sections covered, activities done, examples, homework refs
L2  HOMEWORK PLAN      (generated, per class/day)  teacher's questions (resolved + voice-adapted) + Relay practice (today's concepts + weak concepts due)
L3  STUDENT EVIDENCE   (per child/session)         explanation transcript, concept status, attempts per item
L4  REPORTS            (aggregates)                parent voice note, teacher morning report, syllabus coverage over the term
```

Every L1–L4 record stores L0 IDs. Nothing free-floating.

### ID scheme
```
book:      sci7_curiosity | math7_gp1
chapter:   sci7.ch10 | math7.ch8
section:   sci7.ch10.s10_2_1
concept:   sci7.ch10.c4
activity:  sci7.ch10.act10_4
question:  sci7.ch10.luol.q5        (Let Us Enhance Our Learning)
           math7.ch8.fio1.q2        (Figure it Out, set 1)
```

---

## 3. L0 schema (JSON)

```jsonc
Chapter {
  id, book_id, grade, subject, number, title,
  pages: { start, end },
  sections: [Section],
  concepts: [Concept],
  activities: [Activity],
  question_sets: [QuestionSet]
}
Section   { id, number, title, pages:{start,end}, parent_id?, concept_ids:[], activity_ids:[] }
Concept   { id, statement, plain_hinglish, from_nutshell:bool, section_ids:[],
            keywords:{ en:[], hinglish:[], hi:[] },     // for keyless matching
            misconceptions:[{ id, belief, source }] }
Activity  { id, number, title, page, type:"student|demonstration", concept_ids:[], what_happens }
QuestionSet { id, kind:"lets_enhance|figure_it_out|in_text", pages:{start,end}, after_section_id?, questions:[Question] }
Question  { id, number, page, sub_parts:[], type:"short|explain|table|experiment|design|mcq|numeric",
            stem_paraphrase,                // paraphrased; never store NCERT text verbatim without permission
            concept_ids:[], section_ids:[],   // what must be taught before assigning
            needs_figure:bool, voice_mode:"as_is|split|describe_setup|explain_back",
            voice_prompt_hinglish,            // how Relay actually asks it
            answer_rubric:{ must_include:[], accept_synonyms:[] },
            targets_misconception_ids:[] }
```

---

## 4. What the teacher says on WhatsApp (the "base")

**Minimum she needs to say:** class-section + chapter + *kahan tak* (pages or topic) + homework (or "koi homework nahi").
Everything else Relay fills from L0.

| She says | Relay resolves to |
|---|---|
| "7B, chapter 10, page 140 se 146" | `sci7.ch10` sections `s10_2`, `s10_2_1`, `s10_2_2`, `s10_2_3` |
| "photosynthesis aur air wala part" | same, via section/concept keywords |
| "starch test dikhaya, caustic soda wala bhi" | activities `act10_2`, `act10_4` (demonstrations) |
| "homework page 150 ke 2 aur 4" | `luol.q2`, `luol.q4` |
| "peeche ke 1 se 3" / "Let us enhance 1–3" | `luol.q1–q3` |
| "Figure it Out ka pehla set, 1 aur 2" (Maths) | `math7.ch8.fio1.q1–q2` |
| "aaj sirf padhaya, homework nahi" | `teacher_homework: null` → Relay practice only |

**The Lesson Card shows what was resolved, in words**, so "Q1–3" is never vague:
```
📘 7B · Science · Ch 10 Life Processes in Plants
Padhaya: 10.2.1 Leaves – food factories · 10.2.2 Role of air · 10.2.3 Photosynthesis (pp 140–146)
Dikhaya: Starch test (10.2) · Caustic soda bottle (10.4)
Homework (aapka): Q2 – Agar photosynthesis karne wale sab gayab ho jaayein toh? · Q4 – Chaude chapte patte kyun?
⚠️ Q5 respiration par hai (10.4) — abhi padhaya nahi. Rakhein? [Haan] [Hata do]
+ Relay practice: chlorophyll, CO₂, oxygen (≈15 min)
[✅ Sahi hai] [🎙️ Badlo]
```

**Accountability checks Relay runs on L1:**
1. Assigned question needs an untaught section → flag.
2. Pages said don't match chapter → ask once.
3. Over the term: syllabus coverage per section vs. school plan (for the head teacher, later).

---

## 5. How a question becomes voice homework (examples from Ch 10)

| NCERT Q | Problem for voice | Relay's voice_mode |
|---|---|---|
| Q1 table: photosynthesis vs respiration (raw materials, products, word equation, importance) | It's a table | **split** → 8 short spoken questions ("Photosynthesis mein kya kya lagta hai?") |
| Q2 if all photosynthesising organisms vanished | none | **explain_back** — perfect spoken question |
| Q5 X + Y → CO₂ + Z + energy | none | **as_is** riddle — ideal for voice |
| Q7 Vani's four set-ups (Fig 10.11) | needs the figure | **describe_setup** — Relay narrates the 4 plants, then asks (i)–(iv) one by one |
| Q9 design an experiment (warm vs cold water transport) | open-ended | **explain_back** with rubric (two set-ups, same plant, only temperature differs, observe red ink) |

---

## 6. Copyright and content note

NCERT text is copyrighted. In the prototype we store **paraphrased** question stems and our own concept statements, plus page and question numbers for reference. For production: seek NCERT permission/licence or have teachers/partners enter content.

---

## 7. Files
- `seed/sci7_ch10.json` — full Science chapter (sections, concepts, activities, all 10 end questions)
- `seed/math7_ch8.json` — Maths chapter skeleton (sections + first Figure it Out set; rest to be completed from the book)
