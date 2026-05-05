from .models import ALLOWED_STATUSES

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
