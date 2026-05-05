from datetime import datetime

from studio.generator import generate_package
from studio.generation_options import DEFAULT_GENERATION_OPTIONS
from studio.models import Draft
from studio.storage import get_all_drafts, save_draft


DEMO_DRAFT_SPECS = [
    {
        "id": "demo_ai_tool",
        "status": "draft",
        "content_type": "ai_tool",
        "topic": "AI Reels Script Assistant",
    },
    {
        "id": "demo_tutorial",
        "status": "approved",
        "content_type": "tutorial",
        "topic": "Manual Instagram Posting Checklist",
    },
    {
        "id": "demo_news",
        "status": "ready",
        "content_type": "news",
        "topic": "Meta Policy Update For Creators",
    },
]


def build_demo_draft(spec):
    generated = generate_package(spec["topic"], spec["content_type"])
    timestamp = datetime.utcnow().isoformat()
    return Draft(
        id=spec["id"],
        status=spec["status"],
        content_type=spec["content_type"],
        topic=spec["topic"],
        generated_by="deterministic",
        generation_options=dict(DEFAULT_GENERATION_OPTIONS),
        telegram_text=generated["telegram_text"],
        threads_text=generated["threads_text"],
        instagram_caption=generated["instagram_caption"],
        hashtags=generated["hashtags"],
        alt_text=generated["alt_text"],
        hook_variants=generated["hook_variants"],
        created_at=timestamp,
        updated_at=timestamp,
    )


def build_demo_drafts():
    return [build_demo_draft(spec) for spec in DEMO_DRAFT_SPECS]


def seed_demo_drafts():
    existing_ids = {draft.id for draft in get_all_drafts()}
    created_ids = []
    for draft in build_demo_drafts():
        if draft.id in existing_ids:
            continue
        save_draft(draft)
        created_ids.append(draft.id)
    return created_ids
