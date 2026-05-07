# Architecture

## Principle

Keep platform-risky actions outside the application. GemmaStudio prepares content packages and records manual publishing state.

## Proposed Structure

```text
GemmaStudio/
  app.py
  studio/
    config.py
    models.py
    storage.py
    generator.py
    generation_service.py
    llm_provider.py
    content_validation.py
    multipart.py
    assets.py
    validators.py
    exporter.py
    draft_filters.py
    demo.py
  static/
    app.css
    app.js
  templates/
    index.html
  data/
    drafts.json
  outputs/
    images/
  tests/
    test_storage.py
    test_validators.py
  .env.example
  requirements.txt
```

## Layers

### UI Layer

Local browser interface for:

- creating drafts;
- viewing package previews;
- editing text fields;
- copying platform text;
- downloading images;
- opening official platform URLs;
- marking drafts as posted manually.

### Workflow Layer

Coordinates user actions:

- create draft;
- regenerate draft;
- approve draft;
- mark ready;
- mark posted manually;
- archive draft.

### Domain Layer

Owns the content package model and validation rules.

Rules belong here:

- no empty required text for `ready`;
- image assets must exist before download links appear;
- only known statuses are accepted;
- Meta publishing actions are not valid workflow transitions.

### Storage Layer

Local JSON storage with atomic writes.

Initial storage target:

- `data/drafts.json`

Future storage option:

- SQLite if search, analytics, or multi-user support becomes necessary.

### Generation Layer

Produces structured content package fields.

For MVP, generation can start as deterministic templates or a pluggable LLM provider. The app must remain usable without Meta credentials.

Current behavior:

- `deterministic` is the default provider and requires no network or key.
- `llm` is optional and reads configuration from environment variables or local `.env`.
- `LLM_PROVIDER` resolves OpenAI-compatible endpoint presets for OpenAI, Groq, and OpenRouter.
- `LLM_PROVIDER=custom` uses `LLM_API_URL`.
- generated packages are validated before saving drafts.
- failed generation returns an error instead of persisting empty content.

## Data Model

```json
{
  "id": "draft_20260503_193000",
  "status": "draft",
  "content_type": "ai_tool",
  "topic": "AI tool for creators",
  "telegram_text": "",
  "threads_text": "",
  "instagram_caption": "",
  "hashtags": [],
  "alt_text": "",
  "hook_variants": [],
  "assets": [
    {
      "kind": "image",
      "path": "outputs/images/example.png"
    }
  ],
  "manual_posting": {
    "instagram": {
      "status": "not_posted",
      "url": ""
    },
    "threads": {
      "status": "not_posted",
      "url": ""
    }
  },
  "notes": "",
  "manual_checklist": {
    "text_reviewed": false
  },
  "decision_log": [
    {
      "timestamp": "2026-05-07T12:00:00",
      "from_status": "draft",
      "to_status": "approved",
      "note": "Initial approval."
    }
  ],
  "created_at": "2026-05-03T19:30:00",
  "updated_at": "2026-05-03T19:30:00"
  }
  ```
## Security Boundary

Forbidden in MVP:

- Meta access tokens;
- Instagram or Threads publishing API calls;
- browser automation for posting;
- stored cookies;
- session export/import;
- hidden background posting jobs.

Allowed:

- opening official platform URLs;
- copying text to clipboard;
- downloading assets;
- recording that the user posted manually.

## Verification Strategy

Minimum checks:

- unit tests for storage and validation;
- search test proving no forbidden Meta publishing code paths exist;
- manual smoke test in browser;
- restart test proving drafts persist.
