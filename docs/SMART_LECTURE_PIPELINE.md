# Smart lecture processing (resumable, free-tier compatible)

## Enable
Keep the existing backend `.env`, credentials, database and storage settings. Set:

```dotenv
AI_MODE=live
CONCEPT_EXTRACTION_MODE=ai
AI_TRANSPORT=compatible
AI_PROVIDER=groq
AI_MODEL=openai/gpt-oss-20b
PDF_EXTRACTION_MODE=smart
PDF_VISION_MODEL=qwen/qwen3.8-27b
PDF_OCR_LANGUAGE=eng
AI_REQUEST_TIMEOUT=90
```

Do not duplicate existing keys or commit secrets. Model availability and limits depend on your account. A selected PDF page is sent to the configured AI provider; use only materials you are permitted to process there.

Frontend: `npm install` (not `npm ci` for this upgrade, as the new KaTeX dependency must be resolved into the existing lockfile), then `npm run typecheck` and `npm run dev`. Commit the resulting lockfile with the changes. KaTeX has no API fee. Backend: `python -m pytest -q`; start Uvicorn normally. No new backend dependencies or database migrations are needed if all previous patches were applied.

## Processing design
- Upload stores the original PDF and native/OCR sources before any AI generation. The existing extraction report JSON stores a private, revisioned job checkpoint.
- Select visual pages by displayed image area, vector graphics and math-text heuristics, even when native text is present. Render only the selected pages at up to 2000px on their longer edge, and send one image at a time. Retain original native/OCR passages, and label AI page transcriptions explicitly. Do not treat a transcription as a verified original quotation.
- Topic discovery maps short, bounded source batches to topics and checks the returned source IDs. Non-teaching passages may be identified (for example, title pages and references). Preserve the source itself regardless. The global plan consolidates overlapping topics; very large catalogs are consolidated in bounded subsets, and the system preserves distinct topics instead of forcing a lossy merge.
- Write per-topic notes in bounded source batches, accumulating every successful batch. Store the concept with server-derived source IDs and page numbers only when all its batches are complete. Use LaTeX math delimiters and render them using KaTeX with trust disabled. The user must approve new notes before investigation. Source-reference validation is not semantic proof of all claims or equations.
- `POST /api/documents/{id}/advance` advances one checkpoint; `/retry-concepts` also advances smart jobs. Access requires document ownership. A revision check prevents concurrent writes from duplicating checkpoints. It does not guarantee that a concurrent request cannot spend extra provider tokens.
- The browser requests the next checkpoint while the selected document is processing. Pause takes effect after the current step. Closing the tab stops issuing further requests; reopen the lecture and click Resume AI processing. There is no independent worker. A rate-limit response saves the next eligible retry time. Short cooldowns can be retried in the open browser; long waits or persistent errors pause safely. No silent manual fallback is used in smart mode. Previous hybrid/manual modes and documents are preserved.
- The checkpoint cache is per lecture, not cross-upload deduplication. Reuploading an old lecture creates a new job and may repeat AI work. Resuming the same job does not repeat committed stages.

## Real regression lecture acceptance benchmark
Using `Lecture 9.1 Supervised Learning-Regression.pdf` (not distributed here): local extraction yielded 21 pages, 21 native/OCR passages, and 14 OCR pages. The smart classifier selected 18 visual pages: 2 and 4–20. Rendered pages 4, 14 and 20 locally as image payloads. This benchmark does not prove that live AI transcriptions are accurate.

1. Upload the actual PDF again after enabling smart mode. Observe visual page count, mapping and topic-plan stages. Pause and resume partway through.
2. Check topic notes across pages: squared-error loss (7, 10, 14), vectorization (8–10), direct linear algebra solution (11–12), gradient descent (13, 15–19) and normal equations/invertibility (20). Topic grouping may differ.
3. Inspect the original PDF against LaTeX and numerical examples. Correct OCR/vision mistakes before approval.
4. Verify a full investigation and 6-mark assessment after approval. Existing tests cover the legacy game flow and smart source persistence, not live inference.
5. If quota is exceeded, observe the saved checkpoint and retry countdown. The same lecture should resume without creating manual concepts. If validation repeatedly fails, check server configuration and the visible processing notice.

## Verification limits
78 offline backend tests pass. New tests cover mixed-layout selection, retaining native sources, partition validation, note accumulation, rate-limit checkpoint recovery, ownership and invalid source handling. All modified TypeScript files parsed without syntax errors. Full npm install/build and real API calls require the developer's machine and credentials. This is a local/demo-ready architectural upgrade subject to live acceptance testing, not a guarantee of perfect transcription or unlimited free quota.
