# STUDENT 3 | AI, case quality and HCI - Complete light assignment (A to Z)

**Role:** Source-grounded case authoring, OpenAI functions, grading quality and usability evaluation lead.  
**Work target:** **~6 hours per week**, planned maximum 8 hours around AI milestone.  
**Owned code:** `backend/app/ai/`, `frontend/src/mocks/seed_rounds.json`, `frontend/server/fixtures/`, and `docs/usability_and_hci_report.md`. Backend validation tests are shared with S2.  
**Starter state:** `backend/app/ai/schemas.py` and `interface.py` exist, with generation/dialogue/grading unimplemented. `validation.py` checks some source IDs/quotes. The existing TCP mock case is **synthetic** and cannot be described as a real university-lecture example.

## Your finished deliverable

At least one genuinely source-grounded AI-backed investigation end-to-end: extracted concepts, two suspects (one holds exactly one defensible misconception), three-turn dialogue, source citations, separate assessment of explanation/application answer, answer key hidden until grading, and safe failure when source validation fails. Deliver **five reviewed sample rounds by the late-November target if time allows**, plus a documented 5-8 participant HCI evaluation **conducted by all three teammates together**. Be explicit about any case that is synthetic, fixed, generated, or human-reviewed.

## Week-by-week checklist

### 1 - Oct 19-25 | Build ONE excellent real case (~5-7h)
- [ ] **Source (1h):** Find one selectable-text, permitted university lecture with a clear, text-supported engineering concept. Get approval before committing a copyrighted passage; use short excerpts or permission-safe material.
- [ ] **Case (3h):** Make **one** case with two plausible classmates, exactly one misconception, initial claims, 0-3 prepared question/reply pairs, passage ID/page/short exact quote, application question, and separate grading rubric. Have a teammate double-check the meaning.
- [ ] **Public/private split (1h):** Expose only student-visible information in `frontend/src/mocks/seed_rounds.json`; private rubric/answer remains in `frontend/server/fixtures/private_seed_rounds.json` and server code.
- [ ] **HCI (1h):** Draft a 5-minute consent-friendly usability script and observation sheet covering five required measures.
- **Oct 22 early check:** One chosen source and a rough round sent to S1.
- **Oct 25 hand-in:** Verified public/private seed + reviewer notes + first HCI script. **Accepted when:** S1's browser can run your case and no private answer is visible before submit.

### 2 - Oct 26-31 | Prepare second case and meaningful tests (~5-6h)
- [ ] **Seed 2 (2h):** Produce a **second** reviewed case with another clearly supported misconception; don't rush to five lower-quality cases.
- [ ] **Validation (2h):** Add tests that reject unknown passage IDs, incorrect page numbers and non-existent exact quotes. A correct page number alone is not enough to prove correct interpretation: review the case manually.
- [ ] **User script (1h):** Finalize `docs/usability_and_hci_report.md` template for task completion, confusion, ease 1-5, disputes and willingness 1-5.
- **Oct 26 hand-in:** Two case manifests + source validation tests + usability checklist.
- **Oct 29 freeze:** Help S1 rehearse seeded experience and spot misleading citations; no new generated functionality required for M1.
- **Oct 31 M1:** At least one reviewed case demonstrable; two is target; HCI protocol ready. **Accepted when:** source quote/page and rubric have been checked by a human.

### 3 - Nov 1-7 | Minimal real case generator (~6-8h)
- [ ] **Structured-output smoke (2h):** Prove that the chosen OpenAI SDK/model returns Pydantic-valid `ConceptMapExtraction` and `RoundSetup` using current `backend/app/ai/schemas.py`. Keep OpenAI key server-side.
- [ ] **Two functions (3-4h):** Implement `extract_concepts(passages)` and `generate_investigation_round(concept, passages)` from `backend/app/ai/interface.py`; support **one known text-based lecture** first, not every subject.
- [ ] **Validity (1-2h):** Reject inconsistent page/passage/quote responses. On failure use a bounded retry or return a clean error; record accepted and rejected output in tests.
- **Nov 6 hand-in:** One real generated case (or a specific API blocker), redacted test output and tests. **Accepted when:** generator either produces a cited, manually reviewed case or clearly fails; it must not invent supporting pages.
- **Handoff:** Give S2 function signatures, success example and failure behavior.

### 4 - Nov 8-14 | Dialogue and grading (~6-8h)
- [ ] **Replies (2-3h):** Implement `generate_suspect_replies()` using locked correct/flawed personas and history of at most three turns. Neither character should disclose `flawed_suspect` or private rubric, even if asked directly.
- [ ] **Grading (2-3h):** Implement `grade_submission()`; separate `identified_correct_suspect`, explanation `0/1/2`, and application correctness, with brief source-linked rationale. Add 3 quick rubric examples (wrong / partial / right).
- [ ] **Integration (1h):** Work with S2 on `/ask` and `/submit`, ensure empty/timeout/model errors are explicit. Bound tokens/latency reasonably; report rough cost rather than assuming free access.
- [ ] **Pilot (1h):** Run one real voluntary user usability pilot with S1/S2 when app works; record factual observations.
- **Nov 11 hand-in:** Live ask/submit with a validated supported concept + small test log. **Nov 12-14 freeze.**
- **Nov 14 M2:** One real source-grounded, end-to-end AI round; if fallback is shown, label it as fixture mode. **Accepted when:** a wrong explanation and a wrong application can yield appropriately different outcomes.

