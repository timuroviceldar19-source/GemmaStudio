from datetime import datetime


QUALITY_STATUSES = ["not_checked", "ok", "needs_work"]

GENERIC_PHRASES = [
    "revolutionize",
    "unlock the power",
    "take your content to the next level",
    "take it to the next level",
    "game changer",
    "massive shift",
    "boost your",
    "transform your",
    "elevate your",
    "discover the latest",
    "we've got you covered",
    "professional result",
    "let us know your thoughts",
    "what are your thoughts",
    "упростите процесс",
    "профессиональный результат",
    "выведите на новый уровень",
    "революционизируйте",
    "начните создавать контент прямо сейчас",
    "создайте краткое видео за 30 минут",
]


def default_quality_check():
    return {
        "status": "not_checked",
        "issues": [],
        "checked_at": "",
    }


def normalize_quality_check(value=None):
    if not isinstance(value, dict):
        return default_quality_check()
    status = value.get("status", "not_checked")
    if status not in QUALITY_STATUSES:
        status = "not_checked"
    issues = value.get("issues", [])
    if not isinstance(issues, list):
        issues = []
    normalized_issues = []
    for issue in issues:
        if isinstance(issue, dict):
            normalized_issues.append({
                "severity": str(issue.get("severity", "warning") or "warning"),
                "field": str(issue.get("field", "content") or "content"),
                "message": str(issue.get("message", "") or ""),
            })
        elif issue:
            normalized_issues.append({
                "severity": "warning",
                "field": "content",
                "message": str(issue),
            })
    checked_at = str(value.get("checked_at", "") or "")
    return {
        "status": status,
        "issues": normalized_issues,
        "checked_at": checked_at,
    }


def reset_quality_check(draft):
    draft.quality_check = default_quality_check()
    return draft


def add_issue(issues, severity, field, message):
    issues.append({
        "severity": severity,
        "field": field,
        "message": message,
    })


def character_count(value):
    return len(str(value or "").strip())


def word_count(value):
    return len(str(value or "").strip().split())


def has_duplicate_values(values):
    normalized = [str(value or "").strip().lower() for value in values if str(value or "").strip()]
    return len(normalized) != len(set(normalized))


def find_generic_phrases(text):
    normalized = str(text or "").lower()
    return [phrase for phrase in GENERIC_PHRASES if phrase in normalized]


def collect_text_for_generic_check(draft):
    values = [
        getattr(draft, "telegram_text", ""),
        getattr(draft, "threads_text", ""),
        getattr(draft, "instagram_caption", ""),
        " ".join(getattr(draft, "hook_variants", []) or []),
    ]
    return " ".join(values)


def check_draft_quality(draft):
    issues = []

    text_fields = [
        ("telegram_text", "Telegram text"),
        ("threads_text", "Threads text"),
        ("instagram_caption", "Instagram caption"),
        ("alt_text", "Alt text"),
    ]
    for field, label in text_fields:
        if not str(getattr(draft, field, "") or "").strip():
            add_issue(issues, "error", field, f"{label} is empty.")

    if character_count(draft.telegram_text) < 40:
        add_issue(issues, "warning", "telegram_text", "Telegram text is very short.")

    if character_count(draft.threads_text) > 500:
        add_issue(issues, "warning", "threads_text", "Threads text is over 500 characters.")

    if character_count(draft.instagram_caption) > 2200:
        add_issue(issues, "warning", "instagram_caption", "Instagram caption is over 2,200 characters.")

    hashtags = getattr(draft, "hashtags", []) or []
    if len(hashtags) < 3:
        add_issue(issues, "warning", "hashtags", "Use at least 3 hashtags.")
    if len(hashtags) > 30:
        add_issue(issues, "warning", "hashtags", "Hashtag count is over 30.")
    if any(not str(tag or "").startswith("#") for tag in hashtags):
        add_issue(issues, "warning", "hashtags", "Every hashtag should start with #.")
    if has_duplicate_values(hashtags):
        add_issue(issues, "warning", "hashtags", "Duplicate hashtags detected.")

    if word_count(draft.alt_text) < 5:
        add_issue(issues, "warning", "alt_text", "Alt text is too generic.")

    hooks = getattr(draft, "hook_variants", []) or []
    if len(hooks) < 3:
        add_issue(issues, "warning", "hook_variants", "Add at least 3 hook variants.")
    if has_duplicate_values(hooks):
        add_issue(issues, "warning", "hook_variants", "Duplicate hook variants detected.")

    generic_hits = find_generic_phrases(collect_text_for_generic_check(draft))
    if generic_hits:
        add_issue(
            issues,
            "warning",
            "content",
            "Generic marketing phrases detected: " + ", ".join(generic_hits[:5]) + ".",
        )

    result = {
        "status": "needs_work" if issues else "ok",
        "issues": issues,
        "checked_at": datetime.utcnow().isoformat(),
    }
    draft.quality_check = result
    return result
