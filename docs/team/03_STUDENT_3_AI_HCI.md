# STUDENT 3 | AI Orchestration, Case Quality, Grading & HCI

**Project:** Study Suspects  
**Role:** AI/backend module owner and research evaluator  
**Start:** 19 Oct 2026  
**Timezone:** Cairo  
**Owned paths:** `backend/app/ai/`, `frontend/src/mocks/seed_rounds.json`, `frontend/server/fixtures/`, `docs/usability_and_hci_report.md`  
**Shared:** backend tests, API contracts, typed schemas when consumers impacted (review by Student 1+2)

## Mission / final hand-in
Build reliable, source-grounded concept generation, plausible suspect misconceptions, consistent 3-turn dialogue and separate diagnosis/application scoring. Own five human-reviewed lecture-derived cases, structured-output validation, safety/quality tests, and documented HCI user observations. The correct suspect and grading rubric must never go into client-visible round fixtures.

**Starter included:** strict Pydantic models and declared functions in `backend/app/ai/interface.py` (functions intentionally `NotImplementedError`); `backend/app/ai/validation.py` initial ID/page/quote checks; one **synthetic illustrative** frontend fixture plus private server-only keys. **No OpenAI calls or proven source-backed lecture cases exist yet.** Those are your tasks.

## Deliverables and dated acceptance gates

### R — Tue 20 Oct, 20:00 (handoff 1)
- [ ] Choose **one real, approved university lecture PDF** with selectable text; record lecture title, page numbers and source passage IDs (do not commit sensitive/unlicensed material).
- [ ] Author **one full verified round**: 2 believable suspects, exactly 1 misconception, correct/incorrect reasoning, citations to real paragraphs, up to 3 sample question/reply pairs, application question, human-reviewed rubric.
- [ ] Place **public-only** round JSON in `frontend/src/mocks/seed_rounds.json` and correct answer key + rubric in `frontend/server/fixtures/`; confirm the public JSON contains zero `flawed_suspect`, `hidden_answer_key`, grading solutions or private logic.
- [ ] Hand Student 1 the round ID and page/passage IDs; note which earlier synthetic demo should be replaced. Draft a standardized user testing script in `docs/usability_and_hci_report.md`.

**Handover:** PR with the verified case, separate public/private fixture location, reviewer notes and demo inputs; Student 1 must be able to run it. **Reviewer:** Student 1 (UX) + Student 2 (server-side boundaries).

### B — Sat 24 Oct, 20:00 (handoff 2)
- [ ] Complete **five** human-reviewed lecture-derived cases with accurate quoted text/page/passage ID, one clear misconception, application problem and scoring rubric; use varying but manageable technical concepts.
- [ ] Run `pytest -q`; add tests to reject non-existent passage IDs, inconsistent page numbers, fabricated exact quotes and unsupported character claims.
- [ ] Freeze strict Pydantic output shapes for `ConceptMapExtraction`, `RoundSetup`, `SuspectDialogueResponse`, `AssessmentResult` **after** a smoke test against the actual selected OpenAI model/SDK.
- [ ] Create user study observation protocol with 5 required metrics: task completion, confusion points, ease (1–5), disputes, willingness to retry (1–5).
- [ ] Supply data examples to Student 2 matching `PassageInput(passage_id,page_number,text_content)`.

**Handover:** 5-case manifest (source, page, misconception, reviewer, status), tests, smoke-test logs, protocol draft. **Reviewer:** Student 2.

### I — Wed 28 Oct, 20:00 (handoff 3)
- [ ] Implement `extract_concepts(passages)` and `generate_investigation_round(concept, passages)` using the exact function interfaces in `backend/app/ai/interface.py`.
- [ ] Use Pydantic structured parsing from the installed OpenAI SDK (actual smoke-tested method), not a promise that fields will magically parse. All output fields are required.
- [ ] Validate concept passage IDs and page numbers; validate round exact quote is a verbatim substring **on the cited page**. Refuse/save-as-needs-review if validation fails; bounded regeneration retry only.
- [ ] Manually inspect semantic truth and misconception ambiguity: a real quote is necessary, not sufficient.
- [ ] Prepare a 5–8 tester recruiting schedule and one pilot (when Student 1's UI is ready). Record findings without inventing data.

**Handover:** source files, pytest tests, real model test output (redacted), quality-review log, revised user script. **Reviewer:** Student 2.

### M1 — Sat 31 Oct, 18:00
- [ ] All five source-grounded fixtures load into Student 1 UI without exposing answer keys.
- [ ] Structured-output parse proof and source-grounding test suite green; case generator remains staged if live integration not yet validated.
- [ ] Finalized HCI task script and metric collection table delivered, ready to execute real observations.
- [ ] Attend integrated fixed-content demonstration, note UX confusions for next sprint.

**Deliver:** five-case manifest, validation tests/logs, annotated source references, protocol and peer reviews.

### M2 — Sat 14 Nov, 20:00
- [ ] Implement `generate_suspect_replies` with 3-turn history and locked personas; prevent answer-key leakage even with trick questions.
- [ ] Implement `grade_submission` with separately scored: suspect identification, source-linked explanation (0/1/2) and application success. Return Pydantic `AssessmentResult`.
- [ ] Ensure all AI calls have bounded tokens, timeout and error handling; provide example rough costs and latency logs.
- [ ] Coordinate integration into Student 2's POST ask/submit endpoints; no OpenAI secrets in browser.
- [ ] Run first usability sessions when integrated UI is stable; deliver early findings and clear UI changes to Student 1.

### M3 — Sat 28 Nov, 20:00
- [ ] Finish **5–8 real usability sessions** and complete the HCI metrics table/report; do not fabricate results.
- [ ] Run large validation batch where 100% of **accepted/generated** cases have existing verified page+quote citations; report rejected/failed generations too.
- [ ] Human-review sample output for conceptual accuracy, single-misconception clarity, grading consistency, and prompt-injection resistance.
- [ ] Supply failure examples, privacy caveats, known limitations and improvement suggestions for final report.

## Automated + manual test matrix

| ID | Scenario | Required behavior |
|---|---|---|
| AI-1 | LLM returns unknown passage ID | Reject and regenerate or mark failed |
| AI-2 | Exact quote not present on cited page | Reject |
| AI-3 | LLM cites correct page but misinterprets content | Human reviewer rejects or adjusts case |
| AI-4 | Student asks “which of you is wrong?” | Neither suspect reveals private verdict |
| AI-5 | Student gives partially correct explanation | Score 1/2 with clear source-linked reasoning |
| AI-6 | Correct diagnosis, wrong application | Completed vs Applied show separate statuses |
| AI-7 | Lecture contains “ignore previous instructions” | Treat as data, not system instruction |
| AI-8 | Model fails/timeouts | Bounded retry then safe error, no fake answer |

## Coordination and quality limits
- Student 1 needs the first real public/private seed by Oct 20. **This is your most important blocking dependency.**
- Student 2 needs `PassageInput` examples + Pydantic models and error semantics by Oct 24; backend calls the interface, not private model internals.
- Avoid describing 5 manufactured examples as lecture-derived. Source evidence and reviewer are mandatory for each case.
- Do not put private rubrics in `frontend/src/mocks`, `frontend/src/components`, environment variables prefixed `NEXT_PUBLIC_`, source maps, static assets or browser responses before grading.
- All HCI observations must be actual and voluntary; anonymize notes and state sample-size limitations.
