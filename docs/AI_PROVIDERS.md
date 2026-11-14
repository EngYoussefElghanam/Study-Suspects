# Provider-independent AI design

**Goal:** switch language models without rewriting prompts, grading logic, source validation, API routes, or the frontend.

## Architecture and contract

```text
FastAPI /api/rounds/…
  → app/ai/interface.py          educational operations (concepts, setup, dialogue, grading)
  → app/ai/providers.py          selected model transport
  → compatible HTTP or LiteLLM  any configured model endpoint
  → Pydantic model_validate_json independent of the chosen provider
  → app/ai/validation.py         source IDs, cited pages, verbatim quotes
  → SQLAlchemy + REST DTOs       private key is hidden until submission
```

`StructuredProvider.generate(schema, system_prompt, user_prompt)` is the only transport contract. `get_provider()` selects the adapter on each request and does not initialize any model during app startup. There is no provider-specific Pydantic schema.

The four educational functions are `extract_concepts`, `generate_investigation_round`, `generate_suspect_replies`, and `grade_submission`. Student 3 can change the prompts or generation approach without touching the provider adapter or public API.

## Standard OpenAI-compatible HTTP transport (default)

Set `AI_TRANSPORT=compatible`. The backend uses `httpx` to send `POST /chat/completions` and validates the returned JSON locally. This does **not require OpenAI's SDK**.

| AI_PROVIDER | AI_MODEL | Credential variable (or `AI_API_KEY`) |
|---|---|---|
| `openai` | ID from OpenAI's current model list | `OPENAI_API_KEY` |
| `groq` | ID available in your Groq account | `GROQ_API_KEY` |
| `openrouter` | `provider/model` ID listed by OpenRouter | `OPENROUTER_API_KEY` |
| `together` | ID offered by Together | `TOGETHER_API_KEY` |
| `deepseek` | ID offered by DeepSeek | `DEEPSEEK_API_KEY` |
| `mistral` | ID offered by Mistral | `MISTRAL_API_KEY` |
| `gemini` | Gemini ID supported by Google's OpenAI-compatible API | `GEMINI_API_KEY` |
| `ollama` | local model tag, e.g. `llama3.1:8b` if installed | No key required |
| `custom` | model ID of your compatible endpoint | `AI_API_KEY`; must specify `AI_BASE_URL` |

**Examples:**

```dotenv
AI_MODE=live
CONCEPT_EXTRACTION_MODE=manual
AI_TRANSPORT=compatible
AI_PROVIDER=groq
AI_MODEL=YOUR_ACTUAL_GROQ_MODEL_ID
GROQ_API_KEY=YOUR_SECRET
```

Switch to another provider by editing the `.env` file, e.g.:

```dotenv
AI_PROVIDER=openrouter
AI_MODEL=YOUR_OPENROUTER_MODEL_ID
OPENROUTER_API_KEY=YOUR_SECRET
```

For an OpenAI-compatible self-hosted model or proxy:

```dotenv
AI_PROVIDER=custom
AI_BASE_URL=http://localhost:1234/v1
AI_MODEL=YOUR_LOCAL_MODEL_ID
AI_API_KEY=not-required-by-your-local-server
```

All model names are deployment-specific. Inspect the provider dashboard before setting `AI_MODEL`. Restart the backend after editing `.env`.

## Optional LiteLLM transport (native providers)

Use this when the selected provider doesn't offer an OpenAI-compatible Chat Completions endpoint or when you prefer LiteLLM's normalizations:

```bash
# in backend/ with venv activated
python -m pip install -e '.[dev,ai-extra]'    # macOS
# on Windows PowerShell: python -m pip install -e ".[dev,ai-extra]"
```

Then set:

```dotenv
AI_MODE=live
AI_TRANSPORT=litellm
AI_PROVIDER=anthropic
AI_MODEL=YOUR_ANTHROPIC_MODEL_ID
ANTHROPIC_API_KEY=YOUR_SECRET
```

LiteLLM supports many additional providers including Anthropic, Vertex AI, Bedrock, Azure and more. See the [official LiteLLM Python SDK documentation](https://docs.litellm.ai/docs/python_sdk) for supported model IDs and credentials. `AI_API_KEY` and `AI_BASE_URL` can override the default transport arguments if applicable.

## Accuracy, privacy, and failure behavior

- The system supplies a JSON Schema in the prompt, then **locally validates** the returned JSON using Pydantic. Compatible HTTP does not depend on a provider's particular JSON-mode API.
- Some small or reasoning models don't reliably return JSON. Such calls return a `422 INVALID_AI_RESPONSE`; switch to a more appropriate model rather than silently skipping validation.
- Concept/round generation validates passage IDs, source pages and exact quoted text. Dialogue/grading validates cited pages. These checks are **necessary, not sufficient**, for semantic correctness.
- Grading's objective suspect identity is corrected on the server based on the private case, rather than trusting a model's Boolean field.
- A failing provider returns an API error rather than simulated AI content. On failure, question transactions roll back (no extra question charged).
- Uploaded lecture content and student answers are sent to the selected external AI provider in `AI_MODE=live`. Obtain consent where required, choose a trustworthy provider, and never include private API keys in browser env files or git.
- API rate limits, timeouts, JSON adherence, context limits, and billing vary between providers. Provider independence of **code** does not guarantee identical output quality or free access.

## Planned improvement (not included in this milestone)

The PDF parser still uses PyMuPDF. Advanced structure-aware multimodal parsing (MinerU, Mistral OCR or similar) is deliberately left for a separately tested next milestone; this AI provider abstraction only covers generation, dialogue and grading, not PDF ingestion.
