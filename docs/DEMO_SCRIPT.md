# GemmaStudio Demo Script

This script is designed for a 3 to 5 minute portfolio walkthrough.

## Setup

Run:

```powershell
python app.py
```

Open:

```text
http://127.0.0.1:8765
```

## Talk Track

### 1. Product Position

GemmaStudio is a local content preparation studio for creators who want AI-assisted social media packages without risking Meta account automation issues.

The key design decision is that the app never posts to Instagram or Threads. It prepares copy, assets, metadata, and export files. The user remains the publisher.

### 2. Safety Boundary

Show the README safety section.

Mention:

- No Meta tokens.
- No publishing API calls.
- No Selenium or Playwright posting automation.
- No cookies or session storage.
- The app runs locally on `127.0.0.1`.

### 3. Load Demo Drafts

Click **Load Demo Drafts**.

Search for:

```text
demo
```

Point out:

- Three repeatable sample drafts.
- Status badges.
- Content type badges.
- Dashboard summary metrics.

### 4. Open A Draft

Open:

```text
AI Reels Script Assistant
```

Show:

- Editable Telegram text.
- Editable Threads text.
- Editable Instagram caption.
- Hashtags.
- Alt text.
- Hook variants.

### 5. Manual Publishing Flow

Click a copy button.

Open Instagram or Threads using the external link.

Explain that this is intentionally manual. The application does not impersonate user behavior or submit posts.

Mark one platform as posted manually.

### 6. Export Package

Click **Generate Export Package**.

Download the zip and show that it contains:

- `telegram.txt`
- `threads.txt`
- `instagram_caption.txt`
- `hashtags.txt`
- `alt_text.txt`
- `hooks.txt`
- `metadata.json`

### 7. Engineering Notes

Mention:

- Python standard library only.
- Atomic local JSON writes.
- Path containment checks for assets, static files, and exports.
- Unit tests through `python -m unittest discover`.

## Closing Summary

GemmaStudio turns a risky autoposting idea into a safer creator workflow: automate preparation, keep publication human-controlled, and preserve a local audit trail.
