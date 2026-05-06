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


def normalize_hashtag(value):
    tag = normalize_string(value).strip(".,;:!?\"'")
    if tag.startswith("#"):
        tag = tag[1:]
    tag = "".join(character for character in tag if character.isalnum() or character == "_")
    if not tag:
        return ""
    return "#" + tag


def normalize_hashtag_list(value):
    return [tag for tag in (normalize_hashtag(item) for item in normalize_string_list(value)) if tag]


def looks_like_serialized_structure(value):
    text = normalize_string(value)
    lowered = text.lower()
    if (text.startswith("{") and text.endswith("}")) or (text.startswith("[") and text.endswith("]")):
        return True
    structure_markers = ["'title':", '"title":', "'text':", '"text":', "'items':", '"items":']
    return any(marker in lowered for marker in structure_markers)


def normalize_generated_package(package):
    if not isinstance(package, dict):
        raise ValueError("Generated package must be a dictionary.")

    normalized = {}
    for field in REQUIRED_TEXT_FIELDS:
        normalized[field] = normalize_string(package.get(field))

    normalized["hashtags"] = normalize_hashtag_list(package.get("hashtags"))
    normalized["hook_variants"] = normalize_string_list(package.get("hook_variants"))
    return normalized


def validate_generated_package(package):
    normalized = normalize_generated_package(package)
    errors = []

    for field in REQUIRED_TEXT_FIELDS:
        if not normalized[field]:
            errors.append(f"{field} is required.")
        elif looks_like_serialized_structure(normalized[field]):
            errors.append(f"{field} must be plain text, not a serialized object.")

    for field in REQUIRED_LIST_FIELDS:
        if not normalized[field]:
            errors.append(f"{field} must contain at least one item.")

    if errors:
        raise ValueError("Invalid generated package: " + "; ".join(errors))

    return normalized
