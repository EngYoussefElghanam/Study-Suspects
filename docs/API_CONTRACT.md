# Study Suspects API Contract — v1.1 (19 Oct 2026)

**Status:** frozen for Milestone 1. Changing fields requires a documented cross-team pull request (not private edits). Base URL `http://localhost:8000`, prefix `/api`; every real endpoint requires `Authorization: Bearer <Supabase user access token>`. Every document/concept/round operation must enforce the authenticated user's ownership. **All normal error bodies:** `{ "error_code": "ENUM_STRING", "message": "Human-readable error" }` and appropriate status (401, 403/404, 409, 422, 429, 500, 503). Backend 501 stubs are temporary.

## Workspace APIs (Student 2)

| Method | Endpoint | Request | Successful response |
|---|---|---|---|
| POST | `/api/documents/upload` | `multipart/form-data`: `file` PDF OR `raw_text`, plus `title` | `201`: `UploadDocumentResponse` (`document_id`, `title`, `status`, `page_count`, `concepts_extracted`) |
| GET | `/api/documents/{id}/concepts` | None | `DocumentConceptsResponse` |
| PUT | `/api/concepts/{id}` | `UpdateConceptRequest` | `ConceptItem` (or documented subset) |
| POST | `/api/rounds/start` | `{ "concept_id": "con_101" }` | `{ "round_id": "rnd_..." }` |

**Notes:** Document statuses: `uploaded`, `processing`, `ready`, `failed`. A document with insufficient selectable text overall fails with `NO_USABLE_TEXT`; a sparse cover page should not fail the entire document. Milestone 1 can return fixture-derived concepts for a known sample file; arbitrary AI generation is a Milestone 2 feature, so indicate pending/fixture status to the user. A document processing status endpoint may be added in a separate, jointly approved contract amendment.

**Example GET concepts:**
```json
{
  "document_id": "doc_9f8e7d6c", "title": "Lecture 4: TCP", "concepts": [
    {"concept_id":"con_101", "title":"TCP Handshake", "summary":"SYN/SYN-ACK/ACK", "source_passage_ids":["pas_401"], "page_numbers":[4], "is_approved":true, "status":"not_started", "active_round_id":null}
  ]
}
```

## Arena APIs (Students 1/2/3)

| Method | Endpoint | Request | Response |
|---|---|---|---|
| GET | `/api/rounds/{id}` | None | `InvestigationRoundResponse` |
| POST | `/api/rounds/{id}/ask` | `{ "question":"..." }` | `AskQuestionResponse` |
| POST | `/api/rounds/{id}/submit` | `SubmitRoundRequest` | `SubmitRoundResponse` |
| POST | `/api/rounds/{id}/dispute` | `DisputeFeedbackRequest` | `{ "round_id":"rnd_...", "disputed_flag":true }` |

**Example round before submission:**
```json
{
  "round_id":"rnd_550e8400", "concept_id":"con_101", "concept_title":"TCP Handshake",
  "state":"questioning", "questions_remaining":3,
  "suspect_a":{"id":"A", "name":"Omar", "initial_claim":"...", "cited_pages":[4]},
  "suspect_b":{"id":"B", "name":"Sara", "initial_claim":"...", "cited_pages":[4]},
  "source_passages":[{"passage_id":"pas_401", "page":4, "text":"Source paragraph..."}],
  "application_question":"What should the server ACK?", "dialogue_history":[], "submission_result":null
}
```

**Example ask:**
```text
// request
{"question":"Does a SYN consume sequence number space?"}
// 200 response
{"turn_number":1,"questions_remaining":2,"question":"Does a SYN consume sequence number space?","suspect_a_reply":"...","suspect_b_reply":"...","cited_pages":[4]}
```

**Example submit:**
```text
// request
{"accused_suspect":"B", "explanation":"...", "application_answer":"..."}
// 200 response after grading
{"concept_completed":true,"application_passed":true,"correct_suspect":"B","explanation_score":2,"answer_key":"...","explanation_feedback":"...","application_feedback":"...","source_citations":[4]}
```

**Example dispute:**
```json
{"reason":"CITATION_OR_PAGE_MISMATCH", "comment":"Page is wrong"}
```

Allowed dispute reasons: `MY_EXPLANATION_WAS_ACCURATE`, `MY_APPLICATION_ANSWER_WAS_CORRECT`, `CITATION_OR_PAGE_MISMATCH`, `AMBIGUOUS_SUSPECT_STATEMENT`.

### Non-negotiable security & transaction rules

1. `GET /rounds/{id}` and `/ask` **never** send `flawed_suspect`, `misconception_logic`, `hidden_answer_key`, any rubric with the correct response, or teacher-only notes. `submission_result` is non-null **only after server-side submission has been saved**.
2. The backend must derive `user_id` from a verified user JWT, not a user-supplied body or header. Supabase service role secret and OpenAI API key stay server-side.
3. **Three questions total** enforced by an atomic DB transaction/lock with safe retries and idempotency strategy, not only frontend state.
4. Grade submissions once (idempotent), save both explanation and application result, and expose correct answer only to the round owner after submission.
5. Citations are checked for valid `passage_id` and page number against passages belonging to the uploaded document. The API retains original `cited_pages` fields; any new passage IDs in dialogue responses require an approved extension.
6. Scanned PDFs and complex diagrams are outside first release. Reject genuinely unusable documents, not every sparse individual page.
7. Enforce max upload size and type, prompt-injection boundaries, PII-safe logging, and LLM timeouts/cost limits.

### Type alignment

- Frontend: `frontend/src/types/contracts.ts`
- AI internals: `backend/app/ai/schemas.py` (not identical to public REST DTOs)
- Student 2 defines backend REST request/response Pydantic models matching this document; schema tests check their serialized JSON against TypeScript expectations.
- This contract is a starting specification, not a generated OpenAPI promise. Student 2 must compare implemented FastAPI OpenAPI schema before Gate 2.
