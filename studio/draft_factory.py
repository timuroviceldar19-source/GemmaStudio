import datetime
import uuid

from studio.generation_service import GenerationServiceError, generate_content_package, normalize_generator_name
from studio.models import Draft
from studio.storage import get_draft, save_draft


class DraftCreationError(Exception):
    pass


def apply_generated_content(draft, generated_content, generated_by):
    draft.telegram_text = generated_content["telegram_text"]
    draft.threads_text = generated_content["threads_text"]
    draft.instagram_caption = generated_content["instagram_caption"]
    draft.hashtags = generated_content["hashtags"]
    draft.alt_text = generated_content["alt_text"]
    draft.hook_variants = generated_content["hook_variants"]
    draft.generated_by = generated_by
    draft.updated_at = datetime.datetime.utcnow().isoformat()
    return draft


def create_draft_from_topic(topic, content_type, generator_name=None, draft_id=None):
    if not str(topic or "").strip():
        raise DraftCreationError("Topic is required.")
    if not str(content_type or "").strip():
        raise DraftCreationError("Content type is required.")

    selected_generator = normalize_generator_name(generator_name)
    try:
        generated_content = generate_content_package(topic, content_type, generator_name=selected_generator)
    except GenerationServiceError as exc:
        raise DraftCreationError(str(exc)) from exc

    draft = Draft(
        id=draft_id or f"draft_{uuid.uuid4().hex}",
        status="draft",
        content_type=content_type,
        topic=topic,
        generated_by=selected_generator,
    )
    apply_generated_content(draft, generated_content, selected_generator)
    save_draft(draft)
    return draft


def regenerate_draft_content(draft_id, generator_name=None):
    draft = get_draft(draft_id)
    if not draft:
        raise DraftCreationError("Draft not found.")

    selected_generator = normalize_generator_name(generator_name)
    try:
        generated_content = generate_content_package(
            draft.topic,
            draft.content_type,
            generator_name=selected_generator,
        )
    except GenerationServiceError as exc:
        raise DraftCreationError(str(exc)) from exc

    apply_generated_content(draft, generated_content, selected_generator)
    save_draft(draft)
    return draft
