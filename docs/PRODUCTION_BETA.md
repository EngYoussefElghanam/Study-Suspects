# Study Suspects — controlled production beta

Apply the Clean Extraction patch before this upgrade. Existing DB rows, lecture PDFs,
user approvals and rounds are not rewritten. No new dependency or DB migration
is required by this patch; normal Alembic migrations must still be applied.

## Server-only AI configuration

Use deployment environment variables, not the frontend bundle or a committed .env:

```dotenv
AI_MODE=live
AI_PROVIDER=groq
AI_TRANSPORT=compatible
AI_MODEL=openai/gpt-oss-20b
GROQ_API_KEYS=replace_with_key_one,replace_with_key_two
CONCEPT_EXTRACTION_MODE=ai
PDF_EXTRACTION_MODE=smart
PDF_EXTRACTION_PROVIDER=local
LECTURE_SOURCE_FIRST=true
LECTURE_SINGLE_CALL=true
LECTURE_QUALITY_REVIEW=true
AI_REQUEST_TIMEOUT=90
```

Keep your existing PDF_EXTRACTION_PROVIDER=paddleocr or auto if you need
the remote parser and already have it configured. Local parsing does not
interpret complex diagrams or repair unreadable equations; inspect the PDF.

GROQ_API_KEY and AI_API_KEY remain supported; both are included in the pool
if configured for Groq, together with GROQ_API_KEYS. Use only authorized Groq
credentials in this configuration. Remove old/revoked keys from deployment
settings. The pool deduplicates credentials, picks healthy keys round-robin,
and disables a credential receiving HTTP 401 until restart. Every configured credential (up to 16) can be attempted on authentication
failures, within the shared request deadline. Temporary service/connect failures
get at most one short same-key retry; ambiguous timeouts and permission errors
are not replayed. A 429 opens a process-wide
cooldown for all pooled keys; the provider's Retry-After is honored when
available. A key pool is credential redundancy, not additional organization
quota. Do not distribute requests across accounts to bypass provider limits.

Official provider rate-limit documentation:
https://console.groq.com/docs/rate-limits

## Concept quality review

Fast mode (LECTURE_SINGLE_CALL=true is retained for compatibility) now allows
one mapping completion and one quality-review completion per healthy new lecture.
Malformed structured responses can trigger one repair attempt per stage.
With quality review enabled, mapping considers the full source catalog, including structured headings. Local headings provide a fallback instead of bypassing semantic mapping. Both calls have bounded
input previews and timeouts. The review may rename, merge and discard
redundant candidates, but all unique educational source IDs must remain
covered. It never replaces the original passages with generated notes.
Invalid or unavailable reviews use the sanitized original plan, display an
explicit warning, and still require student approval. Generic document-navigation titles and unresolved page placeholders are never published in quality-review mode; unassigned passages remain saved and are disclosed. Very large catalogs
that exceed the review budget are also marked as unreviewed. A reviewer
samples source excerpts; it is not a proof of factual or OCR correctness.

Mapping is checkpointed before review. A finished job is not reviewed on
reopening. User-requested local bypass skips AI review. Existing completed
lectures are not automatically reprocessed; reupload to regenerate.
Optional explanations, investigations, dialogue and grading are separate
AI operations with their own costs.

## Before inviting students

- Use APP_ENV=production, persistent PostgreSQL (DATABASE_URL), and
  STORAGE_BACKEND=supabase with a **private** lecture-documents bucket.
  Set SUPABASE_URL, SUPABASE_PUBLISHABLE_KEY and server-only
  SUPABASE_SERVICE_ROLE_KEY in the backend environment.
- Set FRONTEND_ORIGIN to the exact deployed HTTPS frontend origin.
  Set NEXT_PUBLIC_DATA_MODE=live, NEXT_PUBLIC_API_BASE_URL to the backend
  HTTPS origin, and the public Supabase URL/publishable key in the frontend.
  Configure Supabase sign-in redirect URLs for the deployed domain.
- Run alembic upgrade head before starting the backend. For the initial
  beta, use one backend instance and one Uvicorn worker: credential
  cooldowns and advance locks are process-local. Add distributed rate
  limiting and shared job locks before scaling replicas.
- Revoke previously disclosed credentials; never commit backend/.env,
  frontend/.env.local or database files. Use the hosting platform's
  secret store for credentials, and review Groq usage and spending limits.
- Start with an invited group of friends, restrict account creation/access
  where appropriate, set hosting rate limits and budgets, and monitor
  uploads, 401/429 errors, and latency. The app does not yet enforce a
  persistent per-user global AI budget.
- Inform testers that uploaded lecture excerpts are sent to the selected
  AI service; do not upload personal or confidential course materials.
- Smoke test with a clean PDF, long PDF, diagram-heavy PDF, invalid/revoked
  key, exhausted organization quota, two accounts, Google sign-in,
  deletion and an investigation/grade. Verify users cannot access each
  other's files or rounds, and test backup/restore before broader rollout.

## Checks

From backend: python -m pytest -q
From frontend: npm run typecheck; npm run lint; node --test tests/*.test.cjs

The automated suite uses mocked providers and temporary databases.
The deploy operator must still smoke-test actual hosted services.

## OCR availability

PaddleOCR remains the primary document parser. Smart mode with provider
`paddleocr` or `auto` automatically recovers by default
(`PADDLEOCR_AUTO_FALLBACK=true`). A confirmed failed/expired job is resubmitted
once; temporary status/download failures retry the same job twice, and a job
that waits over five minutes falls back. Ambiguous failed submissions are not
blindly replayed. Disable automatic recovery with
`PADDLEOCR_AUTO_FALLBACK=false` if manual recovery is preferred.

Backup extraction keeps adequate native PDF text, then optionally uses
OCR.space for sparse pages, and finally tries local Tesseract. Set a private
server-side `OCRSPACE_API_KEY` only if you want to enable that additional
third-party service. Register at https://ocr.space/ocrapi; the free plan has
limits (including 1 MB per file and 500 requests per day per IP at the time
of this release). The app sends individual bounded JPEG page images only
when needed, caps remote backup attempts at 12 per lecture, and skips further
remote attempts after provider failure. HTTP 429 opens a process-local
cooldown across documents. Inform testers of the additional data processor
before enabling the service, and avoid private/sensitive lecture content.

For the final local backup, install the Tesseract OCR executable and English
trained data on the backend host (e.g. brew install tesseract on macOS,
or install tesseract-ocr and tesseract-ocr-eng on Debian/Ubuntu).
No additional Python dependency is needed. Without local OCR installed, saved
native text remains available and unrecoverable pages are reported.

OCR.space and Tesseract are text-only fallbacks, not equivalent replacements
for PaddleOCR-VL's mathematical/layout understanding. Review visual material
against the original. No Groq vision calls are added, and each backup page
is checkpointed. The tests mock external OCR requests; smoke-test the real
service and deployment environment before a public rollout.

## Mandatory investigation review

Every newly generated investigation now requires a separate semantic review,
including subjects with no math notation. The reviewer sees the claims, question
and sources without the proposed culprit or misconception answer key. It checks
every clause, universal claims, complexity, conditions and source support.
Both-wrong, both-correct and uncertain verdicts reject the candidate before it
is persisted; bounded recovery may generate another candidate. A normal valid
investigation now uses two AI calls, sharing the existing deadline and budget.
An AI reviewer can still make factual mistakes; this is a quality gate, not a
guarantee of correctness. Existing saved rounds are unchanged. Discard and
replace a questionable unfinished round to apply the new checks.
