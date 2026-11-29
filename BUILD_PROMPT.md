# Relay — Claude Code build prompt (demo-ready prototype)

Paste this whole file into Claude Code in an empty repo that already contains this starter pack (`BUILD_PROMPT.md`, `docs/`, `seed/`). Work through the milestones in order. Commit after each milestone with a clear message.

---

## 0. Context

**Relay** is our entry for the Scaler × Wispr Flow "India Runs on Voice" hackathon (Round 2, Inclusive education). Deadline: **30 Nov 2026, 11:59 PM IST**. We submit a public GitHub repo, a ≤3-minute YouTube demo, a pitch deck PDF, and an optional live link.

**One line:** Relay is a voice-first homework loop that makes everyone accountable for a first-generation learner's learning, every day. The teacher says what she taught; the parent (who may not read) hears about homework by voice note; the child talks to Relay about the lesson in her own language, then does homework and a personalised practice run in English, by voice; the teacher gets a class report next morning.

**Read these before writing code:**
- `docs/understanding_call.md` — the core moat: how the call estimates understanding (scoring table, call script, worked examples).
- `docs/curriculum_foundation.md` — the five data layers and the NCERT ID scheme.
- `docs/teacher_agent_prompt.md` — the LLM prompt + keyless fallback for parsing a teacher's spoken log.
- `seed/sci7_ch10.json` — NCERT Curiosity Grade 7 Ch 10 "Life Processes in Plants": sections, pages, concepts (with keywords in English/Hinglish/Hindi and misconceptions), activities, all 10 end-of-chapter questions (paraphrased).
- `seed/sci7_ch10_bank.json` — the question bank: per concept, the call probes/hints/choices/misconception traps, Relay Run rungs 1–4 in English, stories in Hinglish, model English sentences, and scripted sample answers for 3 personas (Riya, Aman, Pooja).
- `seed/math7_ch8.json` — Maths chapter skeleton (log level only).
- `docs/design/*.dc.html` — the approved screen designs. They are a special canvas format, but the markup and inline styles are plain HTML/CSS: **copy colours, type, spacing, borders, shadows and layout from them exactly.** Ignore `<x-dc>`, `<helmet>`, `sc-if`, `sc-for` and the `DCLogic` script; read them as templates.

---

## 1. Hard requirements (judging will fail without these)

1. **`docker compose up` starts the whole app on port 3000** (`ports: - "3000:3000"`) and shows the demo home page. No other setup.
2. **Works with NO API keys and NO `.env` file.** Every flow must complete end to end in keyless mode. Keys only improve quality. Show a badge: "Demo mode · no keys needed" or "AI mode".
3. `.env.example` lists every env var with placeholder values. Never commit real keys.
4. **Voice-first:** every main task is done by speaking. Use the browser Web Speech API (`SpeechRecognition` for STT, `speechSynthesis` for TTS; `hi-IN` for Hindi/Hinglish turns, `en-IN` for English turns). Chrome is the target browser.
5. **Every voice step also has "Use sample answer"** (scripted persona answers from the bank) and a small text box fallback, so a judge with no mic, no Hindi, or a non-Chrome browser can finish every flow.
6. **Each browser gets its own sandbox** (cookie `relay_sid`). Several judges on the live link never see each other's state. "Reset demo" restores only your sandbox.
7. The README explains: what Relay is, how to run, the demo path, keyless vs AI mode, env vars, and "built by voice with Wispr Flow".

---

## 2. Stack (keep it simple, one container)

- **Backend:** Python 3.12, FastAPI, SQLModel/SQLite, Pydantic. Business logic in plain Python modules with pytest tests.
- **Frontend:** React + Vite + TypeScript, React Router. Built to static files and served by FastAPI.
- **Docker:** one multi-stage `Dockerfile` (node build → python runtime), `docker-compose.yml` exposing 3000. `uvicorn` on 0.0.0.0:3000.
- **Fonts:** Google Fonts `Baloo 2` (headings, has Devanagari), `Hind` (body, has Devanagari), `IBM Plex Mono` (labels).
- **Optional AI (only if keys set):** `ANTHROPIC_API_KEY` (Claude, for teacher-log parsing, answer judging, story/variant generation), `SARVAM_API_KEY` (better Hindi STT/TTS; optional, behind an interface). Wrap each in a provider interface with a keyless implementation.
- **Sync between phones:** frontend polls `GET /api/sync?since=<version>` every 1 s; each sandbox has a monotonically increasing `version` bumped on every write. (SSE is fine too, but polling is enough.)

