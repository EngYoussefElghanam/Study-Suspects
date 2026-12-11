# Fast lecture mode

Use `PDF_EXTRACTION_MODE=smart`, `LECTURE_SINGLE_CALL=true`,
`LECTURE_SOURCE_FIRST=true`, `CONCEPT_EXTRACTION_MODE=ai`, `AI_MODE=live`.
Choose `PDF_EXTRACTION_PROVIDER=local` for the fastest local text/OCR path or
`auto` for selective PaddleOCR on complex slides. Local mode does not interpret
visual equations or diagrams; it reports this limitation. Both modes allow at
most one Groq completion during normal notebook creation. No provider JSON retry,
short HTTP retry, extra global merge, or per-topic rewriting is used in this mode.

The single call sees compact excerpts with source IDs. Full selected source
passages are kept in the notebook. If mapping is incomplete, invalid, too large
(over 100 source passages or the compact byte budget), or unavailable, the
remaining passages are grouped by local headings without another call. Review
notes before approval. Optional explanations and gameplay remain separate AI
operations. Resuming a previously mapped or writing-stage job reuses its saved
work without an additional mapping request. The old multi-stage pipeline remains
available by setting `LECTURE_SINGLE_CALL=false`.

A provider timeout is capped at 25 seconds per HTTP timeout operation; this is not
a total wall-clock SLA. Remote PaddleOCR latency is separate. The existing
process-local lock and checkpoint protect normal duplicate polling, not arbitrary
multi-worker races or a server crash between sending and saving a request.
