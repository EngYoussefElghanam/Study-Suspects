## 1. Master REST API Contract

This contract locks all 8 endpoints across Student 2's Workspace and Student 1's Investigation Arena. It enforces the security rule that `hidden_answer_key` and `flawed_suspect` are never sent to the client until after grading submission.

```markdown
# Study Suspects — Locked API Contract (v1.0)

Base URL (Local): `http://localhost:8000`
Auth Header: `Authorization: Bearer <supabase_jwt_token>`

---

## PART A: Workspace & Document Pipeline (Student 2)

### 1. Upload Lecture PDF or Notes
`POST /api/documents/upload`
Content-Type: `multipart/form-data` (`file`: PDF file OR `raw_text`: string, `title`: string)

**Response `201 Created`**
```json
{
  "document_id": "doc_9f8e7d6c",
  "title": "Lecture 4: Transport Layer & TCP",
  "status": "ready",
  "page_count": 12,
  "concepts_extracted": 5
}

```

*Error `422 Unprocessable Entity` (if scanned/image PDF with < 50 chars/page):*

```json
{
  "error_code": "SCANNED_PDF_UNSUPPORTED",
  "message": "Extracted character count per page is < 50. Scanned documents are outside scope."
}

```

### 2. Fetch Concept Map & Chapter Progress

`GET /api/documents/{document_id}/concepts`

**Response `200 OK**`

```json
{
  "document_id": "doc_9f8e7d6c",
  "title": "Lecture 4: Transport Layer & TCP",
  "concepts": [
    {
      "concept_id": "con_101",
      "title": "TCP 3-Way Handshake",
      "summary": "Connection establishment using SYN, SYN-ACK, and ACK packets.",
      "source_passage_ids": ["pas_401", "pas_402"],
      "page_numbers": [4, 5],
      "is_approved": true,
      "status": "not_started",
      "active_round_id": null
    }
  ]
}

```

### 3. Edit or Approve a Concept

`PUT /api/concepts/{concept_id}`

**Request**

```json
{
  "title": "TCP 3-Way Handshake & Sequence Numbers",
  "summary": "Connection establishment using SYN, SYN-ACK, and ACK packets.",
  "is_approved": true
}

```

**Response `200 OK**`

```json
{
  "concept_id": "con_101",
  "title": "TCP 3-Way Handshake & Sequence Numbers",
  "summary": "Connection establishment using SYN, SYN-ACK, and ACK packets.",
  "is_approved": true,
  "status": "not_started"
}

```

---

## PART B: Investigation Arena (Student 1 + Student 2 + Student 3)

### 4. Start or Resume Investigation Round

`POST /api/rounds/start`

**Request**

```json
{
  "concept_id": "con_101"
}

```

**Response `200 OK**` *(Redirects Student 2's Workspace to `/investigate/{round_id}`)*

```json
{
  "round_id": "rnd_550e8400"
}

```

### 5. Load Investigation Round State

`GET /api/rounds/{round_id}`
*(Student 2 serves -> Student 1 renders. Never includes `hidden_answer_key` or `flawed_suspect` prior to submission)*

**Response `200 OK**`

```json
{
  "round_id": "rnd_550e8400",
  "concept_id": "con_101",
  "concept_title": "TCP 3-Way Handshake",
  "state": "questioning",
  "questions_remaining": 3,
  "suspect_a": {
    "id": "A",
    "name": "Omar",
    "initial_claim": "When the server replies with SYN-ACK, its Acknowledgment number equals the client's initial Sequence number plus 1.",
    "cited_pages": [4]
  },
  "suspect_b": {
    "id": "B",
    "name": "Sara",
    "initial_claim": "The server's SYN-ACK packet echoes the exact client Sequence number in the Acknowledgment field without adding 1 because no data payload was sent.",
    "cited_pages": [4, 5]
  },
  "source_passages": [
    {
      "passage_id": "pas_401",
      "page": 4,
      "text": "In step 2 (SYN-ACK), the server allocates buffers and variables, and sends a connection-granted segment where acknowledgement_field = client_isn + 1."
    },
    {
      "passage_id": "pas_402",
      "page": 5,
      "text": "Even though a SYN segment carries no application data, it consumes one sequence number in the TCP byte-stream space."
    }
  ],
  "application_question": "Suppose a client sends a SYN packet with initial sequence number (ISN) = 100 and the server has its own ISN = 500. What exact SEQ and ACK values must appear in the server's SYN-ACK packet?",
  "dialogue_history": [],
  "submission_result": null
}

```

### 6. Interrogate Suspects (Max 3 Questions)

`POST /api/rounds/{round_id}/ask`
*(Student 1 sends -> Student 2 enforces `< 3` cap -> Student 3 generates replies)*

**Request**

```json
{
  "question": "Does a SYN control flag consume a sequence number even when the payload is empty?"
}

```

**Response `200 OK**`

```json
{
  "turn_number": 1,
  "questions_remaining": 2,
  "question": "Does a SYN control flag consume a sequence number even when the payload is empty?",
  "suspect_a_reply": "Yes, Page 5 explicitly notes that the SYN flag consumes one sequence number, which is why the receiver increments ACK by 1.",
  "suspect_b_reply": "No, sequence numbers only track actual data bytes. As long as payload length is zero, the sequence counter stays at client_isn.",
  "cited_pages": [4, 5]
}

```

*Error `400 Bad Request` (if `questions_asked_count >= 3`):*

```json
{
  "error_code": "QUESTION_CAP_REACHED",
  "message": "Maximum of 3 questions reached for this round. Proceed to diagnosis."
}

```

### 7. Submit Diagnosis & Application Answer

`POST /api/rounds/{round_id}/submit`
*(Student 1 sends -> Student 2 routes -> Student 3 grades & reveals answer key)*

**Request**

```json
{
  "accused_suspect": "B",
  "explanation": "Sara is wrong because Page 4 and Page 5 state that a SYN packet consumes one sequence number, so the server must reply with ACK = client_isn + 1.",
  "application_answer": "The server's SYN-ACK will have SEQ = 500 and ACK = 101."
}

```

**Response `200 OK**`

```json
{
  "concept_completed": true,
  "application_passed": true,
  "correct_suspect": "B",
  "explanation_score": 2,
  "answer_key": "Sara (Suspect B) confused zero-byte data payloads with SYN control consumption. Page 4 and Page 5 specify that SYN consumes 1 sequence number, requiring ACK = client_isn + 1.",
  "explanation_feedback": "Spot on! You identified Sara's flaw and referenced Page 4 and Page 5 regarding SYN sequence consumption.",
  "application_feedback": "Correct! You set the server's SEQ to its own ISN (500) and incremented the client's ISN by 1 for ACK (101).",
  "source_citations": [4, 5]
}

```

### 8. Dispute Grading Feedback

`POST /api/rounds/{round_id}/dispute`

**Request**

```json
{
  "reason": "MY_EXPLANATION_WAS_ACCURATE",
  "comment": "I cited Page 4 directly and explained the +1 increment."
}

```

**Response `200 OK**`

```json
{
  "round_id": "rnd_550e8400",
  "disputed_flag": true
}

```
