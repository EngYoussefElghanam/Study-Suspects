# Run Study Suspects on macOS and Windows

**Last updated:** 14 November 2026 | **Prerequisites:** Python 3.12 recommended (3.11+ supported), Node.js 22 LTS, npm, internet for dependencies and Supabase.

This repository has TWO modes:

- **Offline/mock UI:** a clearly labeled synthetic TCP investigation. Does not require the backend, Supabase or an AI key. This mode is for a safe fallback demo, **not real AI**.
- **Live platform:** Supabase login + FastAPI + SQLite (local) + PDF/typed notes + persistent rounds. Real AI also requires a provider API key/model or local Ollama. For the live milestone, use verified typed notes because PDF layout comprehension is still limited.

## 1. Unzip / open the project

Extract `Study_Suspects_Provider_Agnostic_Fixed_v2.zip` and open its `Study-Suspects-main` folder in Terminal/PowerShell or VS Code.

> Project commands below assume you're in `Study-Suspects-main`. The two servers use separate terminals. Run `python` while the backend virtual environment is active.

## 2A. macOS — backend (Terminal 1)

```bash
cd backend
python3.12 -m venv .venv    # Or python3 -m venv .venv with a supported Python
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[dev]'
cp .env.example .env
# Edit .env using VS Code or: nano .env
python -m pytest -q
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --port 8000
```

If macOS cannot find `python3.12`, install Python 3.12 via Homebrew (`brew install python@3.12`) or use your supported existing `python3`.

## 2B. Windows — backend (PowerShell Terminal 1)

```powershell
cd backend
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
# Edit .env in VS Code or: notepad .env
python -m pytest -q
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --port 8000
```

If `py -3.12` isn't installed, install Python 3.12 and enable the Windows Python launcher. PowerShell policy change above applies to the current session only; alternatively use Command Prompt with `.venv\Scripts\activate.bat`.

Open `http://localhost:8000/health` — expected JSON `{"status":"ok", ...}`. `http://localhost:8000/docs` lists all API routes. `GET /api/me` without a token should return **401**.

## 3A. macOS — frontend (Terminal 2)

```bash
cd frontend
npm ci
cp .env.local.example .env.local
# Edit .env.local
npm run typecheck
npm run build
npm run dev
```

## 3B. Windows — frontend (PowerShell Terminal 2)

```powershell
cd frontend
npm ci
Copy-Item .env.local.example .env.local
# Edit in VS Code or: notepad .env.local
npm run typecheck
npm run build
npm run dev
```

Open `http://localhost:3000`. If Next.js says port 3000 is in use, close the other server or stop the old process, rather than accidentally using a different URL from your Supabase redirect/CORS settings.

## 4. Setup live Supabase authentication

1. Create a project at https://supabase.com/dashboard.
2. In **Project Settings → API Keys**, copy the project URL and the **publishable** (or legacy anon) key.
3. Enable **Email** authentication under Authentication → Providers; use a real email to complete any confirmation step.
4. Under Authentication → URL Configuration, set `http://localhost:3000` and allow local redirect URLs. Google OAuth is optional and separately configured.
5. Put the *same* project URL and publishable key in **both** environment files below; never put a service-role key in the frontend.

`backend/.env`:

```dotenv
APP_ENV=development
FRONTEND_ORIGIN=http://localhost:3000
DATABASE_URL=sqlite:///./study_suspects.db
SUPABASE_URL=https://YOUR-PROJECT.supabase.co
SUPABASE_PUBLISHABLE_KEY=YOUR_PUBLISHABLE_KEY
STORAGE_BACKEND=local
PRIVATE_UPLOAD_DIR=./private_uploads
AI_MODE=disabled
CONCEPT_EXTRACTION_MODE=manual
```

`frontend/.env.local`:

```dotenv
NEXT_PUBLIC_DATA_MODE=live
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
NEXT_PUBLIC_SUPABASE_URL=https://YOUR-PROJECT.supabase.co
NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=YOUR_PUBLISHABLE_KEY
```

**After editing environment files, restart both servers.** The backend reads `.env` automatically; Windows does not need Unix `source .env` commands.

At this point you can test sign-in, typed notes/PDF, source preview and manual concept editing. **Starting a live AI round is disabled** until AI is configured in step 5.

## 5. Enable real AI (choose one provider)

Refer to [AI_PROVIDERS.md](AI_PROVIDERS.md) for the full provider table. For example, with an OpenAI-compatible **Groq** API:

```dotenv
AI_MODE=live
CONCEPT_EXTRACTION_MODE=manual
AI_TRANSPORT=compatible
AI_PROVIDER=groq
AI_MODEL=YOUR_GROQ_MODEL_ID
GROQ_API_KEY=YOUR_GROQ_SECRET
```

