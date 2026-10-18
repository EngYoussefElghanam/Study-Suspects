# STUDENT 2 | Platform Infrastructure, Workspace & Integration

**Project:** Study Suspects  
**Role:** Backend/platform engineer; **integration coordinator**  
**Start:** 19 Oct 2026  
**Timezone:** Cairo  
**Owned paths:** `frontend/src/app/(workspace)/`, `frontend/src/components/workspace/`, `backend/app/api/`, `backend/app/models/`, `backend/app/services/`, `docs/architecture_and_api.md`  
**Shared (requires reviews):** `backend/app/main.py`, `frontend/src/lib/api.ts`, TypeScript contracts, manifests, CI

## Mission / final hand-in
Deliver a secure workspace and reliable API: signup/login, private text-PDF/typed-note upload, source extraction with page numbers, editable concept list, round start, server-owned question counting and grading state, progress/resume, deployment and technical docs. Ensure Student 1's UI and Student 3's AI modules connect cleanly.

**Starter included:** runnable FastAPI `/health`, explicit HTTP 501 placeholders for all eight proposed production endpoints, a standalone PDF text parser and tests, and a simple Next.js demo landing page. **No real user authentication, Supabase storage, migrations, database persistence or upload API currently exists.** These are yours to implement.

## Deliverables and dated acceptance gates

### R — Tue 20 Oct, 20:00 (handoff 1)
- [ ] Start backend (`uvicorn app.main:app --reload`) and frontend (`npm run dev`); prove `/health` returns `200` and local demo loads.
- [ ] Run backend `pytest -q`; ensure frontend `npm run typecheck` runs on clean installation. **Generate and commit `frontend/package-lock.json`** from a successful `npm install` so CI can switch from `npm install` to `npm ci`.
- [ ] Produce ER diagram for 6 tables and identify all FK relationships, indexes and ownership checks.
- [ ] Set up Supabase dev project/config instructions for team; create `.env` locally (never commit secrets) and identify Google/email Auth redirect domains.
- [ ] Decide where source passage IDs are allocated and how document parsing status is represented.

**Handover:** working bootstrap PR, test logs, ER diagram, concise secure-auth integration plan. **Reviewer:** Student 1.

### B — Sat 24 Oct, 20:00 (handoff 2)
- [ ] Create SQLAlchemy models + Alembic initial migration for `users`, `documents`, `source_passages`, `concepts`, `investigation_rounds`, `messages_and_submissions`.
- [ ] Implement verified Supabase user access token handling in FastAPI; tests reject missing, invalid and expired JWTs. Never accept a user_id supplied by a client.
- [ ] Create private Storage bucket and write owner-specific access rules; upload API checks MIME/type/signature and **15MB** max size.
- [ ] Implement PDF/notes extraction via the starter parser; store source passages with stable IDs and correct 1-indexed page numbers; test title slides, scanned-only, bad PDFs.
- [ ] Build initial workspace auth/upload screens; label concepts as fixture-based/pending until live extraction exists.

**Handover:** PR, Alembic upgrade output, 4 positive/negative API tests, simple upload-to-passages demo. **Reviewer:** Student 3 (grounding) + Student 1 (workspace UX).

### I — Wed 28 Oct, 20:00 (handoff 3)
- [ ] Implement `GET /api/documents/{id}/concepts`, `PUT /api/concepts/{id}`, `POST /api/rounds/start` with typed responses and authorization checks.
- [ ] Demonstrate `auth → PDF/notes upload → extracted passages → review/edit concept → launch round` with **a known approved fixture case**. Do not imply arbitrary lectures are AI-extracted yet.
- [ ] Ensure every query fetches authorized documents/rounds only; test User A cannot read/update User B's documents, concepts or rounds.
- [ ] Add progress/processing states (`uploaded`, `processing`, `ready`, `failed`) and actionable errors; prevent document processing failures from silently appearing successful.
- [ ] Coordinate `roundApi` + backend contract integration with Student 1; document remaining 501 endpoints and schedule their real implementation for M2.

**Handover:** PR, screenshots, redacted endpoint payload examples, auth-cross-user tests, gate tracker. **Reviewer:** Student 1 + Student 3.

### M1 — Sat 31 Oct, 18:00
- [ ] Google/email login and supported upload demo; PDF extraction with pages and editable/approved concepts displayed.
- [ ] User moves from workspace into Student 1's **fixed-content** round and back. Be clear if concept extraction uses an approved fixture.
- [ ] API contract examples match actual returned JSON for implemented routes; failure paths tested and explained.
- [ ] Combined demo reproducible by another team member. No actual service-role secrets in frontend or repository.

**Deliver:** migration files, running workspace + secure endpoints, integration demo, test logs, updated `docs/architecture_and_api.md`.

### M2 — Sat 14 Nov, 20:00
- [ ] Connect Student 3's real concept generation, round generation, dialogue and grader into authenticated API services.
- [ ] Implement GET round, POST ask (cap 3 on server), POST submit (idempotent and stores feedback), POST dispute.
- [ ] Implement **atomic** question allocation with crash/retry handling; concurrent requests cannot exceed 3 questions or charge twice for the same idempotency key.
- [ ] Save round/turn/submission progress and build resume dashboard; test refresh and new browser sessions for same authenticated student.
- [ ] Return answer key **only** after server-side successful submission and enforce ownership throughout.

### M3 — Sat 28 Nov, 20:00
- [ ] Deploy Next frontend on Vercel and FastAPI + DB on Railway with SSL and correct production configuration. Keep demo mock routes disabled in production.
- [ ] Configure Sentry for front/back without logging private lecture passages or API keys.
- [ ] Add README deployment steps, migration/rollback procedure, production health and failure handling.
- [ ] Demonstrate tests for unauthorized access, concurrent asks, failed upload, timeouts and resume.

## Mandatory API/security scenarios

| ID | Requirement | Pass condition |
|---|---|---|
| API-1 | Unauthenticated document fetch | 401, no lecture info |
| API-2 | User A reads User B document | Denied, zero data |
| API-3 | Sparse title slide + valid lecture | Accepted, page numbers preserved |
| API-4 | Pure image/scanned PDF | Clear `NO_USABLE_TEXT` error |
| API-5 | Simultaneous question #3 and #4 | At most one additional accepted question |
| API-6 | Retry same submitted diagnosis | Same persisted result, no duplicate charge |
| API-7 | Before submit GET round | No private rubric or flawed-suspect field |
| API-8 | Invalid expired JWT | Rejected server-side, even with plausible user_id |

## Cross-team handoffs
- By **Oct 20**, give Student 1 real API base URL + documented auth plan; give Student 3 normalized `PassageInput` fields.
- By **Oct 24**, publish DB schema and extraction shape; confirm Pydantic `app.ai.interface` signature compatibility with Student 3.
- By **Oct 28**, hold end-to-end rehearsal and explicitly mark mock or live steps; own integration defects and coordination.
- Review any shared contract or dependency changes from all students promptly. Every checkpoint needs PR, test output, demo and named reviewer.
