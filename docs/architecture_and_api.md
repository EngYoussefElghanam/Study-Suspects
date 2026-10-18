# Architecture notes — platform owner (Student 2)

## Current architecture

- Next.js App Router React UI (localhost:3000); built-in dev-only `/api/mock` route handlers serve synthetic investigation fixtures without a real FastAPI server.
- FastAPI backend (localhost:8000) has a working health route. Product routes exist as 501 placeholders; Student 2 will replace them.
- Planned production: Supabase Auth, private Storage, PostgreSQL + SQLAlchemy/Alembic, signed user JWT verification at FastAPI, OpenAI models called from backend only, Vercel + Railway deployment.
- `backend/app/services/pdf_parser.py` is a standalone extraction function (text only), not yet integrated with authenticated upload.
- Student 3 implements pure, testable Pydantic AI functions in `backend/app/ai`.

## Required data entities (implement + migrate at Build Gate)

`users`, `documents`, `source_passages`, `concepts`, `investigation_rounds`, `messages_and_submissions` (original proposal's six tables). Relationships and minimum indexes: documents.user_id; passages.document_id + page_number; concepts.document_id; rounds.concept_id; messages_and_submissions.round_id. Enforce per-user authorization by joining ownership back to document. Add unique/transaction constraints for one active round per concept/student as needed. Avoid placing private answer key columns into any public REST DTO.

## Server handling notes

- Parse PDF bytes with `extract_pdf_passages`, skip sparse pages, reject if insufficient text overall; preserve `page_number` in every saved passage.
- `POST /rounds/{id}/ask`: verify subject owns round, start DB transaction, lock round row, verify `questions_asked_count < 3`, reserve/increment or use pending request id, invoke AI with timeout, save replies, commit. Design retries and cost accordingly (long AI calls need careful reservation and recovery, not a database lock held indefinitely).
- `POST /rounds/{id}/submit`: verify owner; reject incomplete fields; save results atomically and make retry idempotent; show private answer only after successful save.
- Uploads can take time: return document `status=processing` if concept extraction async, then make `ready` only when extraction is complete. Do not claim arbitrary AI extraction before AI integration.
- Monitor safely without storing sensitive lecture content or API secrets in Sentry logs.

See `docs/API_CONTRACT.md` for complete endpoint table and payload examples.
