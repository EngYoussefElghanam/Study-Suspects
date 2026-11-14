# Study Suspects — Platform & provider-independent AI architecture (14 Nov 2026)

## Implemented data flow

```text
Next.js workspace / investigation UI
   │ Supabase browser email/password or Google session (user access_token)
   ▼
FastAPI /api/*, verify access token against Supabase Auth /auth/v1/user
   │ trusted user ID from verification only (never from request JSON)
   ▼
SQLAlchemy session → PostgreSQL production / SQLite local → six tables
   ├── users ── documents ── source_passages
   │                 └──────── concepts ── investigation_rounds ── messages_and_submissions
   │
   ├── document upload → PyMuPDF → per-page passages → draft concepts
   │                                         └── optional Student 3 AI extraction
   ├── start round → provider-neutral ai.generate_investigation_round → private RoundSetup in DB
   ├── ask → atomic SQL counter check → provider-neutral ai.generate_suspect_replies → saved turn
   └── submit → serialized grading → provider-neutral ai.grade_submission → saved result
   ▼
ONLY public REST fields return to the browser; private setup/rubric is never serialized before grading.
```

The four AI functions are implemented behind the provider-neutral `backend/app/ai/providers.py` boundary. No SDK or credentials are created during import. Use `AI_MODE=live`, `AI_PROVIDER`, `AI_MODEL`, and provider credentials to enable real calls. `CONCEPT_EXTRACTION_MODE=manual` creates **labeled, unapproved drafts** even when AI rounds are enabled; `=ai` requests automatic extraction. Without real AI configuration, rounds return explicit 503 errors, never fake 200 responses. The Next.js `/investigate/demo-tcp-handshake` case remains an explicitly synthetic, development-only fallback (`NEXT_PUBLIC_DATA_MODE=mock`). See [AI_PROVIDERS.md](AI_PROVIDERS.md).

## Database, persistence and migration

Schema is in `backend/app/models/entities.py`, generated through Alembic revision `0001_initial`. Tables: `users`, `documents`, `source_passages`, `concepts`, `investigation_rounds`, `messages_and_submissions`. Every document is linked to a verified owner ID; rounds also contain their owner ID. Relevant indexes cover document owner, passages per document/page, concepts per document, and rounds per owner/concept; a partial unique index prevents simultaneous duplicate active rounds. Core records include private round context and public messages/results as separate fields.

- Local: `DATABASE_URL=sqlite:///./study_suspects.db` (only for local development)
- Deployment: `DATABASE_URL=postgresql+psycopg://...` (required for `APP_ENV=production`)
- Migrate: `cd backend && alembic upgrade head`
- Check: `alembic current`
- Never run `Base.metadata.create_all()` at app startup in production; use migrations.

## Authentication, storage and safety

- Browser uses `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` (legacy `ANON_KEY` fallback) for Supabase Auth. Google OAuth must also be enabled in the Supabase console to work; credentials and provider secrets do not go in the repo.
- All real API endpoints except `/health` require a Supabase **user** access token. `backend/app/api/auth.py` sends it to Supabase `/auth/v1/user` with the public/publishable key and trusts only returned identity. Missing/invalid token is rejected.
- Every document, concept, round and passage is queried through owner-scoped access. Unowned IDs yield 404, avoiding ID probing. Server never trusts a client-provided `user_id`.
- Upload accepts one PDF or typed notes. PDF must be valid and selectable-text; 15 MB limit enforced; sparse pages accepted; passages retain original 1-based page metadata. Source input is untrusted and must never override AI instructions.
- In production `STORAGE_BACKEND=supabase`: server-only service-role key writes into an existing **private** `lecture-documents` bucket, namespaced under verified user ID. No public object URLs are served. In local development `STORAGE_BACKEND=local`: files live in `private_uploads/` outside Next.js static routes, with restrictive file permissions.
- `RoundSetup` (misconception, flawed suspect, source proof) is in `investigation_rounds.private_setup` and cannot appear in GET or ask responses. After submission, a stored public grade with `answer_key` can be returned only to the verified round owner.
- Ask uses a conditional, atomic DB update to reserve one question; rollback if the AI call or page validation fails. PostgreSQL row locking/SQLite writer lock prevents a fourth simultaneous turn. Optional `Idempotency-Key` replay keys are stored in private dialogue history and deduplicated under the write lock.
- Submit locks its round, returns a previously saved grade on retry, and commits grade and progress together. Disputes require a submitted round and are saved separately.
- API inputs use Pydantic validation; failure responses contain concise codes and no lecture content, submitted responses, prompts or tokens. Frontend never sends service-role or AI provider keys.

## Implemented REST routes

Full frozen public contract: [`API_CONTRACT.md`](API_CONTRACT.md). Additive workspace endpoints are called from `frontend/src/lib/api.ts`.

| Method | Route | Purpose |
|---|---|---|
| GET | `/health` | Health check (no token) |
| GET | `/api/me` | Authenticated identity |
| POST | `/api/documents/upload` | Private PDF or typed-notes upload, extraction, initial concepts |
| GET | `/api/documents` | Per-user lecture/progress summary (additive) |
| GET | `/api/documents/{id}/passages` | Private page-linked extraction preview (additive) |
| GET | `/api/documents/{id}/concepts` | Editable concept list |
| PUT | `/api/concepts/{id}` | Edit title/summary/approval |
| POST | `/api/rounds/start` | Resume existing active round or create new AI round |
| GET | `/api/rounds/{id}` | Public round state, dialogue history and post-submit result |
| POST | `/api/rounds/{id}/ask` | Persisted AI dialogue, hard three-question cap |
| POST | `/api/rounds/{id}/submit` | Saved AI grading and progress |
| POST | `/api/rounds/{id}/dispute` | Record source/assessment dispute |

The TypeScript contract remains `frontend/src/types/contracts.ts`; internal AI schema is `backend/app/ai/schemas.py` and **must not** be returned as a REST DTO.

## Validation evidence and outstanding external dependencies

- 38 backend pytest tests pass in this snapshot, including two simultaneous ask tests, cross-account access denial, duplicate submission, source page validation, PDF parsing, and failed AI rollback. `alembic upgrade head` succeeded locally on SQLite.
- Tests use deterministic fake providers to validate the AI transport contract and API/database integration; they do **not** prove any live provider account or model reliably produces correct educational output.
- Environment variables/Supabase project, Google provider, private storage bucket, live API keys, PostgreSQL service, Vercel/Railway deployment, and production Sentry have **not been provisioned** in this local snapshot.
- Frontend TypeScript/Next build needs a network-enabled `npm ci` (npm installation is incomplete in the execution environment); run `npm run typecheck && npm run build` on your machine before deployment.
