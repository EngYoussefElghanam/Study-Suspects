# Rebuild change log and honest verification status

## What was wrong in the uploaded ZIP
- `frontend/src/types/contract.ts` singular did not match proposed imports of `contracts.ts`.
- Empty `frontend/src/mocks/seed_rounds.json` meant Student 1 had no usable demo data.
- Missing Next.js and FastAPI runnable application entry points, manifests and frontend views.
- AI `RoundSetup` model used default names, conflicting with strict Structured Outputs' all-fields-required discipline.
- `backend/app/services/pdf_parser.py` was empty and the proposed per-page low-character rejection would exclude valid PDFs containing title or diagram pages.
- The proposed task sheet's 17 October gate had passed, and parts of Milestone 1 depended on Milestone 2 AI work.
- The original directory ownership claim of "zero merge conflicts" was too strong; shared contracts/manifests always need coordination.

## Fixed in this scaffold
- New root `README.md`, working frontend app structure, Next.js demo and response-typed fetch adapter, FastAPI `/health`, explicit 501 unimplemented product endpoints, `pyproject.toml`, env templates, CI, parser and tests.
- Public synthetic demonstration fixture is separate from a **server-only** private rubric. Demo mock API is disabled in production builds.
- Pydantic schema output fields made required; unsupported JSON Schema range/minLength keywords removed from OpenAI-facing schemas and validated in Python instead.
- Passage ID/page/quote validation helper; PDF parser accepts sparse pages while rejecting PDFs with insufficient overall text.
- Detailed team task sheets, staggered internal deadlines, gates, review rules and quality/security criteria.

## Not done — the students still own these deliverables
- Supabase Auth and private storage policies; actual JWT verification; SQLAlchemy DB schema and Alembic migrations; production API implementations; concept extraction from arbitrary real lectures; real OpenAI generation/dialogue/grading; observed usability sessions; Vercel/Railway deployment.
- Five lecture-grounded fixtures from actual approved sources. The included TCP scenario is synthetic only.
- shadcn/ui polish, mobile tabs, exact citation badges/drawer, WCAG audit, production retry/idempotency and hard server-side three-question enforcement.

## Checks run in the authoring environment
- `cd backend && python -m pytest -q`: **11 passed**.
- TypeScript syntax parse of **17 frontend .ts/.tsx modules**: 0 parse errors.
- `npm install` was attempted but timed out; **full TypeScript typecheck and Next build not verified**.
- No node_modules, `.env` with secrets, Git history, cached `.pyc` files or real lecture PDFs are included in the ZIP.

## Important note on runtime
The local Next.js mock uses in-memory per-session state. Restarting dev server loses data. It is a teaching/demo tool, not real persistent multiuser infrastructure; Student 2 must replace it with authenticated, durable and transactional backend operations.
