REQUIRED_TEXT_FIELDS = [
    "telegram_text",
    "threads_text",
    "instagram_caption",
    "alt_text",
]

REQUIRED_LIST_FIELDS = [
    "hashtags",
    "hook_variants",
]


def normalize_string(value):
    return str(value or "").strip()


def normalize_string_list(value):
    if isinstance(value, str):
        items = value.replace(",", " ").split()
    elif isinstance(value, list):
        items = value
    else:
        items = []
    return [normalize_string(item) for item in items if normalize_string(item)]


def normalize_generated_package(package):
    if not isinstance(package, dict):
        raise ValueError("Generated package must be a dictionary.")

    normalized = {}
    for field in REQUIRED_TEXT_FIELDS:
        normalized[field] = normalize_string(package.get(field))

    normalized["hashtags"] = normalize_string_list(package.get("hashtags"))
    normalized["hook_variants"] = normalize_string_list(package.get("hook_variants"))
    return normalized


def validate_generated_package(package):
    normalized = normalize_generated_package(package)
    errors = []

    for field in REQUIRED_TEXT_FIELDS:
        if not normalized[field]:
            errors.append(f"{field} is required.")

    for field in REQUIRED_LIST_FIELDS:
        if not normalized[field]:
            errors.append(f"{field} must contain at least one item.")

    if errors:
        raise ValueError("Invalid generated package: " + "; ".join(errors))

    return normalized
