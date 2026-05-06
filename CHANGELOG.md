# Changelog

All notable changes to GemmaStudio are documented here.

## 0.5.2 - 2026-05-05

### Added

- `scripts/llm_smoke.py` for validating LLM configuration without saving drafts.
- Unit tests for successful and failed LLM smoke command behavior.
- Draft generation source tracking through `generated_by`.
- Manual content regeneration from the draft detail page.
- Prompt controls for tone, length, audience, and language.
- Matching prompt-control flags for the LLM smoke command.
- Local draft quality checks with `ok`, `needs_work`, and `not_checked` states.
- Optional content brief/angle field for LLM creation and regeneration.

### Fixed

- Added a GemmaStudio user agent to LLM requests so Groq does not reject default Python urllib traffic with Cloudflare 1010.
- Normalized generated hashtags so LLM providers can return either `ai` or `#ai` while stored drafts keep the `#tag` format.
- Hardened LLM prompts and validation against generic hype and serialized-object text fields.

## 0.5.1 - 2026-05-05

### Added

- LLM provider presets for OpenAI, Groq, and OpenRouter.
- `LLM_PROVIDER=custom` mode for custom OpenAI-compatible chat endpoints.
- Tests for provider URL resolution and preset request routing.

## 0.5.0 - 2026-05-05

### Added

- Optional env-configured LLM generation.
- Standard-library `.env` loading without overriding existing environment variables.
- LLM response parsing and generated package validation.
- Draft creation guard that prevents failed generation from saving empty drafts.
- Unit tests for config loading, content validation, LLM provider parsing, generation routing, and draft creation failure handling.

## 0.4.0 - 2026-05-05

### Added

- Demo draft seeding through the local dashboard.
- Repeatable demo package examples for AI tools, tutorials, and news.
- Unit tests for demo draft generation and idempotent seeding.
- Portfolio documentation and demo script.

### Changed

- README now presents the project as a release-ready local MVP.

## 0.3.0 - 2026-05-04

### Added

- Dashboard search by keyword.
- Dashboard filtering by status and content type.
- Summary metrics for total drafts, visible drafts, assets, and manual posting count.
- Unit tests for draft filtering and summary logic.

## 0.2.0 - 2026-05-04

### Added

- Safe local draft export as zip packages.
- Exported package files: `telegram.txt`, `threads.txt`, `instagram_caption.txt`, `hashtags.txt`, `alt_text.txt`, `hooks.txt`, and `metadata.json`.
- Asset inclusion inside exported zip packages.
- Export filename sanitization and Windows path containment hardening.
- Unit tests for export generation and path safety.

## 0.1.0 - 2026-05-03

### Added

- Local Python standard-library web server.
- Draft creation, listing, detail view, status updates, and JSON persistence.
- Deterministic content generation for AI tool, tutorial, and news content types.
- Editable package fields.
- Manual posting workflow for Instagram and Threads.
- Image asset upload, preview, download, duplicate filename handling, and deletion.
- Static CSS and JavaScript extraction.
- Initial unittest coverage for generator, storage, validators, assets, and exporter foundations.

### Security

- Bound local server to `127.0.0.1` by default.
- Escaped user content in rendered HTML.
- Replaced timestamp-based draft IDs with UUID-backed draft IDs.
- Ignored local data, generated assets, exports, logs, and `.env`.
