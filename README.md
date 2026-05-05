# GemmaStudio

GemmaStudio is a Meta-safe AI Content Studio for preparing social media publication packages locally.

GemmaStudio does not auto-post to Instagram or Threads. It generates ready-to-use content packages that a human reviews, copies, downloads, and publishes manually.

## Safety Boundaries & Non-Goals

- No Instagram or Threads auto-posting.
- No browser automation (Selenium, Playwright, etc.).
- No cookie or session storage.
- No Meta access tokens or API calls for publishing.
- No AI API calls in the current deterministic generator.
- Standard library only.

## Current Features

- **Create Drafts**: Generate deterministic content packages based on topic and type.
- **Edit Content**: Manually refine generated Telegram posts, Threads posts, and Instagram captions.
- **Asset Management**: Attach, preview, download, and delete image assets for each draft.
- **Collision Protection**: Automatic unique filename generation for uploaded assets.
- **Manual Posting Workflow**: Integrated links to platforms and a "Mark Posted" status tracker.
- **Copy to Clipboard**: Quick copy buttons for all generated texts and hook variants.
- **Local History**: All data and assets are stored locally in the workspace.
- **Search & Filters**: Filter drafts by status, content type, and keyword from the dashboard.
- **Local Export**: Generate a safe zip package for each draft with copy, metadata, and attached assets.
- **Demo Drafts**: Seed repeatable local sample drafts for quick portfolio walkthroughs.
- **Unit Tests**: Core logic covered by standard-library `unittest` suite.

## Getting Started

### Run the App

```powershell
python app.py
```
Access the studio at: `http://127.0.0.1:8765`

### Run Tests

```powershell
python -m unittest discover
```

## Demo Flow

1. Start the app with `python app.py`.
2. Open `http://127.0.0.1:8765`.
3. Click **Load Demo Drafts** to create three local sample drafts.
4. Open a demo draft, copy platform text, mark Instagram or Threads as posted manually, and generate an export package.
5. Download the zip to review `telegram.txt`, `threads.txt`, `instagram_caption.txt`, `hashtags.txt`, `alt_text.txt`, `hooks.txt`, and `metadata.json`.

## Security

GemmaStudio prioritizes platform safety. It is designed as a local preparation tool to avoid account flags associated with automated behavior.
