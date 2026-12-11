# PaddleOCR full-document parsing

This optional smart-mode provider uses the official PaddleOCR hosted API on AI Studio, not the similarly named paid third-party sites. It submits the original PDF in one multipart request, stores the job ID with the private lecture checkpoint, polls every five seconds, downloads the ordered JSONL results, and saves their Markdown as page-linked source passages. Groq is only used for subsequent topic discovery, organization, notes, and gameplay. No local PaddlePaddle installation or database migration is needed.

## Configuration

Obtain an access token at https://aistudio.baidu.com/account/accessToken (account sign-in required). The official documentation is https://www.paddleocr.ai/latest/en/version3.x/inference_deployment/serving/paddleocr_official_api/overview.html. Check the account's free quota and model access; no paid plan is required by this code, but account limits and availability can differ.

In `backend/.env`, update these variables (do not duplicate existing settings):

```dotenv
AI_MODE=live
CONCEPT_EXTRACTION_MODE=ai
AI_TRANSPORT=compatible
AI_PROVIDER=groq
AI_MODEL=openai/gpt-oss-20b
PDF_EXTRACTION_MODE=smart
PDF_EXTRACTION_PROVIDER=paddleocr
PADDLEOCR_MODEL=PaddleOCR-VL-1.6
PADDLEOCR_ACCESS_TOKEN=YOUR_TOKEN
```

Keep the existing Groq key and other environment settings. Do not expose tokens to the frontend or commit `.env`. Do not upload confidential or restricted material without permission to send the full document to AI Studio. The UI informs users that a hosted parser may receive the whole PDF.

Restart the backend and frontend. Upload a new PDF. Existing processing jobs retain their original provider, and already generated concepts are not automatically rewritten. `PDF_EXTRACTION_PROVIDER=groq` restores the original vision path for new jobs. Typed notes don't go to PaddleOCR.

## Testing and troubleshooting

- Run `python -m pytest -q` in the backend directory. Tests mock external HTTP and AI; they don't consume quota.
- The extraction report should show PaddleOCR pages and zero Groq vision pages. When a remote job is pending, polling is paced by the server, with pause/resume from the saved job ID. Remote jobs may continue on PaddleOCR even when the browser closes.
- 401/403: check token and model availability. 429: wait for quota reset; short retries are automatic. A failed/expired remote job can be resubmitted by explicitly pressing Resume. A transient failure fetching results retains the same job ID.
- Missing/partial page lists are rejected rather than silently shifting citations. Empty pages are flagged; saved native text remains available. Markdown image references are removed, not downloaded. Formula and table text is retained, but arbitrary diagram understanding and formula accuracy are not guaranteed. Review the original PDF.
- The app retains its current 15 MB / 80 page input limit and a bounded 600,000-character PaddleOCR output limit. The Groq text stages still use quota and may pause on 429. Caching is per lecture, not cross-user or cross-upload.
- Same-process duplicate advances are serialized, but a multi-worker production installation needs a distributed lease/idempotency mechanism. A network failure after the remote submission was accepted but before the job ID was received may require another submission. This is not a high-traffic production certification.