Sandbox implementation: build `data/seed.db` at startup from the seed JSON + generated school data. On first request without a cookie, copy it to `data/sandboxes/<sid>.db`. Reset = copy again. Clean up sandboxes older than 48 h on startup.

---

## 3. The world (seed this deterministically)

- **School:** "Govt. Composite Vidyalaya, Gorakhpur" (fictional). English-medium setting: `exam_language = "en"`, `home_language = "hi"`.
- **Class 7, sections 7A and 7B**, 30 students each (60 total), each with one guardian (name, relation, phone placeholder `+91-90000-000xx`, `reads_text: false` for most).
- **Teachers:** Mrs Sharma (`honorific: "Sharma ji"`, Science, 7A + 7B, full flow). Mr Verma (`"Verma ji"`, Maths, 7A + 7B, **log only**).
- **Timetable:** Mon–Sat. Sharma: 7A period 3 (10:20), 7B period 5 (12:10). Verma: 7A period 2, 7B period 4.
- **Hero students in 7B:** Riya Yadav (average), Aman Kumar (struggling), Pooja Singh (strong). Other 57 students: generate plausible North Indian names, deterministic (fixed random seed), with varied concept mastery.
- **History: 5 school days before "today" (Mon 30 Nov 2026)** for 7B Science, matching the design:
  - Tue 24: 10.1 · continues · homework 2 Qs · 28/30 done
  - Wed 25: 10.2.1 starch test (Activity 10.2) · continues · Relay Run only · 27/30
  - Thu 26: 10.2.1 · revision · 25/30
  - Fri 27: no class (test)
  - Sat 28: 10.2.1 Activity 10.3 · continues · 27/30
  - 7A is one step ahead (already logged today, 10.2.2–10.2.3).
  Generate sessions, attempts and concept mastery for those days so streaks, reports and "weak concepts due" have real data. Riya has a 5-day streak; Aman missed 3 of 5 days.

---

## 4. Data model (SQLModel tables)

Curriculum (from seed JSON, read-only): `chapter`, `section`, `concept`, `activity`, `question` (book questions), `bank_item` (call probes + run rungs).

School: `school`, `class_section`, `teacher`, `subject`, `assignment(teacher, section, subject)`, `period(section, day, start, assignment)`, `student`, `guardian`.

Daily loop:
- `teaching_log(id, assignment_id, date, status[draft|confirmed|no_class], sections_covered[], activities_done[], teacher_examples[], continuity[continues|revision|gap], gap_sections[], raw_transcript, confirmed_at)`
- `homework(id, teaching_log_id, status[none|assigned], approved_at, est_minutes)`
- `homework_item(id, homework_id, source[book|teacher], question_id?, custom_text?, keywords[], order)`
- `student_day(id, student_id, date, subject, state[not_started|leg1|leg2|leg3|done], paused_at?, understanding_pct, concept_levels{}, misconceptions[])`
- `call_turn(id, student_day_id, phase[recall|probe|trap|stretch|close], concept_id?, prompt, answer, help_level[none|probe|hint|choice], credit)`
- `attempt(id, student_day_id, leg[homework|run], item_ref, rung?, answer, idea_ok, english_ok, tries, story_shown)`
- `concept_mastery(student_id, concept_id, level 0–4, last_seen, due_on)`
- `notification(id, to[guardian|teacher], kind[hw_heads_up|nudge|day_summary|teacher_nudge|teacher_report], text, audio_text, created_at, played_at?)`
- `sandbox_meta(version, clock, scenario)`

---

## 5. The four experiences

