# Milestone 2 — Team rehearsal and discussion

**Date:** 14 November 2026 | **Purpose:** demonstrate an AI-backed investigation with saved progress, source references, and initial usability findings.

### 5-minute demonstration order

1. **0:00–0:40 — Student 2:** Supabase sign-in, private workspace and saved lectures.
2. **0:40–1:20 — Student 2:** Paste **verified** lecture notes, show source preview, edit and approve a manual concept. Avoid claiming imperfect PDF parsing is solved.
3. **1:20–2:10 — Student 3:** Show the model provider selected in server `.env` (never reveal key), explain concept/case grounding and two suspects.
4. **2:10–3:30 — Student 1:** Ask 2–3 live questions, open a source-page citation, explain the three-question cap.
5. **3:30–4:20 — Students 1 & 3:** Submit diagnosis, explanation and application answer, show the two distinct grading dimensions.
6. **4:20–5:00 — Student 2:** Refresh round to prove persistence, explain isolation and progress; Student 3 presents genuine initial HCI observations if available.

### Prior-to-presentation gate

- `cd backend && python -m pytest -q` passes.
- `cd frontend && npm ci && npm run typecheck && npm run build` passes on the presenting machine.
- Both servers run, Supabase session works, and **one external model call succeeds** with your actual configured provider.
- Complete one fresh round using the same notes planned for the professor; do not rehearse with an untested PDF.
- Test and rehearse a fallback: frontend in `mock` mode, local `npm run dev` (synthetic, visibly labeled).
- Confirm a user who isn't signed in cannot access private workspace/round APIs.

### Honest limitations

The selectable-PDF PyMuPDF extraction is unreliable for some diagrams/tables/equations. In this milestone use human-verified typed notes. Automated HCI observations must be authentic—do not manufacture testers or measurements. External model quality and deployment have not been certified by the offline unit suite.

### Responsibility split

- **Student 1:** responsive investigation UI, question input, citation drawer, diagnosis, feedback, error states.
- **Student 2:** authentication, passages, concepts, private database-backed rounds, concurrency-safe question cap, saved assessment and deployment preparation.
- **Student 3:** source-grounded concept/case generation, stateful replies, evaluation rubric, and HCI usability protocol/results.
