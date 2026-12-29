# AI Notes Digitizer — Backend Guidelines

## 1. Tech Stack

- Flask or FastAPI (Python) for the REST API.
- SQLite for the MVP database, with a clear upgrade path to PostgreSQL.
- OpenCV for image preprocessing.
- Tesseract (printed text) or TrOCR (handwriting) for OCR.
- An LLM API (e.g., Anthropic or OpenAI) for structuring, classification, flashcard generation, and simplification.
- The Notion SDK as an optional export module.

## 2. Project Structure

```
/backend
  /api            (route handlers: scan.py, notes.py, export.py, profile.py)
  /services       (ocr_service.py, llm_service.py, notion_service.py)
  /models         (db models / schema definitions)
  /prompts        (versioned LLM prompt templates as separate files)
  /utils          (image preprocessing helpers)
  app.py
  config.py
  requirements.txt
```

## 3. API Design Conventions

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | /scan | Accept an image, run OCR, return raw text |
| POST | /structure | Take raw text, return structured JSON (outline/flowchart/flashcards/category) |
| POST | /simplify | Take outline text plus reading level, return a simplified version |
| GET | /notes | List all saved notes |
| GET | /notes/{id} | Retrieve one note’s full structured content |
| POST | /notes/{id}/export-notion | Push a note’s content to Notion |
| GET/POST | /profile | Get or set the user’s role and reading\_level |

- Use a consistent JSON response shape: `{ "data": ..., "error": null }` on success, `{ "data": null, "error": "message" }` on failure.
- Version API routes under `/api/v1/` to make future breaking changes easier.

## 4. Database Schema (MVP)

```
notes: id, image_path, raw_text, structured_json, category, created_at
profile: id, role, reading_level
flashcards: id, note_id, question, answer
```

## 5. Error Handling

- Wrap all OCR and LLM calls in try/except blocks; return a clear error message rather than a raw stack trace.
- If the LLM response isn’t valid JSON, retry once with a stricter “return only JSON” instruction before failing.
- Log failures (image path, error type, timestamp) to a simple log file for debugging during development.

## 6. LLM Prompt Management

- Keep prompts as separate template files under `/prompts`, not hardcoded inline in route handlers; this makes it easy to iterate on wording without touching logic code.
- Version prompts (e.g., `structure_v1.txt`) so you can compare output quality across iterations.
- Always instruct the LLM to return strict JSON matching a documented schema, and validate the response against that schema before saving it.

## 7. Security Considerations

- Keep all API keys (LLM, Notion) in environment variables, never committed to source control.
- Rate-limit the `/scan` and `/structure` endpoints to avoid runaway API costs during testing.
- If real student data is ever used, avoid storing names or identifying information in plaintext; treat this as a prototype, not production-ready for sensitive data, until a privacy review is done.

## 8. Testing Guidelines

- Unit test the image preprocessing functions with a few sample images (clear, skewed, low-light).
- Unit test JSON-schema validation of LLM responses using mocked LLM output.
- Manually test the full pipeline end-to-end with at least three real handwritten note samples before considering it “working.”

## 9. Deployment Notes

- For a mini-project demo, running Flask locally (or on the Pi itself), reachable over Wi-Fi, is sufficient.
- If deploying further, containerize with Docker and keep the OCR/LLM services as separate, swappable modules.