Design reference files: `docs/design/Main.dc.html` (teacher Today) … `DemoStage.dc.html`. Match them.

### 5.1 Teacher portal — `/teacher` (choose Sharma or Verma)
Visual: "printed school register". Paper `#FAF4E4`, cards `#FFFDF7`, ink `#1E2A3A`, muted `#5B6472`, rules `#E6DCC4` / `#CFC3A6`, track red `#C4452F` (lane stripe under headers), green `#1D7A55`, ochre `#F6D58A` / text `#8A5A12`. 2 px ink borders, 10–12 px radius, hard offset shadows (`4px 4px 0 #1E2A3A`), mono uppercase labels, rotated stamp badges (LOGGED, CONTINUES, REVISION, SENT).

- **WhatsApp doorbell** (`/wa/teacher/:id`): a simulated WhatsApp thread. At 2 PM: "Namaste Sharma ji 🙏 Aaj 2 classes log karni hain" + link "Open tasks". Next day 8 AM: "Report ready" + link.
- **Today** (`Main.dc.html`): post-class tasks by period with status, yesterday's homework results per class, chapter progress bars per class, bottom nav Today / Classes / Reports.
- **Task · Step 1 Teaching log** (`TeacherLog.dc.html`): Relay asks "Kal aap {last_section} ({page}) tak the. Aaj {section} mein kya padhaya?" Big mic + "Use sample answer". Show the transcript, then "Relay understood": sections + pages, activities shown, her examples. **Continuity check** vs the last confirmed log: `continues` (starts at next section), `revision` (same sections again), `gap` (skipped a section: "10.2.2 chhoot gaya?"). Chips to correct it. Buttons: "Change by voice" / "Sahi hai → Homework".
  - Parsing: keyless = the fallback rules in `docs/teacher_agent_prompt.md` (regex for pages, keyword match against section titles/concept keywords, page→section mapping from the seed). With key = Claude using that prompt.
- **Task · Step 2 Homework** (`TeacherHomework.dc.html`): suggestions = book questions (`Let Us Enhance Our Learning`) whose `section_ids` are all taught (cumulative up to today). Show full paraphrased text, page, section and how Relay will ask it. Untaught ones hidden with a one-line reason ("Q1, Q3, Q5 · topics not taught yet"). Tap to tick. "Add your own question by voice" (adds a `teacher` item; keyless: keywords = nouns of the question). "No homework today · Relay Run only". Live estimate. "Send to 30 families at 4 PM" → confirmation stamp.
- **Report** (`TeacherReport.dc.html`, next day 8 AM): finished / average understanding / on a streak; **Suggested next step** (re-teach the most-missed concept using her own example, or move on to the next section); "Who understood what" bars per concept; misconceptions flagged with counts; didn't finish list.
- **Class page** (`TeacherClass.dc.html`): chapter map with status per section and date, last 5 school days with continuity tags and completion, "needs a word today".
- **Maths (Verma):** Today + Step 1 log + class page only. No homework step; students get "Relay Run only" for Maths, or simply "No Maths homework today" in the prototype.

### 5.2 Student app — `/student/:id`
Visual: same ink and paper, but bright and chunky: page `#FFF6DD`, sunny `#FFC93C`, leaf `#2BB673`, sky `#3DA5F4`, coral `#FF6B5B`, grape `#7B61FF`, track `#D9503F`. 3 px ink borders, 16–22 px radius, `5px 5px 0 #1E2A3A` shadows, Baloo 2 ExtraBold headings. No times shown to the child anywhere.

