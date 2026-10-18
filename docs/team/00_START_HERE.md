# STUDY SUSPECTS | Team execution brief
**Revised:** Monday, 19 October 2026  
**Timezone:** all hand-in deadlines use **Africa/Cairo local time**.  
**Three members:** S1 Investigation frontend; S2 Platform/workspace/integration; S3 AI/case quality/HCI.  
**Course project milestones:** 31 Oct, 14 Nov, 28 Nov, final 19 Dec 2026.

## Why the reset
Original 17 October Gate 0 passed without a runnable app scaffold. The updated ZIP now supplies the minimal Next.js UI/demo, a FastAPI health endpoint plus 501 placeholders, source-grounding helper, improved parser, types, and tests. Its Next.js dependencies must be installed locally (this build environment cannot complete npm installation). **Do not mistake the demo for real authentication, database or AI features.** Student 3's first task is to replace the synthetic source with a case derived from a real lecture; the synthetic case is clearly labeled as illustrative.

## Team definition of success
A student can sign in, upload supported lecture text, approve concepts, investigate a case, ask **at most three** questions, cite a source, submit **misconception + explanation + application**, receive grounded separate scores, and later resume. In Milestone 1, a full **fixed-content demonstration** is mandatory; real AI and complete persistence are Milestone 2 goals. The submission answer key stays on server until grading. The HCI evaluation measures task completion, confusion, ease, disputes, and willingness to try again.

## Required hand-in evidence (all students, every gate)
1. GitHub PR on a `s1/`, `s2/`, or `s3/` branch, with descriptive commits and named reviewer.
2. `What changed`, `How to run`, `How tested` in PR description; terminal output/test commands.
3. UI owners: screenshot or 60–120s screen recording. Backend/AI owners: sample redacted request/response and test output.
4. Checkboxes in `docs/gates/GATE_TRACKER.md` updated with PR URL and status; blocked items explicitly flagged.
5. No secrets or copyrighted lecture material without team authorization committed. Send sensitive lecture files privately; use anonymized/approved test sources.

## Universal internal deadlines

| Gate | Cairo due | Must happen |
|---|---|---|
| **R: Recovery** | Tue **20 Oct, 20:00** | All starters validated; one source-verified case handed off; wireframes and foundations ready |
| **B: Build** | Sat **24 Oct, 20:00** | Each student demonstrates an independently testable vertical slice |
| **I: Integration** | Wed **28 Oct, 20:00** | One full joined flow, contract review and major blockers cleared |
| **M1** | Sat **31 Oct, 18:00** | Fixed-content full prototype demo, support material and task review |
| **M2** | Sat **14 Nov, 20:00** | Live structured AI, persistent server enforcement, pilot report |
| **M3** | Sat **28 Nov, 20:00** | Safe deployment, accessibility, validation and documented usability |
| **Final** | Sat **19 Dec** | HCI report, final prototype, presentation and repository |

Internal hand-in times were added to make coordination concrete; verify the university portal submission times and move internal deadlines earlier if needed.

## Ownership and process
- **Student 1:** `frontend/src/app/investigate/[roundId]/`, `frontend/src/components/investigation/`. Approves all arena UI changes.
- **Student 2:** `frontend/src/app/(workspace)/`, `frontend/src/components/workspace/`, `backend/app/api/`, `backend/app/models/`, `backend/app/services/`, `docs/architecture_and_api.md`. Acts as *integration coordinator*.
- **Student 3:** `backend/app/ai/`, `frontend/src/mocks/`, `frontend/server/fixtures/`, `docs/usability_and_hci_report.md`. Approves AI schema changes and seed content.
- **Shared files:** `frontend/src/types/contracts.ts`, `frontend/src/lib/api.ts`, layout/providers/styles, dependencies/lockfiles, FastAPI bootstrap, CI, tests and `docs/API_CONTRACT.md`. Changes require reviewers from both impacted roles. Never silently break the API contract.
- **Standing coordination:** 10-minute check-in every evening; each person says: completed, next, blockers. Blockers communicated as soon as discovered; do not wait for a deadline. A 30-minute integration walkthrough on Oct 25 and Oct 29.

## Gate decision rule
**Accepted** if the owner demonstrates the stated behavior and reviewer can reproduce it from a clean checkout. **Needs fixes** if code exists but reproduction, security boundary, tests or docs fail. **Blocked** requires named dependency owner and specific resolution time. “The code is written” is not sufficient.

## Task sheets
- [`01_STUDENT_1_INVESTIGATION_UI.md`](01_STUDENT_1_INVESTIGATION_UI.md)
- [`02_STUDENT_2_PLATFORM.md`](02_STUDENT_2_PLATFORM.md)
- [`03_STUDENT_3_AI_HCI.md`](03_STUDENT_3_AI_HCI.md)

## Hard scope boundary
Do not add vector DB, RAG orchestration framework, payments, social profiles, gamification, OCR, diagram understanding, more question types, or production features beyond the proposal. Deliver quality, accessibility, and source correctness first.
