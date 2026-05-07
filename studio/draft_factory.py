import datetime
import uuid

from studio.generation_options import normalize_generation_options
from studio.generation_service import GenerationServiceError, generate_content_package, normalize_generator_name
from studio.models import Draft
from studio.quality import reset_quality_check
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
    reset_quality_check(draft)
    draft.updated_at = datetime.datetime.utcnow().isoformat()
    return draft


def create_draft_from_topic(
    topic,
    content_type,
    generator_name=None,
    generation_options=None,
    content_brief=None,
    draft_id=None,
):
    if not str(topic or "").strip():
        raise DraftCreationError("Topic is required.")
    if not str(content_type or "").strip():
        raise DraftCreationError("Content type is required.")

    selected_generator = normalize_generator_name(generator_name)
    normalized_options = normalize_generation_options(generation_options)
    normalized_brief = str(content_brief or "").strip()
    try:
        generated_content = generate_content_package(
            topic,
            content_type,
            generator_name=selected_generator,
            generation_options=normalized_options,
            content_brief=normalized_brief,
        )
    except GenerationServiceError as exc:
        raise DraftCreationError(str(exc)) from exc

    draft = Draft(
        id=draft_id or f"draft_{uuid.uuid4().hex}",
        status="draft",
        content_type=content_type,
        topic=topic,
        content_brief=normalized_brief,
        generated_by=selected_generator,
        generation_options=normalized_options,
    )
    apply_generated_content(draft, generated_content, selected_generator)
    
    from studio.config import get_config_value
    if get_config_value("TOGETHER_API_KEY"):
        from studio.image_generator import generate_image_with_together
        import studio.assets as assets
        import os
        try:
            image_prompt = draft.hook_variants[0] if draft.hook_variants else draft.topic
            image_bytes = generate_image_with_together(image_prompt)
            outputs_dir = assets.get_draft_images_dir(draft.id)
            if outputs_dir:
                os.makedirs(outputs_dir, exist_ok=True)
                sanitized_prompt = assets.sanitize_filename(image_prompt[:30].replace(' ', '_'))
                if not sanitized_prompt:
                    sanitized_prompt = "generated"
                base_filename = f"flux_{sanitized_prompt}.png"
                final_filename, filepath = assets.generate_unique_filename(outputs_dir, base_filename)
                
                with open(filepath, 'wb') as f:
                    f.write(image_bytes)
                        
                rel_path = f"outputs/images/{draft.id}/{final_filename}"
                if not getattr(draft, 'assets', None):
                    draft.assets = []
                    
                draft.assets.append({
                    "kind": "image",
                    "path": rel_path,
                    "filename": final_filename
                })
                draft.updated_at = datetime.datetime.utcnow().isoformat()
        except Exception:
            # Silently fail auto-generation so we don't break draft creation
            pass
            
    save_draft(draft)
    return draft


def regenerate_draft_content(draft_id, generator_name=None, generation_options=None, content_brief=None):
    draft = get_draft(draft_id)
    if not draft:
        raise DraftCreationError("Draft not found.")

    selected_generator = normalize_generator_name(generator_name)
    normalized_options = normalize_generation_options(generation_options or getattr(draft, "generation_options", {}))
    if content_brief is None:
        normalized_brief = getattr(draft, "content_brief", "")
    else:
        normalized_brief = str(content_brief or "").strip()
    try:
        generated_content = generate_content_package(
            draft.topic,
            draft.content_type,
            generator_name=selected_generator,
            generation_options=normalized_options,
            content_brief=normalized_brief,
        )
    except GenerationServiceError as exc:
        raise DraftCreationError(str(exc)) from exc

    draft.generation_options = normalized_options
    draft.content_brief = normalized_brief
    apply_generated_content(draft, generated_content, selected_generator)
    save_draft(draft)
    return draft
