# AI extraction retry, assessment scores and interface polish

Apply this patch after the Upgrade, JSON Recovery, Resilient Upload, Random Suspects and Random Suspects Test Fix patches. No environment changes, dependency upgrades or database migration are required.

## AI extraction
- Long database passage IDs are mapped to short aliases before sending them to the model, then resolved server-side.
- If a batch fails JSON or grounding checks, simplified source-reference recovery is attempted. A failed or partially successful batch also gets up to three focused single-source attempts. Reference-only concepts remain unapproved; an existing source is not proof that a generated claim is correct.
- Short `Retry-After` responses (0–4 seconds) for HTTP 429/502/503/504 receive one extra request. Longer waits and provider failures are reported rather than repeatedly hitting the service.
- AI mode no longer silently changes to manual mode when live AI is disabled. Upload reports distinguish AI concepts, reference recovery drafts, manual drafts, pending sources, and failure notices.
- `POST /api/documents/{document_id}/retry-concepts` uses the authenticated owner's saved sources, up to 12 pending passages per request. It adds new concepts and removes only untouched, unused, unapproved fallback drafts covered by a new AI concept. Saved edits, approved concepts and prior investigations are preserved. Older drafts can be found by their original title and text. Save unsaved UI edits before retrying.
- The pre-existing `concepts_extracted` field retains its original approved-concept meaning for compatibility. `ai_concepts` includes AI-generated review drafts. Counts in extraction reports track generation events, not current approvals.
- A real AI provider can still be rate-limited, reject JSON, or fail to produce a grounded concept. Manual drafts are the last safe fallback; do not claim the AI succeeded in those cases.

## Assessment (6 marks)
- 2 marks for identifying the correct suspect, determined by the server's stored answer key.
- 0–2 marks for the explanation, judged by the AI using the source.
- 2 marks for a correct application answer, otherwise 0, based on the existing AI pass/fail field.
- Components are independent. The result displays each mark, deductions, feedback and total. Legacy stored submissions can be scored from the recorded selection and existing feedback without regrading. Existing progress criteria remain: correct suspect and explanation >=1 mark completes a concept; application must also pass to mark it applied. Once applied, a subsequent weaker attempt does not downgrade progress.
- Demo grading remains an illustrative heuristic, not a live AI assessment.

## Verification
Run `python -m pytest -q` in backend and `npm run typecheck` / `npm run build` in frontend. Backend tests use fake AI responses; live Groq behavior and browser appearance require a local smoke test. Upload a previously troublesome lecture, inspect the extraction report, retry pending material, and complete new rounds with both correct and wrong selections and application answers. Reload to confirm the scores persist.
