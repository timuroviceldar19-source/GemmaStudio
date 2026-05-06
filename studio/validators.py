from .models import ALLOWED_STATUSES
from .generation_options import get_generation_option_choices, get_generation_option_fields
from .quality import QUALITY_STATUSES

ALLOWED_MANUAL_POSTING_STATUSES = ["not_posted", "posted_manually"]
ALLOWED_GENERATORS = ["unknown", "deterministic", "llm"]

def validate_draft(data: dict) -> list[str]:
    errors = []
    if not data.get("id"):
        errors.append("Draft ID is required.")
    if data.get("status") not in ALLOWED_STATUSES:
        errors.append(f"Invalid status: {data.get('status')}")
    if not data.get("topic"):
        errors.append("Topic is required.")
    if not data.get("content_type"):
        errors.append("Content type is required.")
    if data.get("generated_by", "unknown") not in ALLOWED_GENERATORS:
        errors.append(f"Invalid generated_by: {data.get('generated_by')}")
    generation_options = data.get("generation_options", {})
    if not isinstance(generation_options, dict):
        errors.append("generation_options must be a dictionary.")
    else:
        allowed_option_fields = set(get_generation_option_fields())
        for field in generation_options:
            if field not in allowed_option_fields:
                errors.append(f"Invalid generation option: {field}")
                continue
            allowed_values = {value for value, _label in get_generation_option_choices(field)}
            if generation_options[field] not in allowed_values:
                errors.append(f"Invalid generation option value for {field}: {generation_options[field]}")

    quality_check = data.get("quality_check", {})
    if not isinstance(quality_check, dict):
        errors.append("quality_check must be a dictionary.")
    else:
        quality_status = quality_check.get("status", "not_checked")
        if quality_status not in QUALITY_STATUSES:
            errors.append(f"Invalid quality_check status: {quality_status}")
        if not isinstance(quality_check.get("issues", []), list):
            errors.append("quality_check issues must be a list.")
        
    manual_posting = data.get("manual_posting", {})
    if not isinstance(manual_posting, dict):
        errors.append("manual_posting must be a dictionary.")
    else:
        for platform in ["instagram", "threads"]:
            plat_data = manual_posting.get(platform, {})
            status = plat_data.get("status")
            if status not in ALLOWED_MANUAL_POSTING_STATUSES:
                errors.append(f"Invalid manual_posting status for {platform}: {status}")

    return errors
