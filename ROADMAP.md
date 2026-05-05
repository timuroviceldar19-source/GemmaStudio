# Roadmap

## Completed

### Milestone 0 - Product Contract

- Product promise.
- Safety boundary.
- MVP acceptance criteria.
- Architecture notes.

### Milestone 1 - Local Draft Studio

- Local web UI.
- Draft creation.
- Local JSON persistence.
- Draft list and detail views.
- Status updates.

### Milestone 2 - Manual Publishing Package UX

- Copy buttons for platform text.
- Official Instagram and Threads links.
- Manual posted status tracking.
- No Meta publishing API calls.

### Milestone 3 - Deterministic Generation And Editing

- Structured deterministic generator.
- Content types for AI tools, tutorials, and news.
- Hook variants.
- Hashtags.
- Alt text.
- Editable generated fields.

### Milestone 4 - Asset Management

- Local image upload.
- Preview and download.
- Duplicate filename handling.
- Asset deletion.
- Path containment checks.

### Milestone 5 - Refactor And Tests

- Rendering helpers.
- Asset helpers.
- Core unittest suite.

### Milestone 6 - Git And Project Hygiene

- Git repository initialized.
- Local state ignored.
- Standard-library requirements documented.

### Milestone 7 - Dashboard UI

- Static CSS and JavaScript.
- Compact draft cards.
- Status badges.
- Status filters.

### Milestone 8 - Safe Local Export

- Per-draft zip export.
- Metadata export.
- Asset inclusion.
- Windows path handling hardening.

### Milestone 9 - Demo Readiness

- Dashboard search.
- Content type filters.
- Summary metrics.
- Idempotent demo draft seeding.

### Milestone 10 - Release Polish

- Changelog.
- Demo script.
- Portfolio case study.
- Release-ready README.

### Milestone 11 - Optional LLM Generation

- Env-configured LLM provider.
- Deterministic generator remains the default.
- Generated package validation before saving.
- Failure handling that avoids empty drafts.

## Next

### Milestone 12 - Review Notes And Quality Checklist

- Add per-draft notes.
- Add content quality checklist fields.
- Track revision decisions without platform integrations.

### Milestone 13 - Local Insights

- Add simple local analytics by content type, status, and posting state.
- Keep data local.
- Avoid any Meta scraping or automated metrics collection.

### Milestone 14 - Python 3.13 Compatibility

- Replace deprecated `cgi.FieldStorage`.
- Keep standard-library-only behavior if practical.
- Add multipart parser tests.

## Long-Term Options

- SQLite storage if local draft history grows large.
- Optional LLM provider abstraction for generation quality.
- Screenshot or GIF assets for the README.
- Export bundle variants for client handoff.
