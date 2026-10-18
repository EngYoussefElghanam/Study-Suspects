# Study Suspects | Master roadmap, A to Z

**Project window:** Mon 19 Oct -> Sat 19 Dec 2026. **Timezone:** Africa/Cairo. **Workload:** S1 ~6h/week, S2 ~7h/week, S3 ~6h/week; **no regular expectation above 8h each**. Times are estimates, not guaranteed. Scope is limited to the HCI university prototype in the proposal.

## 1. What we're building (the true minimum)

**Product journey:** Sign-in -> upload PDF/typed notes -> show usable passages/page references -> edit/approve concept -> launch a round -> two believable suspects -> ask 0-3 questions -> diagnose/explain/apply -> source-based grading -> distinct progress status -> resume/review -> optional feedback dispute.

**AI journey:** passages -> Pydantic concept extraction -> concept + passages -> validated two-suspect case -> safe stateful replies -> server-side grading. **Source checks:** exact quotation and passage ID/page match; separate manual check of meaning. Reject/flag invalid generations rather than making up corrections.

**Evaluation:** 5-8 voluntary classmates, five metrics: task completion, confusion points, ease of use, feedback disputes, willingness to try another round. Every tester session must be real; split observation work across the team (S1 observes ~2, S2 ~2, S3 ~2) and have S3 compile/analyze findings. Do not assert proven learning gains from a small usability sample.

## 2. Scope-cut policy (avoid burnout)

| Feature | M1 Oct31 | M2 Nov14 | M3 Nov28 | Final Dec19 |
|---|---|---|---|---|
| Local fixed-content round | **Must work** | Backup | Backup | Backup |
| Responsive questioning, citations, diagnosis, feedback | **Must demo** | Connected to backend | Usability polished | Stable |
| Login | Minimum email login target | Protected production routes | Google OAuth if time/course demands | Stable |
| PDF/notes ingestion | Real selectable text extraction target; visible preview | Persisted per user | Validation polish | Stable |
| Concept list | Editable review; fixture/manual concepts if real AI not ready | AI concepts for supported input | Reliable failure handling | Stable |
| DB, server cap, saved submissions | Not required for fixed demo | **Must work** | Regression tested | Stable |
| Live AI generator/dialogue/grader | Schema smoke test optional | **One fully live supported path** | Validated + fallback | Stable |
| Disputes and resume dashboard | Display stub only | Minimal resume | Working, if time | Final |
| HCI testing | Script + pilot dry run | 1-2 actual pilots | **5-8 completed** | Write-up/changes |
| Deployment | Local enough | Preview optional | **Live public or instructor-accessible test link** | Final link + backup |
| Report/slides | Proposal artifacts | Findings skeleton | Complete technical content | **Final polish/rehearsal** |

**Explicit deviations from earlier team task list:** Five hand-reviewed seed cases and Google OAuth are *not* Oct 31 hard blocks in this lighter internal plan, though the earlier team build reference listed them. The course proposal references Google/email sign-in; confirm instructor acceptance for a phased login approach. Nothing listed as “target” is to be claimed complete without demonstration. If a formal rubric requires a feature by an earlier gate, replace optional tasks with that feature.

## 3. Milestone gates and realistic weekly cadence

### Week 1 | Oct 19-25 - Make foundations understandable (5-7h per student)

- **S1:** Run and inspect starter demo; produce 2 low-fidelity wireframes (desktop/mobile); fix one visible investigation UX issue; confirm public mock data contains no key.
- **S2:** Make both starter services run; check `npm run typecheck`, `npm run build`, `pytest -q`; commit npm lockfile; provision Supabase env safely; implement/verify basic email auth, prioritizing a working login path.
- **S3:** Build **one** human-verified lecture-derived case (public/private fixture split); provide passage IDs/pages/answer rubric; make a one-page usability script.
- **Early check Oct 22:** one runnable proof per person. **Hand-in Oct 25:** PR/branch link + short note. **Dependency:** S3 tells S1 the verified round ID and source passages before Oct 26.

### Week 2 | Oct 26-31 - First milestone and first safety buffer (5-8h per student)

