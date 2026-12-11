# Source-first Smart Lecture Pipeline

## Upgrade existing installations

Keep `AI_MODE=live`, `CONCEPT_EXTRACTION_MODE=ai`, your existing Groq model/key,
PaddleOCR token and database settings. Set `PDF_EXTRACTION_MODE=smart`,
`PDF_EXTRACTION_PROVIDER=auto` and `LECTURE_SOURCE_FIRST=true` in `backend/.env`.
Restart both processes. No new Python or npm dependency and no migration.

A paused lecture in the **write** phase already has a topic plan. Resume it;
publication now uses its saved passages locally, without reuploading, calling
PaddleOCR or requesting new Groq notes. Completed topics (including edits and
investigation history) are kept. Only unfinished generated notes are discarded.
New concepts require explicit review and approval as before.

## New uploads

- Native text is extracted locally. A conservative heuristic routes sufficiently
  prose-like scans through OCR alone; math-heavy, image-heavy or uncertain pages
  are submitted as one PDF subset to PaddleOCR. This is not a perfect classifier:
  select `PDF_EXTRACTION_PROVIDER=paddleocr` to force full-document parsing.
- Subset positions are mapped to original PDF page numbers. Optional
  `PADDLEOCR_CHART_RECOGNITION=false` disables chart recognition, at a possible
  accuracy cost. Default is true. Local OCR can still run during preflight.
- Remote extraction is cached for identical PDF bytes, parser configuration and
  selected pages within a single user's account. Existing older jobs without
  cache metadata are not reprocessed just to populate the cache. Cache hits
  still perform local preflight and topic mapping; no cross-user cache.
- Topic mapping is batched and global merging uses compact metadata. Exact
  title groups merge locally. Invalid mapping retries a smaller batch before
  locally grouping headings; invalid global grouping preserves distinct topics.
  Local grouping is prominently reported, not represented as verified AI output.
- A student can explicitly choose **Use saved sources now** when mapping or
  organization is paused. It retains the existing mapped topics and groups
  remaining source material by local headings without AI.
- Once the topic plan is available, publishing the notebook is a single local
  transaction. No mandatory note-writing model calls. The notes show the saved
  source passages, not a polished AI paraphrase. Full source material is always
  accessible through the evidence viewer; exceptionally large topics use a
  pointer in the editable summary rather than truncating source text.
- **Generate explanation** requests one bounded source batch; **Explain next
  section** continues until complete. Results are saved per topic and separate
  from source notes. Failed requests leave previously saved parts intact.
  Explanations are not semantic proof of source fidelity; review against the PDF.
- Investigations on new source-first topics use a stable bounded evidence subset
  (approximately 6500 source characters plus the round prompt); the complete
  topic stays available in the notebook. Existing rounds and older concepts
  keep the previous behavior. AI still handles investigations and grading.

## Operational limitations

Processing remains browser-driven. PaddleOCR is an asynchronous remote service;
its queue and result time are outside the application. AI mapping and optional
explanations still consume quota. Quota pauses are handled by the existing
cooldown logic; the explicit local publishing option avoids mapping quota.
The app still limits uploaded PDFs to 80 pages / 15 MB. Existing one-process
locks and optimistic revision checks protect normal concurrent requests; this
is not a distributed exactly-once job system. Only upload documents permitted
for transmission to the hosted parser/AI provider.