- **Today** (`StudentHome.dc.html`): "Namaste, Riya!" + streak badge. One card per subject with homework. Science card shows 3 legs (1 Baat-cheet · 2 Ma'am's homework · 3 Relay Run) and one button **"Start Science homework"**. Maths card: "No homework · Relay Run only · Start". "Phone chahiye kisi ko? Ruk jao, progress save rahegi." Week strip.
- **Leg 1 · Baat-cheet** (`StudentCall.dc.html`) — the Understanding Call, in the home language. Implement exactly as `docs/understanding_call.md`:
  1. Free recall: "Namaste {name}! Aaj science mein kya padha? Apne shabdon mein batao." Then one "Aur kya?"
  2. Probes for today's concepts not yet evidenced (max 3): open → hint → two choices.
  3. Misconception trap (from the bank; correct answer is "no").
  4. Stretch only if score ≥ 60%.
  5. Close: "Shabaash! Ab homework English mein karte hain."
  Show the transcript as chat bubbles and a live "What you know already" card (✓ / ~ / ?) per concept. Store each turn with `help_level` and `credit`. Compute `understanding_pct` (today's new concepts weight 2, carried-over weight 1). "Pause" saves state.
  - Keyless judging: normalise text (lowercase, strip punctuation; transliterate common Devanagari words to Roman via a small map) and match concept keywords from the seed. Answers like "pata nahi", "nahi pata", "don't know" = no evidence. Trap: detect agreement ("haan", "yes", "sahi") vs disagreement ("nahi", "no", "galat").
- **Leg 2 · Ma'am's homework** (`StudentStory.dc.html`) — English only. Order: weakest concept first. Each question shows "Useful words" chips (English keywords). The child answers by voice (`en-IN`). Two verdicts per answer: **idea** (keywords in any language) and **English** (answer is mostly English words and uses ≥1 English keyword). Idea right but in Hindi → "Sahi idea! Ab English mein bolo" + model sentence, retry. Idea wrong/partial → play the concept's Hinglish **story** (TTS), then "Try again in English". Correct → "Idea ✓ · English ✓ · baton passed".
- **Leg 3 · Relay Run** (`StudentRun.dc.html`) — adaptive ladder in English, 6–8 questions:
  - Concepts in order: today's gaps (lowest call level first), then spaced-review concepts due today from `concept_mastery`.
  - Start rung per concept = call level: 0–1 → r1, 2 → r2, 3–4 → r3.
  - Correct → climb one rung (if at r3+ also move to next concept). Wrong → story + retry one rung lower (r1 floor). Two misses on a concept → mark weak, set `due_on = tomorrow`, move on.
  - Score = **height**: sum of highest rungs reached, shown as "batons" on a running track. Show result card: batons, streak, a title from score bands (e.g. "Patta Expert"), "better than X% of 7B tonight", and "Kal Relay poochega: …".
  - Update `concept_mastery` (level = highest rung reached; `due_on` = +1 / +2 / +4 / +7 days by level).
- When all legs are done, mark the subject done and update the streak.

### 5.3 Parent — `/parent/:id` (WhatsApp-style, `ParentWhatsApp.dc.html`)
- Voice notes only (play button + waveform). "Show text" toggle for judges, off by default for real parents.
- **4 PM heads-up** (after teacher confirms homework): "Namaste! Aaj Riya ko science ka homework mila hai. Usse lagbhag {mins} minute phone chahiye hoga. Aaj jab bhi aap free hon, phone de dijiye." No reply needed.
- **8 PM nudge** (only if not started): "Riya ka homework abhi baaki hai. Jab bhi ho sake, phone de dijiye."
- **Day-end summary** (9 PM, or as soon as every subject is done): done or not, understanding in plain words (≥70% "achhi tarah samjha", 40–69% "aadha se zyada samjha", <40% "abhi aur practice chahiye"), one thing she fixed herself, "English mein jawab diya", one thing to praise, streak.
- TTS plays the note (`hi-IN`). Mic is only for questions.

### 5.4 Guided demo — `/demo` (`DemoStage.dc.html`)
- Header: timeline of scenes, scenario select, Reset, mode badge.
- **Three LIVE phones side by side** (Teacher, Student, Parent), each rendering the real app routes for that persona inside a phone frame (390×844 scaled to fit), all on the same sandbox. The active phone is highlighted; others dimmed but still live.
- Narrator card: kicker, headline, narration, Back / Try it yourself / Next. **Next performs the scene's action with sample data** (e.g. teacher speaks the sample log, approves Q4 + Q2 + her own question; Riya does the call with the Riya persona) and advances the sandbox clock. "Try it yourself" just focuses the active phone.
- Scenes: 0 Problem · 1 (2:00 PM) teacher log · 2 homework approval · 3 (4:00 PM) parent heads-up · 4 (phone free) Riya leg 1 · 5 legs 2–3 · 6 (9:00 PM) parent summary · 7 (next day 8 AM) teacher report · 8 Recap.
- **Scenarios** (apply to the sandbox, then restart the scenes): Normal day · Teacher skipped a section (gap flag) · No homework today (Relay Run only) · Struggling student (use Aman) · Parent didn't respond (8 PM nudge fires) · Untaught question assigned (show the warning).
- Responsive: on narrow screens show one phone with tabs.

### 5.5 Demo home — `/`
"Relay — what's taught in class, carried home." Buttons: **▶ Guided demo** (recommended) and **Explore as Teacher / Student / Parent** (persona pickers: Sharma, Verma; Riya, Aman, Pooja, any student; any guardian). Note: "Works best in Chrome. Mic optional."

Global **Demo controls** drawer on every page: clock (2:00 PM · 4:00 PM · 8:00 PM · 9:00 PM · next day 8:00 AM), scenario, Reset.

---

## 6. API (suggested)
`GET /api/sync?since=` · `POST /api/demo/reset` · `POST /api/demo/clock` · `POST /api/demo/scenario`
`GET /api/teacher/:id/today` · `POST /api/log/parse` (transcript → draft) · `POST /api/log/:id/confirm` · `GET /api/log/:id/suggestions` · `POST /api/homework` · `GET /api/report/:section/:date` · `GET /api/class/:section`
`GET /api/student/:id/today` · `POST /api/session/start` · `POST /api/call/:day_id/turn` (answer → next prompt + updated concept card) · `POST /api/homework/:day_id/answer` · `POST /api/run/:day_id/answer` · `POST /api/session/:day_id/pause`
`GET /api/parent/:id/thread` · `POST /api/notification/:id/played`

All engines (log parser, suggestion filter, call engine, homework judge, run ladder, report builder, parent summary) live in `backend/relay/engines/` as pure functions with pytest tests, including the worked examples in `docs/understanding_call.md` (Riya ≈ 64%, Aman ≈ 3%).

---

## 7. Milestones (commit after each)

1. **Skeleton:** repo layout, Dockerfile, compose on 3000, FastAPI serving the Vite build, `/` page, `.env.example`, README stub. `docker compose up` works on a fresh clone with no `.env`.
2. **Data:** models, seed loader for curriculum + bank, school generator, 5-day history, sandbox copy + reset, `/api/sync`.
3. **Teacher Science flow:** Today → Step 1 (keyless parse + continuity) → Step 2 (suggestions, own question, no homework) → sent; class page; doorbell thread.
4. **Student flow:** Today → Leg 1 call engine → Leg 2 English homework judge + stories → Leg 3 Relay Run ladder → result; pause/resume; streak.
5. **Parent thread** + notifications (heads-up, nudge, day summary) + **teacher next-day report**.
6. **Guided demo** with three live phones, scenes, scenarios, clock.
7. **AI mode:** Claude provider for teacher-log parsing (use `docs/teacher_agent_prompt.md`), answer judging and story variants; Sarvam provider optional. Everything still passes keyless.
8. **Polish + verify:** match the design files, loading/empty states, accessibility (real buttons, labels, 44 px targets, contrast), README final. Fresh clone → `docker compose up` → complete the whole guided demo with "Use sample answer" only, in a clean browser.

## 8. Quality bar
- The guided demo must run start to finish in under 4 minutes with no mic and no keys.
- No placeholder lorem ipsum. Use the seed content.
- Keep copy as in the designs (Hinglish for teacher/parent/call, English for homework and Relay Run).
- No emoji in UI chrome except the 🙏 in WhatsApp text; use inline SVG icons.
- Code is ours, written now, clearly structured; aim well beyond 300 lines of original code.
