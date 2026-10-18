# Study Suspects — corrected starter + LIGHT A-to-Z team plan (19 October 2026)

**Status:** runnable Next.js starter with **one synthetic local investigation demo**; runnable FastAPI health endpoint, PDF parser and tests. **NOT a finished product.** Real authentication, uploads, database persistence and LLM operations are deliberately assigned to the three students and are **not implemented**. The backend returns HTTP 501 for incomplete feature endpoints rather than pretending they're operational.

## First steps

1. Read [`docs/team/00_START_HERE.md`](docs/team/00_START_HERE.md) and the full [`master roadmap`](docs/team/04_MASTER_ROADMAP.md). Send each teammate their own `docs/team/0X_*.md` assignment. These lighter weekly tasks replace the earlier overloaded team assignments.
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

## Lighter work plan (supersedes the original gate schedule)

**Target:** 6-8 hours per member per week, one weekly hand-in each; reserve Oct 29-31, Nov 12-14, Nov 26-28 for testing and stability. Keep **Nov 29-Dec 18 mainly for user testing, polishing, documentation, coursework revision and presentation practice**. Features not yet live remain explicitly labeled mock. Read the role sheets for every task from start through final presentation.

| Gate | Date | Objective |
|---|---|---|
| First check | **Oct 22** | Each person runs / proves one small thing |
| M1 integration | **Oct 26-29** | One reviewed seed case and basic workspace joined; feature freeze Oct 29 |
| Milestone 1 | **Oct 31** | Fixed-content full round and minimal sign-in/PDF/concept workspace (honest mock/live labels) |
| M2 integration | **Nov 6-11** | Backend persistence and one validated live AI round; feature freeze Nov 12 |
| Milestone 2 | **Nov 14** | Live dialogue/grading, stored progress, preliminary HCI sessions |
| M3 release candidate | **Nov 25** | Deployment, accessibility and quality checks; feature freeze Nov 26 |
| Milestone 3 | **Nov 28** | Stable deployed MVP, 5-8 real usability sessions and validation summary |
| Revision/report | **Nov 29-Dec 11** | Fixes, user-feedback improvements, report and slides |
| Dress rehearsals | **Dec 16 / Dec 18** | Final timed demo and backup checks |
| Final | **Dec 19** | University presentation, report and release |

**Check actual faculty due times** independently. The earlier team reference demanded Google/email sign-in and five reviewed cases by M1; the lighter plan phases these tasks. Confirm that sequencing with the course instructor instead of misrepresenting them as delivered.
