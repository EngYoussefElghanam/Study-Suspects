# STUDENT 2 | Platform, PDF pipeline and integration - Complete light assignment (A to Z)

**Role:** Minimal working platform, database/backend APIs, workspace, security, and deployment.  
**Work target:** **~7 hours per week**, ceiling 8 planned hours. This role is the largest: *ship simple endpoints first; don't overengineer*.  
**Owned code:** `frontend/src/app/(workspace)/`, `frontend/src/components/workspace/`, `backend/app/api/`, `backend/app/models/`, `backend/app/services/`, `docs/architecture_and_api.md`. **Shared:** `frontend/src/lib/api.ts`, `frontend/src/types/contracts.ts`, app bootstrap and API contract; seek review.

## Your finished deliverable

A user can authenticate, provide a selectable-text PDF or typed notes, see extracted passages/page references, manage a concept list, launch/resume an investigation, and have all questions/submissions saved securely. API endpoints enforce ownership, a three-question server limit, and hide the answer key before grading. The frontend works on a deployed link, with enough documentation for a teammate to reproduce it.

**Time-saving rule:** Use the simplest authorized combination of Supabase Auth, storage/Postgres, FastAPI routes and the existing UI scaffolding. Don't build an alternative authentication system, job queue, or microservice. Where live AI isn't ready, use an **explicitly labeled demo fixture** rather than faking generation.

## Week-by-week checklist

### 1 - Oct 19-25 | Make tools run + minimum auth (~6-8h)
- [ ] **Starter verification (2h):** Locally run `npm install`, `npm run typecheck`, `npm run build`, `uvicorn app.main:app --reload`, and `pytest -q`. Commit `frontend/package-lock.json`; never commit `.env`.
- [ ] **Auth setup (2-3h):** Create/configure Supabase project. Start with **one email sign-in method** (email/password is fine), basic login/logout/session in workspace UI.
- [ ] **Backend trust (1-2h):** Agree how FastAPI will verify Supabase JWTs and derive user ID; protect a simple test route or produce a short tested proof of verification; share env setup instructions.
- **Oct 22 early check:** Two servers running; verification summary and any environment blockers.
- **Oct 25 hand-in:** PR with lockfile, config examples, authentication demo or clearly stated blocker; short start-up instructions. **Accepted when:** someone can run the starter and see whether signed in without secret keys in repo.

### 2 - Oct 26-31 | Minimal workspace for M1 (~7-8h)
- [ ] **Document intake (3h):** Wire `POST /api/documents/upload` or safe equivalent to accepted PDF/typed notes; reuse `backend/app/services/pdf_parser.py`. Show extraction preview; reject unusable/image-only input clearly; allow a sparse cover page.
- [ ] **Concept review (2h):** Implement a simple list/card view showing editable title and linked source page, and a `Start Investigation` action. Use **manual/fixture concepts** when real AI extraction isn't integrated; label them honestly.
- [ ] **Join flow (1h):** Pass a known round ID from workspace into S1's `/investigate/[roundId]` route. If database isn't ready, demo via fixture; avoid unnecessary migrations now.
- **Oct 26 hand-in:** Upload/notes -> page-linked concept or explicit fixed sample -> investigation entry route.
- **Oct 29 freeze; Oct 31 M1:** Authenticate (minimal email login target), show supported upload and concept review, launch one playable fixed-content round. **Accepted when:** this works in one local demo and each mock step is disclosed.
- **Important scope check:** The earlier proposal describes Google/email login by M1. **Confirm with instructor** whether email-first is acceptable. If not, prioritize Google OAuth over optional workspace styling.

### 3 - Nov 1-7 | Database + real round routes (~7-8h)
- [ ] **Persistence (3h):** Create minimum SQLAlchemy models and Alembic migration for user/document/passages/concepts/round/messages-submissions. Reuse project tables; JSON history is acceptable if simple and testable.
- [ ] **Ownership (2h):** Every document/concept/round route reads verified identity; user A cannot read user B's IDs. Add one cross-user negative test.
- [ ] **API bridge (2h):** Implement `GET /api/rounds/{id}` and `POST /api/rounds/start` using public REST DTOs matching `docs/API_CONTRACT.md` (not raw AI schemas).
- **Nov 6 hand-in:** Migration, DB-backed start/GET and one ownership test. **Accepted when:** a signed-in user can create/read their own round and an unrelated user cannot.
- **Share with S1:** Real base URL and sample GET response. **Share with S3:** normalized passages and error semantics.

### 4 - Nov 8-14 | Ask/submit, cap, resume (~7-8h)
- [ ] **Ask endpoint (2-3h):** `POST /api/rounds/{id}/ask` calls S3's dialogue interface. Enforce 3 requests **on server**, with atomic update or lock; accepted question counted exactly once. On LLM failures, do not deduct a question unless a reply was saved.
- [ ] **Grade endpoint (2h):** `POST /api/rounds/{id}/submit` calls S3's grader, saves the outcome, and only then reveals correct key. Repeated submissions should return saved result without double grading.
- [ ] **Minimal resume (1-2h):** Retain state and response after reload; expose concept status / active round ID; implement simplest progress summary first.
- **Nov 11 hand-in:** One real live round, with S1/S3 present to test. **Nov 12-14 freeze.**
- **Nov 14 M2:** Demonstrate a stored round with safe question cap, live AI replies, separate grading and reload. **Accepted when:** server-side cap and answer privacy work, not just frontend disabling.

