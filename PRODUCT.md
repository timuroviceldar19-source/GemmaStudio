# Product Requirements

## One-Sentence Product

GemmaStudio helps a creator generate, review, and manually publish AI-assisted social media content without risking Meta account automation violations.

## User

Primary user: owner/operator of the RenaiSSance AI and tech content channel.

The user needs speed, consistency, and safety:

- generate strong post ideas;
- adapt one idea to multiple platforms;
- prepare captions, hooks, hashtags, alt text, and images;
- avoid direct automation against Instagram and Threads;
- keep a local record of what was prepared and posted.

## Core Problem

The old direction tried to automate the whole publishing pipeline. That creates platform risk on Meta products. The new product moves automation to content preparation and keeps Meta publication as a manual human action.

## MVP Workflow

1. User opens the local studio.
2. User chooses content type and enters a topic or source note.
3. Studio generates a content package.
4. User reviews text and image assets.
5. User edits or regenerates weak parts.
6. User approves the package.
7. Studio exposes copy, download, and open-platform actions.
8. User publishes manually.
9. User marks the package as posted manually.

## Content Package

Each package contains:

- id;
- created_at;
- status;
- content_type;
- topic;
- telegram_text;
- threads_text;
- instagram_caption;
- hashtags;
- alt_text;
- hook_variants;
- assets;
- manual_posting;
- notes.

## Statuses

- `draft` - generated but not approved;
- `approved` - user accepted the content;
- `ready` - all required copy and assets are present;
- `posted_manually` - user confirmed publication outside the app;
- `archived` - no longer active;
- `needs_revision` - content exists but needs edits.

## Acceptance Criteria For MVP

- The app can be demonstrated in under 5 minutes.
- A new draft can be created without Meta credentials.
- A draft persists after app restart.
- Copy buttons exist for each platform text.
- Download links exist for each generated asset.
- Instagram and Threads actions open official web destinations only.
- There is no code path that publishes to Instagram or Threads.
- `.env.example` contains no secrets.
- The README explains the safety boundary clearly.

## Product Guardrails

- The user must always be the publisher on Meta platforms.
- The app may prepare content but must not impersonate user behavior.
- External links are allowed; automated posting actions are not.
- Telegram automation can be considered later as a separate explicit feature, not part of Meta-safe MVP.
