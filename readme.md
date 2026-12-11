> **Updated release:** Read [Production handoff and showcase instructions](docs/PRODUCTION_HANDOFF.md) first. The new lecture pipeline supersedes earlier selectable-text/manual-only instructions. Run `alembic upgrade head` before starting the backend.

# Study Suspects

A Next.js + FastAPI prototype for source-grounded, two-suspect lecture investigations. Students upload a **selectable-text PDF** or type verified notes, review concepts, question suspects (three turns maximum), diagnose a misconception, and receive separately graded explanation/application feedback.

## Start here

**[macOS and Windows setup + smoke tests](docs/RUN_MAC_WINDOWS.md)** — copy/paste commands for both platforms, Supabase configuration, offline demo, live mode and troubleshooting.

**[Provider-independent AI guide](docs/AI_PROVIDERS.md)** — switch OpenAI, Groq, OpenRouter, Google/Gemini, Mistral, DeepSeek, Ollama or LiteLLM-native models by editing `backend/.env`. No AI vendor appears in the Pydantic schemas.

**[Milestone 2 demo plan](docs/MILESTONE_2_DEMO.md)** — presentation checklist and limitations.

## Architecture

- `frontend/src/app/(workspace)/`: Supabase login, uploads, editable concepts, progress and resume.
- `frontend/src/app/investigate/[roundId]/`: Student 1's investigation UI.
- `backend/app/api/`: authenticated FastAPI endpoints and ownership enforcement.
- `backend/app/models/`: six SQLAlchemy entities and Alembic schema.
- `backend/app/ai/providers.py`: model/provider transport selection and Pydantic validation.
- `backend/app/ai/interface.py`: four provider-independent educational AI tasks (concepts, setup, dialogue, grading).
- `backend/app/ai/validation.py`: deterministic source-grounding checks.
- `frontend/src/mocks/`: explicitly synthetic local-only demo cases; hidden answer keys remain server-side.

## Testing

```bash
cd backend
python -m pip install -e '.[dev]'
python -m pytest -q
python -m alembic upgrade head
```

Then in `frontend/` run `npm ci`, `npm run typecheck`, `npm run build`, and `npm run dev`.

## Honest limitations

1. The PDF parser remains PyMuPDF and **does not understand diagrams, equations or scanned layouts reliably**. Use verified typed notes for the milestone demo. Advanced PDF parsing is deferred pending evaluation.
2. Source page/quote validation is structural, not a guarantee that a model's educational claims are correct. Review generated content with real source material.
3. Local automated tests use a fake provider. Real provider calls, external Supabase OAuth, and production deployment require your own credentials and end-to-end validation.
4. The offline mock is intentionally synthetic and unavailable in production builds; it must never be presented as genuine AI.

Private credentials belong in untracked `.env` / `.env.local` files; never commit them.
