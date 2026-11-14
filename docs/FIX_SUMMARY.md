# Fixed repository — milestone and AI provider integration handoff

**Date:** 14 November 2026

## What was fixed

1. Removed eager OpenAI import/configuration; the backend starts and tests without AI credentials.
2. Added `app/ai/providers.py` with a vendor-independent `StructuredProvider` interface, selectable OpenAI-compatible HTTP transport, and an optional LiteLLM transport.
3. Completed all four educational AI operations: concept extraction, source-backed round setup, stateful two-suspect dialogue, and grading of diagnosis/explanation/application.
4. Kept Pydantic models separate from all provider SDKs, validating JSON locally. Verified passage IDs/pages/quotes and protected the objective correct-suspect Boolean from model errors.
5. Added `AI_PROVIDER`, `AI_MODEL`, `AI_TRANSPORT`, `AI_BASE_URL`, `AI_API_KEY` and `CONCEPT_EXTRACTION_MODE` configuration. Manual concept review now works with live AI questioning.
6. Repaired public/private mock JSON: the TCP demo is playable again and the complete Overloading/Overriding case is normalized. An incomplete stub-vs-mock source draft was preserved in `docs/examples` rather than exposed as a working round.
7. Removed insecure cookie-scraping and hard-coded localhost usage from the alternate uploader; it now uses the shared authenticated HTTP adapter.
8. Reused the same question idempotency key when retrying an uncertain network request. Also deduplicated mock retries.
9. Added clickable page citations and source highlighting. Restored dispute status on reload.
10. Replaced undefined pytest fixtures with offline test fixtures; added provider-independent unit tests and a full fake-provider API round test.
11. Automatic `.env` loading works on both macOS and Windows. Source PDFs aren't written to storage before AI concept generation succeeds.
12. Wrote detailed local installation, demo and provider-switching guides.

## Local test isolation correction (14 November 2026)

A developer with `CONCEPT_EXTRACTION_MODE=manual` in `backend/.env` saw
`6 failed, 32 passed`. The six tests expected the fake AI extractor to generate
pre-approved concepts, but manual mode correctly generates *unapproved* drafts.
The `backend/tests/test_platform_integration.py` fixtures now explicitly select
`manual` for baseline workspace tests and `ai` for tests expecting automatic
AI extraction. No runtime API behavior or user configuration was weakened.

The full backend suite passes (`38 passed`) with both `CONCEPT_EXTRACTION_MODE=manual`
and `CONCEPT_EXTRACTION_MODE=ai`, including when the backend has a live-mode `.env`.

## Verification here

- **38 backend tests passed** with `python -m pytest -q` (offline).
- **Alembic initial migration passed** on a temporary SQLite file.
- Backend `app.main` imports cleanly with no AI key/model configured.
- Two demo cases have valid public/private fixture relationships.
- 20 TS/TSX frontend sources passed TypeScript transpilation **syntax checks**. These are **not** a replacement for a full `npm run typecheck` or Next production build.

## Not verified here (must run on your Mac or Windows machine)

- `npm ci`, `npm run typecheck`, `npm run build` (npm package registry inaccessible here).
- Supabase Auth against your actual project credentials.
- A live vendor API call and model quality on real lecture material.
- Production hosting, external storage, or HCI participants' sessions.

## Deliberately unchanged

- PyMuPDF remains the PDF extractor. Advanced structure-aware PDF parsing was previously agreed to be a **separate planning/benchmark task**, not something to rush into this milestone.
- The provider layer does not invent questions, citations, evaluation scores or AI responses when no model works. Errors are explicit.
- Team-owned root component prototypes were not deleted. The active Next.js components are under `frontend/src/components/investigation/`.

**Next actions:** See [RUN_MAC_WINDOWS.md](RUN_MAC_WINDOWS.md) and [AI_PROVIDERS.md](AI_PROVIDERS.md). Run the frontend build and a full live flow before pushing or making claims about deployed behavior.
