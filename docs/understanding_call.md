# Relay — The Understanding Call (v1, 29 Nov)

The call is Relay's moat: a 4–5 minute spoken interview, in the child's home language, that estimates how much of TODAY's lesson the child understood, concept by concept, and returns a number we can defend (e.g. Riya 64%, Aman 3%).

## Locked decisions
- **Order:** the call (Leg 1, "Baat-cheet") comes first. Homework (Leg 2) and Relay Run (Leg 3) unlock only after it. The child starts all three with one button, "Start Science homework", whenever the family phone is free. No times are shown to the child.
- **Language:** the call is in the home language (Hindi / English / Hinglish, any mix). Homework and Relay Run are in **English**, answered by voice in English, which also builds spoken English.

---

## 1. What makes the estimate trustworthy
1. **We know exactly what should be known today.** The teacher's log gives today's concepts from the curriculum graph: e.g. 10.2.2 + 10.2.3 → c4 CO₂ from air, c5 oxygen released, c6 word equation, plus carried-over c2 leaves and c3 chlorophyll.
2. **Each concept has observable evidence.** For every concept we store "idea units", accepted words in English, Hinglish and Hindi, and the common misconception (`seed/sci7_ch10.json`, `seed/sci7_ch10_bank.json`).
3. **Unprompted beats prompted.** Credit drops with every bit of help.
4. **Wrong-and-sure is different from don't-know.** A misconception check separates them.
5. **Only strong children get the stretch question**, which separates 80% from 60%.

## 2. The call script (adaptive, max ~8 turns)
| Phase | Time | What Relay does | Evidence it gives |
|---|---|---|---|
| 1. Free recall | 60–90 s | "Aaj science mein kya padha? Apne shabdon mein batao." Follow-up once: "Aur kya?" | Concepts mentioned unprompted |
| 2. Targeted probes | 60–120 s | For each of today's concepts NOT mentioned (max 3): open probe → if stuck, a hint → if still stuck, two choices | Concepts recalled with increasing help |
| 3. Misconception check | 20 s | A gentle trap: "Toh paudha khana mitti se leta hai na?" | Confident misconception vs not |
| 4. Stretch (only if score ≥ 60%) | 30 s | "Agar patte ke neeche vaseline laga do, toh kya hoga?" | Transfer / application |
| 5. Close | 10 s | "Shabaash! Ab homework English mein karte hain." | — |

## 3. Scoring
Per concept, take the best evidence:
| Evidence | Level | Credit |
|---|---|---|
| Explained correctly without any help, or answered the stretch | 4 · Explains | 1.00 |
| Said it in free recall, partly | 3 · Recalls | 0.80 |
| Got it after the open probe | 2 · Recalls with prompt | 0.60 |
| Got it only after a hint | 1 · Recognises | 0.35 |
| Got it only from two choices | 1 · Recognises | 0.20 |
| Didn't get it | 0 · Not yet | 0.00 |
| Agreed with the misconception | 0 · Misconception | 0.00 and flag |

**Understanding % = weighted average across today's concepts** (today's new concepts weight 2, carried-over concepts weight 1).

Secondary signals, never the main score: time to first answer, "pata nahi", long pauses, self-corrections. Used only to break ties and to choose how gentle the next question is.

## 4. Worked example (use as unit tests)
Today's concepts: c4, c5, c6 (weight 2 each); c2, c3 (weight 1 each). Total weight 8.

**Riya** — free recall mentions leaves, sunlight, carbon dioxide. Probe c5 → gets oxygen after the open probe. Probe c6 → needs the hint. Probe c3 → gets chlorophyll after the open probe. Rejects the trap. Stretch answered well (credits c2 to 1.0).
c2 1.00 · c3 0.60 · c4 0.80 · c5 0.60 · c6 0.35 → **(1.0 + 0.6 + 2×0.8 + 2×0.6 + 2×0.35) / 8 = 64%**.

**Aman** — free recall: "Paudhe… paani peete hain." c2 only from the two choices; c4, c5 missed; agrees with the trap → misconception flagged.
c2 0.20, all others 0 → **0.2 / 8 = 3%** (2.5%, displayed rounded).

## 5. How the call feeds everything after it
- **Relay Run starting rung per concept** = call level (0–1 → rung 1, 2 → rung 2, 3–4 → rung 3).
- **Homework order:** weakest concept first, with the English key-word card.
- **Teacher report:** distribution of understanding % and misconception counts ("6 children still think plants eat soil").
- **Parent summary:** one plain line, e.g. "Riya ne aaj ka aadha se zyada samjha; equation pe kaam chahiye."

## 6. Why this is a moat
1. It knows what was taught today, from the teacher's log.
2. Curriculum-anchored rubrics and a misconception library, built from NCERT and grown from real answers.
3. Calibration loop: call scores are checked against homework, Relay Run and unit tests; weights are tuned so the call predicts real performance better every month.
4. Children's speech in Indian languages and dialects improves with use.
Honest note: in the prototype the scoring is a transparent rubric; accuracy claims need pilot data.

## 7. English homework and Relay Run
- Each question shows an English key-word card before the child answers.
- The child answers by voice in English. Idea right but in Hindi → "Sahi idea! Ab English mein bolo" + model sentence, retry.
- Two verdicts per answer: **idea** and **English**. Teachers see both.
