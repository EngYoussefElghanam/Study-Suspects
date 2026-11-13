# Study Suspects — working Student 2 platform (13 November 2026)

Student 2 implemented the protected FastAPI platform, SQLAlchemy database + Alembic migrations, private PDF/typed-notes upload and passage extraction, editable concepts, round APIs, question limit, saved grading, dispute logging, progress/resume workspace, and auth integration. **Student 3's AI functions remain unimplemented:** the backend correctly returns `503 AI_NOT_READY` for real AI rounds until the AI package is ready; no canned replies masquerade as real AI.

**Start here:** [Student 2 handoff / setup guide](docs/STUDENT_2_HANDOFF.md). See also [architecture & API documentation](docs/architecture_and_api.md), [frozen API contract](docs/API_CONTRACT.md), and [team task ownership](docs/team/00_START_HERE.md).

## Fast local start

```sh
# terminal 1, in backend/
python3 -m venv .venv && source .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env  # add your Supabase project URL and publishable key
alembic upgrade head
uvicorn app.main:app --reload --port 8000

# terminal 2, in frontend/
npm ci
cp .env.local.example .env.local  # set live mode, Supabase URL/publishable key
npm run typecheck && npm run build && npm run dev
```

Upload supports private selectable-text PDFs (15 MB max) and typed notes. Without real AI, concept drafts are labeled as manual drafts; approve/edit them before investigating. For the self-contained synthetic fixed-content demo switch `NEXT_PUBLIC_DATA_MODE=mock` in `frontend/.env.local`, then open `/investigate/demo-tcp-handshake`.

## Test status

- `cd backend && pytest -q`: **21 passed** on local SQLite, including concurrent question-cap tests and mocked AI boundary integration.
- `cd backend && alembic upgrade head`: succeeded, six tables migrated.
- `cd frontend && npm run typecheck && npm run build`: **not verified here**, because npm package downloads were unavailable. Run after `npm ci` on a connected machine.

Do not commit `.env` or uploaded lecture documents. Do not advertise real AI, deployment, Google OAuth or Supabase integration as verified until those external services have been configured and tested.
