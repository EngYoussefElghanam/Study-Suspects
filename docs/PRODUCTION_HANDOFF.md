# Study Suspects — upgraded lecture pipeline

## Run locally (existing Supabase project)

Keep your existing `backend/.env` and `frontend/.env.local`; do not overwrite real secrets. If you are starting fresh, copy the `.example` files and configure the database, Supabase and API settings. Rotate any previously exposed API keys. The application never embeds private provider keys in the frontend.

### Backend (macOS)

```bash
brew install tesseract
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
alembic upgrade head
python -m pytest -q
uvicorn app.main:app --reload --port 8000
```

For Ubuntu install `tesseract-ocr` and `tesseract-ocr-eng`. For OCR in other languages, install the appropriate traineddata and set `PDF_OCR_LANGUAGE` (e.g. `eng+ara` when both are installed). If MuPDF cannot locate traineddata, set `TESSDATA_PREFIX` to its directory. OCR is optional for native PDFs. Do not use `create_all` instead of the migration for an existing DB.

Suggested settings in `backend/.env` (merge, don't duplicate):

```dotenv
AI_MODE=live
CONCEPT_EXTRACTION_MODE=ai
AI_TRANSPORT=compatible
AI_PROVIDER=groq
AI_MODEL=openai/gpt-oss-20b
# GROQ_API_KEY=<your own key>
PDF_EXTRACTION_MODE=hybrid
PDF_OCR_LANGUAGE=eng
AI_REQUEST_TIMEOUT=90
```

The text model example is the model used in your earlier configuration, not a verified current provider offering. Choose a model that your account actually exposes and that accepts Chat Completions JSON mode. `AI_MODEL` is the authoritative setting. Other compatible endpoints can be selected through `AI_PROVIDER` or `AI_BASE_URL`. For offline source review use `AI_MODE=disabled` and `CONCEPT_EXTRACTION_MODE=manual`; investigation generation still requires live AI. To supplement text/OCR with diagram interpretation set `PDF_EXTRACTION_MODE=vision` and `PDF_VISION_MODEL=<a supported multimodal model on the configured endpoint>`. Page images are sent to that AI provider in vision mode, and extracted text is sent for live concepts/rounds. Do not upload confidential lectures without the appropriate permission. Native/hybrid extraction itself is local.

### Frontend (second terminal)

```bash
cd frontend
npm ci
npm run typecheck
npm run build
npm run dev
```

Ensure `NEXT_PUBLIC_DATA_MODE=live`, `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000`, and your existing Supabase project URL/publishable key. Open http://localhost:3000 and sign in. For a production deployment, use PostgreSQL, HTTPS, trusted `FRONTEND_ORIGIN`, a private Supabase Storage bucket and server-only credentials; apply migrations before serving traffic.

## What changed

- Native PDF layout blocks, column ordering, repeated margin cleanup, bounded chunks and source page references. Sparse image pages can use Tesseract OCR; optional vision mode adds separately labeled visual descriptions, never treating those as verbatim source quotes. Page skips/failures are surfaced instead of silently claimed as success.
- Lecture limits: 15 MiB, 80 pages, 180,000 extracted characters, 20 vision-analyzed pages. OCR/native output can still contain transcription/layout errors. Scan-only diagrams without readable evidence may not yield a concept; vision is supplemental, not a source of fabricated facts.
- Lazy OpenAI-compatible transport, JSON/Pydantic validation, no import-time API client or hard-coded provider. Structured generation checks quote existence, exact passage IDs, derives page citations server-side, retries invalid output once, merges normalized duplicate titles, and caps concepts at 48 with coverage across the document. Exact quotes are verified at generation time; source passage IDs are persisted, not the separate quote strings. Citation validation is not semantic entailment, so concept correctness still requires review. Different titles can represent duplicate concepts; no semantic dedup claim is made.
- Locked answer key determines suspect selection correctness, not the grader's predicted boolean. Investigation source quote must match original extracted text or OCR (never an AI visual description). Existing private round/ownership/idempotency boundaries preserved.
- Heavy extraction and generation are offloaded from the event loop; DB writes are delayed until concept generation succeeds. Original storage rollback is best-effort. Extraction remains synchronous from the client's perspective; multiple pages/providers can make uploads lengthy. For high-volume public deployment add a durable worker queue, rate limiting, resource isolation, monitoring, backups, retention policies and load/security testing.
- New migration persists extraction quality reports; old documents continue to load without a report. Authenticated original PDF download, per-concept evidence, filters, progress indicators, clearer loading/empty states and extraction notices.

## Showcase

Use `demo/Networks_Lecture_Showcase.pdf`, an original four-page computer-networks teaching fixture with a TCP sequence diagram, two-column text, a worked table, and an image-only final page. Start with hybrid OCR, upload it, inspect the report (four pages, OCR page 4 when installed), open the evidence in a concept card, and start an investigation. A useful concept is the distinction between the receive window and congestion window. Try the transfer example: cwnd=8000, rwnd=4000, in-flight=1500; capacity is 2500 bytes. The exact generated concept titles and questions vary by provider. The fixture is not a downloaded university lecture or a benchmark dataset.

## Verification performed in the build environment

- 37 backend tests passed, including the existing concurrency/privacy tests, real PDF native extraction and OCR, quote rejection/retry, batch coverage, provider configuration, report persistence and original PDF ownership.
- Real four-page fixture: 4 passages, OCR page 4, no extraction warnings on the installed English OCR engine. PDF rendered and visually checked.
- SQLite Alembic fresh migration to `0002_extraction_report` succeeded.
- Changed TypeScript/TSX files transpiled without syntax diagnostics. Full type-check/build/browser test could not run: npm registry DNS resolution failed (`EAI_AGAIN`). Live external AI and Supabase deployment were not exercised; offline provider doubles validate contracts, not model quality. Before public release run the frontend checks, test a live upload and round with your provider, test PostgreSQL migration and private storage, review model quality across varied lectures, and validate production operational limits.