- **S1:** Fix the 3-question counter and early-diagnose path; finish a source drawer with precise passage display; verify question/diagnosis/feedback work on 375px and desktop.
- **S2:** Enable basic PDF and typed-note intake (selectable text only), show page-linked extraction and editable concept-list/manual concept fallback; navigate to a fixture round. Keep auth simple, working, and accurately demonstrated.
- **S3:** Add a **second** reviewed case; test page and quote matching; run one internal observation dry run; hand over feedback suggestions.
- **Freeze Oct 29:** no new features. Oct 29-30 are for joined demo, visible bug fixes, screenshots, and backup. **Milestone 1 Oct 31:** fixed-content end-to-end demonstration with an honest statement of which workspace operations are real vs simulated.

### Week 3 | Nov 1-7 - First real backend path (6-8h per student)

- **S1:** Connect existing `roundApi` adapter to real GET/start (or temporary documented fake backend data) and render loading/errors gracefully.
- **S2:** Create minimum tables/migrations for document, passages, concepts, round, messages/submission; require verified auth and per-user ownership; implement real GET round and round creation.
- **S3:** Implement `extract_concepts(passages)` and `generate_investigation_round(...)` with one real OpenAI structured-response smoke test and source validation; retry/fail gracefully.
- **Hand-in Nov 6:** ONE small reproducible integrated path + test output. **Nov 7 spare day** for dependencies.

### Week 4 | Nov 8-14 - Live AI and milestone 2 (6-8h per student)

- **S1:** Use live `/ask` and `/submit` through adapter; display server truth for cap, feedback and resume after refresh; show network/loading errors.
- **S2:** Persist questions/submissions; enforce cap **on server**; implement required ask/submit endpoints, ownership, and basic progress/resume endpoint or existing concept-state fields; make retries safe enough not to consume extra turns.
- **S3:** Build minimal stateful `generate_suspect_replies` and `grade_submission` returning locked schemas, with separate explanation/application assessments and no pre-submission answer leak; run 1-2 usability pilot sessions.
- **Integration Nov 11; feature freeze Nov 12-14.** **Milestone 2 Nov 14:** one validated **real AI end-to-end** demonstration, plus the static backup and a truthful known-limitations list.

### Week 5 | Nov 15-21 - Finish feature gaps, not new ideas (5-7h per student)

- **S1:** Polish feedback and disputes, loading/empty/error states; make navigation and mobile tab choices obvious.
- **S2:** Complete saved progress/resume and dispute persistence; add file size/type checks, server-side ownership tests, a safe application log; begin deployment preview.
- **S3:** Review first live AI output against source meaning; complete remaining fixture cases toward five where time allows; grade 3 known good/bad responses to check the rubric; coordinate volunteer testers.
- **Hand-in Nov 20:** one improved full-flow demo and regression checklist. **Nov 21:** contingency.

### Week 6 | Nov 22-28 - Feature complete and milestone 3 (5-8h per student)

- **S1:** Keyboard-only walkthrough, clear labels/focus, contrast, responsive 375px/desktop checks; fix top usability confusions.
- **S2:** Deploy Vercel + Railway (or approved equivalents), configure secrets, test auth separation/ownership and actual PDF upload; ensure demo link works independently of local machine.
- **S3:** Finish **5-8 actual** user sessions with help from S1/S2; complete five HCI metrics; run automated citation rejection tests plus small manual output-quality review; document failures and limits.
- **Freeze Nov 26-28. Milestone 3 Nov 28:** deployed MVP + test notes, user study findings and accessibility report. Any known unresolved issue must be disclosed in the report.

### Week 7 | Nov 29-Dec 5 - Dedicated quality and usability revision (3-6h per student)

- **S1:** Apply 1-2 largest UI fixes indicated by user observations; collect before/after evidence.
- **S2:** Fix highest priority deployment/backend issues, check leak/logging/auth, rerun core round tests; draft architecture diagram and API documentation.
- **S3:** Analyze HCI observations (actual counts, short anonymized quotes if consented), audit AI failure examples, propose two improvements and retest as possible.
- **Hand-in Dec 4:** bug-fix PR(s), updated evidence and report sections. No scope expansion.

