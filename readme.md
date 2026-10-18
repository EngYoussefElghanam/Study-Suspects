# Study Suspects — corrected team starter (19 October 2026)

**Status:** runnable Next.js starter with **one synthetic local investigation demo**; runnable FastAPI health endpoint, PDF parser and tests. **NOT a finished product.** Real authentication, uploads, database persistence and LLM operations are deliberately assigned to the three students and are **not implemented**. The backend returns HTTP 501 for incomplete feature endpoints rather than pretending they're operational.

## First steps

1. Read [`docs/team/00_START_HERE.md`](docs/team/00_START_HERE.md), then send each teammate their own `docs/team/0X_*.md` assignment.
2. Install **Node.js 20.9+** (22 LTS recommended) and **Python 3.11+**.
3. Frontend:

   ```bash
   cd frontend
   cp .env.local.example .env.local
   npm install  # then commit the generated package-lock.json in the first setup PR
   npm run dev
   ```

   Open <http://localhost:3000> and select **Open local demo round**. Try three questions, then diagnose Suspect B and answer `SEQ = 500, ACK = 101`.

4. Backend (new terminal):

   ```bash
   cd backend
   python -m venv .venv
   source .venv/bin/activate # Windows: .venv\\Scripts\\activate
   pip install -e '.[dev]'
   uvicorn app.main:app --reload --port 8000
   ```

   <http://localhost:8000/health> should return `{"status":"ok",...}`. <http://localhost:8000/docs> provides route inventory.

5. Run checks:

   ```bash
   # terminal in backend, with environment activated
   pytest -q
   # terminal in frontend, after npm install
   npm run typecheck
   npm run build
   ```

## What is safely separated

- `frontend/src/mocks/seed_rounds.json` contains **only safe-to-show round data**. No flawed-suspect identifier or hidden answer key.
- `frontend/server/fixtures/private_seed_rounds.json` is read **only in Next.js server-only routes** at `/api/mock/*`. Production builds return 404 from these demo routes. This avoids hiding an answer key in a public frontend JSON bundle.
- `frontend/src/lib/api.ts` is the single client API adapter. `NEXT_PUBLIC_DATA_MODE=mock` uses the Next.js local server. `api` mode switches to the FastAPI URL **but requires Student 2 to implement authentication and endpoints first**.
- `backend/app/ai/schemas.py` defines strict Pydantic output models. Student 3 fills `interface.py` implementations and tests actual OpenAI parsing.
- All production lecture input, grading, and storage must enforce authenticated ownership and validation server side. **Mock session IDs are NOT authentication.**

## Repo layout & ownership

```text
frontend/
  src/app/(workspace)/           Student 2 UI
  src/app/investigate/[roundId]/ Student 1 UI
  src/components/investigation/ Student 1 components
  src/components/workspace/     Student 2 components
  src/lib/api.ts                SHARED — review approval required
  src/types/contracts.ts       SHARED CONTRACT — review approval required
  src/mocks/seed_rounds.json   Student 3 PUBLIC fixtures
  server/fixtures/             Student 3 PRIVATE fixtures (server-only)
  src/app/api/mock/            SHARED scaffolding; do not use in production
backend/
  app/main.py                  SHARED app bootstrap
  app/api/                     Student 2 REST routes
  app/models/                  Student 2 DB/Alembic
  app/services/                Student 2 PDF pipeline
  app/ai/                      Student 3 structured generation/grading
  tests/                       Shared tests, each team member adds relevant tests
docs/team/                      Sendable individual task sheets
docs/gates/                     Checklists and evidence requirements
```

## Contracts, integration and source quality

- Canonical API spec: [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md). Original proposed field names retained (e.g. `questions_remaining`, `cited_pages`).
- TypeScript type source: `frontend/src/types/contracts.ts` (corrected plural filename).
- Structured AI schemas: `backend/app/ai/schemas.py`, with all OpenAI-facing fields explicitly required.
- The original ZIP contained no working frontend/back-end application. This rebuild adds a minimal executable scaffold, not a full implementation of the remaining milestones.
- **Validation status:** 11 backend pytest tests pass and all 17 TS/TSX source files parse successfully. A full `npm run typecheck` / Next.js build could **not** be run here because npm dependency installation timed out; Student 2 must perform these on a network-enabled development machine and check in `package-lock.json` at Recovery Gate.
- Do **not** represent the TCP fixture as a real lecture extract. Student 3 must replace it with verified PDF-based material.
- Read [`docs/integration_playbook.md`](docs/integration_playbook.md) for integration workflow and real security requirements.

## Milestones (Africa/Cairo local time)

| Gate | Due | Objective |
|---|---|---|
| Recovery Gate | **Oct 20, 2026, 20:00** | Both starters run; verified first seed case handed off; initial wireframes |
| Build Gate | **Oct 24, 2026, 20:00** | Independently testable vertical slices and five draft fixtures |
| Integration Gate | **Oct 28, 2026, 20:00** | Full local flow rehearsal and contract/security checks |
| Milestone 1 | **Oct 31, 2026, 18:00** | Demonstrate fixed-content end-to-end flow plus functioning documented workspace features |
| Milestone 2 | **Nov 14, 2026, 20:00** | Live AI, backend persistence and usability findings |
| Milestone 3 | **Nov 28, 2026, 20:00** | Accessibility, validation and safe deployment |
| Final delivery | **Dec 19, 2026** | University presentation, documentation and final report |

**Reminder:** Due times above are internal team targets introduced in the corrected plan. Confirm actual course submission time separately.
