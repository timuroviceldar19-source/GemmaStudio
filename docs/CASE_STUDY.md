# GemmaStudio Case Study

## Summary

GemmaStudio is a local content preparation studio for creators who need repeatable social media packages but do not want the platform risk of automating Instagram or Threads.

The project reframes the original problem from "autopost everything" to "prepare everything safely, then let the user publish manually."

## Problem

The initial direction involved automated posting across platforms. That is high-risk for Meta products because automated publishing, browser automation, cookies, and fake user behavior can trigger account restrictions.

The product needed to preserve speed and consistency while removing the riskiest platform interactions.

## Constraints

- No Instagram or Threads auto-posting.
- No Meta publishing API calls.
- No browser automation for posting.
- No stored cookies or sessions.
- No hardcoded secrets.
- Local-first MVP.
- Python standard library only.

## Solution

GemmaStudio automates the low-risk part of the workflow:

- generate draft packages;
- edit and review copy;
- manage local image assets;
- copy platform text;
- open official platform URLs;
- record manual posting status;
- export a local package zip.

The user remains responsible for actual publication on Meta platforms.

## Architecture

The application is intentionally small and layered:

- `app.py` handles local HTTP routing.
- `studio/models.py` defines the draft package model.
- `studio/storage.py` owns atomic JSON persistence.
- `studio/generator.py` creates deterministic content packages.
- `studio/rendering.py` renders the local UI.
- `studio/assets.py` controls image asset paths and filenames.
- `studio/exporter.py` creates safe zip exports.
- `studio/draft_filters.py` provides search and dashboard summaries.
- `studio/demo.py` seeds repeatable demo drafts.

This keeps risky platform behavior out of the domain model and makes safety review straightforward.

## Safety Decisions

The strongest product decision is what GemmaStudio refuses to do.

It does not publish to Instagram or Threads. It does not automate a browser. It does not store cookies. It does not require Meta credentials. External platform links are plain official URLs, and the user manually publishes.

Path handling also became a release focus:

- static file serving uses containment checks;
- image assets are constrained to `outputs/images`;
- exports are constrained to `exports`;
- export filenames are sanitized for Windows edge cases;
- generated zip entries are kept flat and predictable.

## Verification

Current verification includes:

```powershell
python -m compileall .
python -m unittest discover
```

The test suite covers:

- draft validation;
- deterministic generation;
- local storage;
- asset filename and path handling;
- zip export behavior;
- dashboard filters and summaries;
- demo draft seeding.

Additional manual smoke checks cover:

- local server binding to `127.0.0.1`;
- creating and editing drafts;
- marking manual posting status;
- exporting and downloading zip packages;
- path traversal rejection for static, asset, and export routes.

## Result

GemmaStudio is now a portfolio-ready local MVP with a clear safety story:

> It automates content preparation, not platform behavior.

That makes the project more credible than a fragile social autoposter and easier to defend in code review, interviews, or client discussions.

## Next Improvements

- Add visual screenshots or a short GIF to the README.
- Add revision notes and content quality checklist fields.
- Add local analytics for content type, hook variant, and manual posting status.
- Replace deprecated `cgi.FieldStorage` before Python 3.13 support is required.
- Consider SQLite if local search and history grow beyond simple JSON.