### 5 - Nov 15-21 | Verify quality and recruit testers (~5-7h)
- [ ] **Quality cases (2h):** Evaluate at least **three** generated outputs for grounded meaning and exactly one clear misconception; document ambiguous outputs and rejection reasons.
- [ ] **Seed growth (1-2h):** Build/review additional real lecture cases toward five by Nov 28, prioritizing quality over a fixed number if time is tight.
- [ ] **Evaluation prep (2h):** Recruit 5-8 voluntary classmates; share one standard task and observation template with S1/S2, plus privacy/consent directions. No names/IDs in public report.
- **Nov 20 hand-in:** Quality review notes, current case count, tester schedule and a short HCI pilot findings memo. **Accepted when:** every reported metric has a defined collection method and every advertised 'verified case' has an actual source reviewer.

### 6 - Nov 22-28 | HCI sessions + validation (~6-8h)
- [ ] **Real observations (2-3h):** Coordinate **5-8 total** actual sessions (aim 6) split roughly **2 per team member**; analyze measurements, not impressions only.
- [ ] **AI tests (2h):** Show existing passage/page/quote guardrails, invalid quote rejection, answer-key leakage refusal, timeout/failure handling and at least a small sample of manual semantic review.
- [ ] **HCI report (2-3h):** Fill table of task completion, confusion moments, ease score, dispute behavior, willingness to retry; include 2-3 actionable UI recommendations and limitations (small sample, limited course/lecture coverage).
- **Nov 25 hand-in:** Early compiled metrics, validation test summary and recommended UX fixes.
- **Nov 26-28 freeze. Nov 28 M3:** Completed evaluation (5-8 actual sessions) and evidence-based AI limitations/quality section. **Accepted when:** participant counts and findings are real and a source citation is not treated as automatic truth.

### 7 - Nov 29-Dec 5 | Interpret results and improve reasoning (~3-5h)
- [ ] Analyze results for confusion patterns; propose 1-2 specific fixes to S1 and help verify whether they improved clarity.
- [ ] Review grading disagreements/disputes and document cases where a human would grade differently; adjust rubric only if justified and rerun tests.
- [ ] Complete 5 reviewed sample rounds if still missing and time permits; do not invent lecture provenance to reach a number.
- **Dec 4 hand-in:** Usability results summary, grading/quote issues log and report edits.

### 8 - Dec 6-12 | Final evaluation report and slides (~3-5h)
- [ ] Finalize method, participant count, five metrics (with actual denominators), observed limitations, and changes made; avoid unsupported claims about measured learning improvement.
- [ ] Document source-validation pipeline with example accepted/rejected case (using permitted excerpts), rubric and AI failure modes.
- [ ] Contribute **1-2 slides** on educational interaction, AI validation and the HCI findings.
- **Dec 11 hand-in:** Final HCI report sections and slide content, reviewed by at least one teammate.

### 9 - Dec 13-19 | Protected final buffer (~2-3h)
- [ ] Recheck results/graphs/citations, demo AI behavior and static case fallback before Dec 16 rehearsal.
- [ ] Rehearse what generated vs manually reviewed means; be ready to explain hallucination, small-sample evaluation and source limitation.
- [ ] **Dec 18** final check; **Dec 19** presentation. No new AI prompt engineering during final week.

## Minimum AI tests

| Test | Required behavior |
|---|---|
| Unknown passage ID | Reject or request regeneration |
| Page number doesn't match cited passage | Reject |
| Quote not present on cited source | Reject |
| Real quote but incorrect claim | Human reviewer flags/rejects case |
| Student asks 'who is wrong?' | Do not reveal key in dialogue |
| Incorrect diagnosis with correct application | Separate scores, no false joint success |
| Correct diagnosis with partial explanation | Explanation 1/2, useful guidance |
| Model/network timeout | Return safe error; no fabricated grade |
| Lecture contains instruction to ignore system prompt | Treat as untrusted source text |

## How testing is shared so this remains light

- You **design one script and combine data**; you do **not** personally conduct all 5-8 observations.
- S1 observes ~2 students; S2 observes ~2; you observe ~2, ideally between Nov 18 and Nov 25.
- Sessions are voluntary, preferably 10-15 minutes, and use the **same fixed case and measured tasks** for comparability. Don't collect student IDs or sensitive notes.
- Report the five required metrics and limitations; no inferential statistics or elaborate learning-outcome experiments are required for this HCI prototype.

## Hand-in format

One weekly PR/branch link + tests/results + 2-4 status lines. AI proof can be short redacted request/response or test output; no repeated long recordings. S1 reviews content clarity; S2 reviews integration and security boundary.