### Week 8 | Dec 6-12 - Report, slides, verification (3-6h per student)

- **S1:** Final UX screenshots, user journey and accessibility notes; help assemble demonstration visuals.
- **S2:** Final API/database/deployment documentation and clean install/setup commands; prepare offline/fixed-case backup demonstration.
- **S3:** Finish HCI methodology, results, interpretation, sample-size/AI limitations and case-validation appendix.
- **Team:** merge all material into a final report; prepare concise slides covering problem, solution, journey, implementation, evaluation and limitations. **Report/slides draft due Dec 11**; Dec 12 buffer.

### Week 9 | Dec 13-19 - Presentation buffer (2-4h per student)

- **S1:** Test the click-by-click demo, mobile layout and fallback route.
- **S2:** Verify production availability, setup and safe rollback/demo assets. Tag release; avoid new dependencies.
- **S3:** Recheck metrics/citations/report claims, rehearse explanation of AI validation and HCI findings.
- **Team:** timed dress rehearsal **Dec 16**; fix only critical issues; second practice **Dec 18**. **Final presentation Dec 19**. Keep remaining hours for university revision.

## 4. Acceptance checks (use to approve gates)

### Minimal user journey checks
1. User A cannot read User B's files or round IDs.
2. Selectable-text PDF/notes produce visible, accurate page references; a sparse cover page does not reject a useful PDF.
3. Concept is editable/approvable; 'Start Investigation' loads a round.
4. The browser never receives the hidden answer key before grading.
5. A user can ask **0, 1, 2, or 3 questions**; a fourth is rejected by server, including two simultaneous attempts.
6. Citation click opens the corresponding passage, not a loosely related page.
7. Selecting wrong suspect, weak explanation, or wrong application leads to meaningful different feedback.
8. Reloading an in-progress or completed round preserves the proper state.
9. An LLM timeout returns a safe error and does not fabricate grading or use up a question.
10. The production URL or reliable local fallback is usable during presentation.

### Testing responsibilities
- **S1:** Manual responsive/keyboard/accessibility checklist; frontend state tests where easy.
- **S2:** Authentication, ownership, upload and server question-cap integration tests.
- **S3:** Source quote/page/passage validation, persona/answer leakage checks, small human review, HCI measurements.
- **All:** Take part in at least one cross-functional rehearsal; record what was observed, not what you hoped worked.

## 5. Cross-team handoffs and the critical path

- **Oct 25 - S3 -> S1:** validated seed case (public JSON + server-only answer key + page/passage IDs).
- **Oct 26 - S2 -> S1:** setup/auth/workspace status and route to start fixed round.
- **Nov 6 - S2 -> S1:** real `GET /api/rounds/{id}` and start contracts. **S3 -> S2:** AI concept/round functions and errors.
- **Nov 11 - S2 <-> S3:** `/ask` and `/submit` connected to dialogue/grader; backend persists results. **S1** verifies actual UI requests.
- **Nov 25 - S2 -> all:** stable deployment URL. **S3 -> S1:** top usability issues to fix; **all -> S3:** completed volunteer session observations.
- **Dec 11 - all -> team:** assigned report sections and slide material.

## 6. If a week slips

**Red (blocking the next milestone):** the whole team spends its next available session fixing the broken flow. **Yellow (optional):** move to later, log it, and continue. **Green (polish):** only touch it during reserved improvement weeks. If the official course rubric conflicts with this lighter plan, honor the rubric by trimming P1 or reducing design complexity, not by claiming a missing feature is complete.

## 7. What to present at final review

- Deployed or reproducible demo with a reviewed sample lecture and a backup static case.
- Documented flow: upload -> concept map -> investigation -> reasoning/application -> feedback -> progress.
- Architecture and contract explanation; show how exact cited passage and private key separation work.
- Genuine usability study numbers (5-8 participants), observations, changes made, limitations.
- Tests/error behavior, known issues, and clear division of team work.
- Final PDF/proposal/report/slides according to the **course's actual submission instructions** (confirm required formats/times).
