import uuid

from studio.generation_service import GenerationServiceError, generate_content_package
from studio.models import Draft
from studio.storage import save_draft


class DraftCreationError(Exception):
    pass


def create_draft_from_topic(topic, content_type, generator_name=None, draft_id=None):
    if not str(topic or "").strip():
        raise DraftCreationError("Topic is required.")
    if not str(content_type or "").strip():
        raise DraftCreationError("Content type is required.")

    try:
        generated_content = generate_content_package(topic, content_type, generator_name=generator_name)
    except GenerationServiceError as exc:
        raise DraftCreationError(str(exc)) from exc

    draft = Draft(
        id=draft_id or f"draft_{uuid.uuid4().hex}",
        status="draft",
        content_type=content_type,
        topic=topic,
        telegram_text=generated_content["telegram_text"],
        threads_text=generated_content["threads_text"],
        instagram_caption=generated_content["instagram_caption"],
        hashtags=generated_content["hashtags"],
        alt_text=generated_content["alt_text"],
        hook_variants=generated_content["hook_variants"],
    )
    save_draft(draft)
    return draft
