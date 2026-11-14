> **Updated 14 November 2026:** This earlier Student 2 handoff is archived for historical context. The actual latest setup guide is [RUN_MAC_WINDOWS.md](RUN_MAC_WINDOWS.md); provider/model switching is documented in [AI_PROVIDERS.md](AI_PROVIDERS.md). The four AI functions are now implemented (offline tests passing), so statements below about missing stubs and 21 tests are outdated. Do not use the old environment variable instructions.

# Student 2 — ready-to-run handoff (November 13, 2026)

This ZIP contains **Student 2's platform implementation**. It is not yet a complete *live AI* product: Student 3 must implement the four `backend/app/ai/interface.py` functions, and you must configure external services. The Next.js synthetic mock remains intentionally available.

## Local setup (first time)

**1. Create a Supabase project** with Email auth enabled. Copy its **Project URL** and **publishable key** (or legacy anon key). Optionally enable Google OAuth in Supabase Auth provider settings and allow your localhost redirect URL. Never put the Supabase **service-role key** in `NEXT_PUBLIC_*` variables.

**2. Backend**, from project root:

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
cp .env.example .env
# Edit .env: SUPABASE_URL=... SUPABASE_PUBLISHABLE_KEY=...
# SQLite + private local upload dir work for development. No database server needed.
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Verify `http://localhost:8000/health` and `http://localhost:8000/docs`.

**3. Frontend**, in another terminal:

```sh
cd frontend
npm ci
cp .env.local.example .env.local
# Set NEXT_PUBLIC_DATA_MODE=live, NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
# Add NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY
npm run typecheck
npm run build
npm run dev
```

Open `http://localhost:3000/login` to create/sign in to an account, then `/` to upload a selectable-text PDF or typed notes. A developer-only synthetic demo is still available with `NEXT_PUBLIC_DATA_MODE=mock` and does not require Supabase.

**4. Connect Student 3's AI code**: once they replace the stubs in `backend/app/ai/interface.py`, set `AI_MODE=live` in backend `.env` and provide their `OPENAI_API_KEY`, model and other required config. Restart backend. Until then, upload works and creates **manual review drafts**, but starting a new real investigation returns `503 AI_NOT_READY`. This is deliberate, not a broken endpoint.

## Backend test & one-command migration

```sh
cd backend
pytest -q           # 21 passed in the submitted environment
alembic upgrade head
alembic current     # 0001_initial (head)
```

For a real end-to-end test with Student 3: upload a lecture, review/approve a concept, start round, ask three questions, try a fourth via raw HTTP (must fail), submit, retry submit (must match), refresh (must retain grading) and sign in as a second user (must not see the first user's IDs).

## Production deployment checklist

1. Set `APP_ENV=production`, `DATABASE_URL=postgresql+psycopg://...` on Railway; run `alembic upgrade head` before `uvicorn`.
2. Create a **private** Supabase Storage bucket named `lecture-documents`. Set `STORAGE_BACKEND=supabase`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SERVICE_ROLE_KEY` and `SUPABASE_STORAGE_BUCKET` only on the **backend**. The service-role key bypasses RLS; keep the bucket private and never expose the key to browsers.
3. Deploy `frontend/` as Vercel root. Set `NEXT_PUBLIC_DATA_MODE=live`, `NEXT_PUBLIC_API_BASE_URL=https://YOUR-RAILWAY-SERVICE`, Supabase URL and publishable key. Redeploy when `NEXT_PUBLIC_*` values change.
4. Set `FRONTEND_ORIGIN=https://YOUR-VERCEL-DOMAIN` on backend CORS. Add production origin/redirect URLs to Supabase Auth. Check an unauthenticated request gets 401.
5. Verify real PDF upload, cross-user access denial, cap and answer-key privacy, refresh, server logs and Sentry if configured. Don't claim production deployment or real AI is complete before these checks pass.
6. Do not commit `.env`, `private_uploads`, `.db`, API keys, Supabase service role or any real uploaded lecture content.

## Changes for teammates

- **Student 1:** `frontend/src/lib/api.ts` now injects verified Supabase access-token headers in live mode, and preserves `/api/mock` in mock mode. Existing `roundApi.get`, `ask`, `submit`, `dispute` method signatures are intact. `NEXT_PUBLIC_DATA_MODE=live` activates live backend. Student 1 can hook the investigation UI up without rewriting HTTP calls. Live API errors stay visible. The more elaborate root-level UI components remain Student 1's responsibility.
- **Student 3:** Keep `backend/app/ai/interface.py` function signatures exactly as defined. The backend imports four functions and validates them with `backend/app/ai/schemas.py` and `validation.py`. The AI functions receive `PassageInput` and `RoundSetup` objects and must return the declared models. An invalid/ungrounded response becomes a clear API error; failed ask does not consume questions.
- **Both:** API contract in `docs/API_CONTRACT.md` remains unchanged. New additive `GET /api/documents` and `/api/documents/{id}/passages` support workspace progress and source preview.

## Known limitations

- Real AI requires Student 3's implementation and externally supplied API key.
- No Supabase, PostgreSQL, Railway or Vercel credentials were supplied; therefore no live deployment or live account login was tested here.
- Frontend dependency installation failed in the execution environment due unavailable npm packages; typecheck and production build must be run on a network-enabled machine.
- PDF OCR, scanned PDFs, semantic PDF diagrams, background queues and optional dashboards are deliberately out of scope.
