# Milestone 2 (Nov 14) — Student 1 + Student 2 integration handoff

This document describes the **actual** repository implementation and the remaining
Student 3 dependency. It is not proof that live AI has been tested with credentials.

## What Student 1 + Student 2 have finished

- Authenticated FastAPI document / concepts / round / ask / submit / dispute APIs.
- Database persistence, three-question limit enforced by server, answer-key privacy,
  safe retries, owner-only document/round access, completed/applied progress.
- A working Next.js workspace to upload PDF / typed notes, review or approve concepts,
  start an investigation, resume an unfinished investigation, and read passage references.
- A fully integrated investigation UI with mobile suspect tabs, source-page citation
  buttons, question counter, loading and error states, diagnosis + separate application
  answer, persisted feedback and dispute submission.
- The question form reuses the same `Idempotency-Key` after an uncertain network error.
  It stores the pending request in `sessionStorage` and can check saved history before
  retrying. On a successful response, that draft is cleared.
- **23 automated backend tests passing** in this snapshot, including a full database
  round using a deliberately fake test-only AI adapter. **These do not test real AI.**

## Configuration (local Milestone 2 mode)

1. From `backend/`, install `python -m pip install -e '.[dev]'` and copy `.env.example`
   to `.env` if needed. Local `.env` is now loaded automatically from its absolute path.
2. Configure `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `DATABASE_URL`, `STORAGE_BACKEND=local`,
   `FRONTEND_ORIGIN=http://localhost:3000`.
3. For a working investigation from **manually verified lecture text**, set:

   ```dotenv
   AI_MODE=live
   CONCEPT_EXTRACTION_MODE=manual
   OPENAI_API_KEY=YOUR_PRIVATE_API_KEY
   ```

   `CONCEPT_EXTRACTION_MODE=manual` creates editable **source drafts**, not AI concepts.
   Users must correct and approve the draft before starting. Student 3's real
   `generate_investigation_round()`, `generate_suspect_replies()` and
   `grade_submission()` still need to be implemented to make real rounds work.
   `CONCEPT_EXTRACTION_MODE=auto` uses `extract_concepts()` too when AI_MODE is live.
   **Never present manual drafts as automatically extracted topics.**
4. Run from backend: `python -m pytest -q`, `alembic upgrade head`, then
   `python -m uvicorn app.main:app --reload --port 8000`.
5. In `frontend/.env.local`, set:

   ```dotenv
   NEXT_PUBLIC_DATA_MODE=live
   NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
   NEXT_PUBLIC_SUPABASE_URL=https://YOUR_PROJECT.supabase.co
   NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=YOUR_PUBLIC_KEY
   ```

   From `frontend/`, run `npm ci && npm run typecheck && npm run build && npm run dev`.
   The Next.js server should be at http://localhost:3000.
6. Test using a real Supabase login, not a test-token stub.

## Student 3 exact handoff (do not change these signatures)

Implement in `backend/app/ai/interface.py`:

```python
extract_concepts(passages: list[PassageInput]) -> ConceptMapExtraction
generate_investigation_round(concept: ExtractedConceptItem,
                              passages: list[PassageInput]) -> RoundSetup
generate_suspect_replies(round_context: RoundSetup,
                         passages: list[PassageInput],
                         dialogue_history: list[DialogueTurn],
                         student_question: str) -> SuspectDialogueResponse
grade_submission(round_context: RoundSetup,
                 passages: list[PassageInput],
                 selected_suspect: str,
                 student_explanation: str,
                 student_application_answer: str) -> AssessmentResult
```

The backend validates source/page references; all missing functions currently raise
`NotImplementedError`, which correctly yields HTTP **503 AI_NOT_READY**. No generated
answer key is included in `GET /api/rounds/{id}` or the `/ask` responses. Only
`POST /submit` reveals feedback. Student 3 must test actual model calls and citation
quality with the chosen lecture; successful fake unit tests don't prove that.

## Five-minute demo order

1. Sign in (Student 2); show a prepared, verified real lecture excerpt through the
   **Typed notes** option. Explain that automatic PDF understanding needs improvement.
2. Show the source passage and **manual review** concept; edit the title and summary
   based on the real excerpt; approve.
3. Start investigation; confirm the two real AI claims appear (Student 1).
4. Ask one or two free-form questions; click cited page buttons to open the precise
   source page. Confirm replies follow the actual question, not a script.
5. Diagnose, explain reasoning and answer a new application question; show real
   server grading, the separate concept/application results and their citations.
6. Refresh after a question and after grading; show persisted history, progress, and
   the server cap (fourth question rejected). In the workspace, completed progress
   should remain visible after refresh.

## Acceptance test checklist

- [ ] Supabase signup and authenticated API access (local live env)
- [ ] Typed-notes upload + original evidence + manual concept approval
- [ ] Real AI generation on an approved concept (requires Student 3)
- [ ] Two real suspect replies and source citations (requires Student 3)
- [ ] Server 3-question cap; fourth direct API request rejected
- [ ] Source drawer opens cited page from suspect claim, dialogue and feedback
- [ ] Grading works with a real student explanation (requires Student 3)
- [ ] Refresh/question history/grade/dashboard persist
- [ ] Two-account document/round isolation
- [ ] Browser mobile tab and keyboard interactions; no console errors
- [ ] Initial HCI task observation + notes (Student 3)

## Honest fallback (if Student 3 is not ready)

Set `NEXT_PUBLIC_DATA_MODE=mock`, restart Next.js, and visit
`/investigate/demo-tcp-handshake`. This is a **separate synthetic demo** with predefined
responses and simplistic grading, not live AI and not the uploaded source. The backend
will *not* pretend to generate AI: live calls still return 503 until functions are ready.

## Not part of the Nov 14 code delivery

- Improved visual/semantic PDF parsing: still planned for Milestone 3; PyMuPDF
  remains the parser, so choose the typed-notes path for verified input.
- Production Vercel/Railway deployment or Sentry; not tested in this handoff.
- Full 5–8-session HCI evaluation or formal WCAG 2.2 audit; Student 3 and team
  still own those for subsequent milestones.
