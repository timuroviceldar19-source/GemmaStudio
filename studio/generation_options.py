GENERATION_OPTION_DEFINITIONS = {
    "tone": [
        ("balanced", "Balanced"),
        ("direct", "Direct"),
        ("educational", "Educational"),
        ("casual", "Casual"),
        ("premium", "Premium"),
    ],
    "length": [
        ("short", "Short"),
        ("medium", "Medium"),
        ("long", "Long"),
    ],
    "audience": [
        ("creators", "Creators"),
        ("beginners", "Beginner Creators"),
        ("business", "Small Business Owners"),
        ("technical", "Technical Users"),
    ],
    "language": [
        ("english", "English"),
        ("russian", "Russian"),
    ],
}

DEFAULT_GENERATION_OPTIONS = {
    "tone": "balanced",
    "length": "medium",
    "audience": "creators",
    "language": "english",
}


def get_generation_option_fields():
    return list(GENERATION_OPTION_DEFINITIONS.keys())


def get_generation_option_choices(field):
    return GENERATION_OPTION_DEFINITIONS.get(field, [])


def get_generation_option_label(field, value):
    choices = dict(get_generation_option_choices(field))
    return choices.get(value, choices.get(DEFAULT_GENERATION_OPTIONS.get(field), ""))


def normalize_generation_options(options=None):
    source = options if isinstance(options, dict) else {}
    normalized = {}
    for field, default_value in DEFAULT_GENERATION_OPTIONS.items():
        raw_value = str(source.get(field, default_value) or default_value).strip().lower()
        allowed_values = {value for value, _label in get_generation_option_choices(field)}
        normalized[field] = raw_value if raw_value in allowed_values else default_value
    return normalized


def format_generation_options_for_prompt(options=None):
    normalized = normalize_generation_options(options)
    return [
        f"Tone: {get_generation_option_label('tone', normalized['tone'])}",
        f"Length: {get_generation_option_label('length', normalized['length'])}",
        f"Audience: {get_generation_option_label('audience', normalized['audience'])}",
        f"Language: {get_generation_option_label('language', normalized['language'])}",
    ]