`AI_MODEL` must be a real model offered by the provider. You can instead set `AI_API_KEY` in place of the vendor-specific key. Do not put any model-provider credentials in the frontend. For local Ollama, use `AI_PROVIDER=ollama`, `AI_MODEL=YOUR_LOCAL_MODEL`, and have Ollama running with that model installed.

**For automated concept generation**, set `CONCEPT_EXTRACTION_MODE=ai`; otherwise keep `manual` to review verified note passages before starting a real AI investigation.

For native models not available through OpenAI-compatible APIs (e.g. native Anthropic), run `pip install -e ".[dev,ai-extra]"` (Windows) or `pip install -e '.[dev,ai-extra]'` (macOS), then choose `AI_TRANSPORT=litellm`; see AI_PROVIDERS.md.

## 6. Manual live smoke test

1. With **AI_MODE=live** and **CONCEPT_EXTRACTION_MODE=manual**, sign in through `http://localhost:3000/login`.
2. Paste 150+ characters from a **verified lecture excerpt** into Typed Notes. Do not rely on complex PDFs for the milestone.
3. Open the saved lecture, review its page-1 passage, edit its draft concept title/summary, then **Save** and **Approve**.
4. Click **Start Investigation**. It should create a live AI case and navigate to `/investigate/<id>`.
5. Ask one real question and observe distinct answers from the two suspects. Click a source-page badge.
6. Ask two more questions. The fourth must be refused by the backend, not just the UI.
7. Submit a suspect choice, explanation, and new application answer. Confirm distinct evaluation outcomes.
8. Refresh: the questions, answer and progress should remain. Test with a second account to verify data isolation.

If step 4 returns **503 AI_NOT_CONFIGURED**, check `AI_MODEL`, provider and key. If **503 AI_UNAVAILABLE**, check provider quota, model ID, connectivity, or local Ollama. **422 INVALID_AI_RESPONSE** means the selected model failed Pydantic validation; try a more capable instruction-following model. **422 UNGROUNDED_AI_OUTPUT** means generated citations or quotes were not verifiable. None of these mean the saved document is automatically incorrect.

## 7. Synthetic fallback demo (no Supabase or backend)

In `frontend/.env.local` set:

```dotenv
NEXT_PUBLIC_DATA_MODE=mock
```

Stop and restart `npm run dev`, open `http://localhost:3000/`, then launch the **TCP 3-Way Handshake** demo or visit `/investigate/demo-tcp-handshake`. The independent `lecture1-overloading-overriding` illustrative case is also available at `/investigate/lecture1-overloading-overriding`. Mock data/grades are intentionally synthetic and the mock HTTP routes are disabled in Next.js production mode.

Switch `NEXT_PUBLIC_DATA_MODE=live` back when testing authenticated functionality.

## 8. Before pushing

```bash
# macOS / Git Bash, from repository root
git status --short
git diff --check
```

Windows PowerShell:

```powershell
git status --short
git diff --check
```

Check that `backend/.env`, `frontend/.env.local`, `backend/*.db`, `.venv/`, `node_modules/`, `.next/`, and `private_uploads/` are **not tracked or staged**. Do not run `npm audit fix --force` without reviewing breaking changes. Run `npm audit --omit=dev` for production dependency advisories.

## Troubleshooting

If the integration tests report `CONCEPT_NOT_APPROVED` during a round-start
fixture, ensure you are running the v2 ZIP. Those tests now explicitly override
`CONCEPT_EXTRACTION_MODE` and do not depend on your local `.env`.


| Problem | Action |
|---|---|
| `ModuleNotFoundError: fitz` | Use activated backend venv; `python -m pip install -e ".[dev]"` then rerun tests. The package is **PyMuPDF**, imported as `fitz`. |
| `supabase is not configured` | Fill both URL/key pairs; restart frontend and backend. |
| Browser API requests return 401 | Sign in, verify the same Supabase project in both env files, inspect the backend URL. |
| Next.js typecheck/build errors | Run `npm ci`; fix the exact reported file before deploying. |
| Cannot reach API / CORS error | Verify backend at `:8000` and `FRONTEND_ORIGIN=http://localhost:3000`. |
| Live AI 503 | Confirm `AI_MODE=live` and chosen `AI_MODEL`/key; local tests do **not** call external AI. |
| PDF misses equations/diagrams | Use verified typed notes; intelligent PDF parsing remains future work. |
| Windows `Activate.ps1` blocked | Use session-only execution policy command above, or CMD activation. |

## Validation boundaries

The backend automated tests use deterministic fake providers; **they do not prove a paid/hosted model call succeeds**. The actual frontend build must be run on a machine able to install npm packages. The complete app has not been verified in a cloud deployment.
