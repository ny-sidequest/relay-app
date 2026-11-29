# Relay starter pack

1. Create an empty GitHub repo (public), e.g. `relay-hackathon`, and clone it.
2. Copy everything in this folder into the repo root and commit: `git add . && git commit -m "Relay starter pack: specs, seed data, designs"`.
3. Open the repo in Claude Code and say:
   > Read BUILD_PROMPT.md and every file it lists, then build Relay milestone by milestone. Commit after each milestone.
4. Dictate follow-up instructions to Claude Code with Wispr Flow (the hackathon wants the build done by voice).
5. Before submitting: fresh clone on another machine → `docker compose up` → open http://localhost:3000 in Chrome → run the Guided demo with "Use sample answer" only.

Contents
- `BUILD_PROMPT.md` — the full build brief.
- `docs/understanding_call.md` — how the call measures understanding (the moat).
- `docs/curriculum_foundation.md` — data layers and NCERT IDs.
- `docs/teacher_agent_prompt.md` — teacher-log parsing prompt + keyless rules.
- `docs/design/*.dc.html` — approved screen designs (copy styles from the markup).
- `seed/sci7_ch10.json`, `seed/sci7_ch10_bank.json`, `seed/math7_ch8.json` — content.