### 5 - Nov 15-21 | Finish loose ends and start deployment (~6-7h)
- [ ] **Progress + dispute (2h):** Simple dashboard listing `not_started`, `completed`, `applied` and active rounds. Implement `POST /api/rounds/{id}/dispute` or defer if formally nonessential.
- [ ] **Upload safeguards (2h):** Validate type/size and filename; store private user files only, enforce storage policies/ownership; don't log raw student lecture content or OpenAI secrets.
- [ ] **Preview deployment (2h):** Create Vercel/Railway projects or approved alternatives; set environment variables privately; show backend health and frontend preview URL.
- **Nov 20 hand-in:** Persisted progress demo, security checklist, preview link. **Accepted when:** round completion survives refresh and cross-user access is blocked.

### 6 - Nov 22-28 | Deployed milestone 3 (~6-8h)
- [ ] **Deploy (3h):** Configure working frontend/backend URLs, CORS, DB/storage, env vars and basic error logging (Sentry if feasible). Verify an unrelated browser can open app.
- [ ] **Security/regression (2h):** Test expired/invalid JWT, file access between users, source/round ownership, fourth question, repeat submission. Avoid storing secrets in browser.
- [ ] **API documentation + testing (1-2h):** Document endpoints and setup commands, help observe **around two** volunteer sessions using S3's shared protocol, and pass anonymized notes to S3. Record any known limitations.
- **Nov 25 hand-in:** Release candidate URL + 3 core test proofs. **Nov 26-28 freeze.**
- **Nov 28 M3:** Stable live prototype and honest deployment/testing notes. **Accepted when:** all P0 round operations can be completed end-to-end or clearly noted as blocked with static backup ready.

### 7 - Nov 29-Dec 5 | Quality improvements (~3-6h)
- [ ] Fix only the **top two** backend or deployment issues found in testing (priority: data isolation, lost progress, failed PDF ingestion, broken round). If all are resolved, Google OAuth is a **conditional** final-scope enhancement (confirm requirement with instructor first).
- [ ] Add/repair regression tests. Confirm clean setup from README.
- [ ] Complete any rescheduled observation only if the HCI sample is still incomplete; otherwise use this time for regression fixes.
- **Dec 4 hand-in:** Bug-fix PR, test results and current known-issues list.

### 8 - Dec 6-12 | Docs and demo backup (~3-5h)
- [ ] Finish architecture and API/database diagrams in `docs/architecture_and_api.md`; explain client/server/AI/storage flow in simple terms.
- [ ] Document a **fixed-source backup demo** and the exact commands to run it if Wi-Fi, deployment or model quota fails.
- [ ] Contribute **1-2 presentation slides** covering stack, system flow and privacy/security.
- **Dec 11 hand-in:** Final documentation section, deployment link and fallback instructions.

### 9 - Dec 13-19 | Protected final buffer (~2-4h)
- [ ] Perform safe redeploy only for critical fixes; check deployed URL, credentials, HTTPS and fallback before dress rehearsal **Dec 16**.
- [ ] Tag or identify stable release commit; keep temporary demo accounts private.
- [ ] Recheck on **Dec 18**; explain architecture during **Dec 19** presentation.

## Minimum backend acceptance tests

| Test | Expected |
|---|---|
| `/health` | 200 and valid JSON |
| Upload selectable-text PDF | Page numbers retained, passages saved/visible |
| Sparse/title PDF page | Still accepted when overall usable text exists |
| Image-only PDF | Clear unsupported-input error |
| User B tries User A's doc/round | Denied, no data disclosure |
| Ask exactly 3 times | Count 3; fourth denied even via raw HTTP |
| Two simultaneous final asks | No fourth accepted turn |
| Retry submit after network issue | Same stored grade, no double processing |
| Fetch before submit | No hidden key, flawed suspect, or private rubric |
| Refresh completed round | Result/progress preserved |

## Dependencies and simplifications

- S1 consumes DTOs in `frontend/src/types/contracts.ts`. S3 provides AI functions in `backend/app/ai/interface.py`; **do not wait for real AI to implement dummy-but-contract-correct routes**.
- If your workload exceeds 8h/week, prioritize **security + supported upload + core REST + persistence**. Postpone Google OAuth (if instructor approves), dashboard decoration, complex monitoring, sophisticated storage background jobs and nonessential views.
- Complex Alembic refactors, unnecessary service splitting, and implementing a new authentication system are expressly not assigned.

## Hand-in format

One PR/branch or deployed link, command/test evidence, four short status lines, and a handoff note to the member consuming your endpoint. You are **integration coordinator**, not responsible for doing teammates' work for them.
