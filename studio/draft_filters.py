def normalize_text(value):
    return str(value or "").strip().lower()


def draft_search_blob(draft):
    parts = [
        draft.id,
        draft.status,
        draft.content_type,
        draft.topic,
        draft.telegram_text,
        draft.threads_text,
        draft.instagram_caption,
        draft.alt_text,
        " ".join(draft.hashtags or []),
        " ".join(draft.hook_variants or []),
    ]
    return normalize_text(" ".join(str(part or "") for part in parts))


def filter_drafts(drafts, status_filter=None, content_type_filter=None, query=None):
    status_value = normalize_text(status_filter)
    content_type_value = normalize_text(content_type_filter)
    query_value = normalize_text(query)

    filtered = []
    for draft in drafts:
        if status_value and normalize_text(draft.status) != status_value:
            continue
        if content_type_value and normalize_text(draft.content_type) != content_type_value:
            continue
        if query_value and query_value not in draft_search_blob(draft):
            continue
        filtered.append(draft)
    return filtered


def summarize_drafts(drafts):
    summary = {
        "total": 0,
        "assets": 0,
        "by_status": {},
        "by_content_type": {},
    }
    for draft in drafts:
        summary["total"] += 1
        summary["assets"] += len(draft.assets) if getattr(draft, "assets", None) else 0
        summary["by_status"][draft.status] = summary["by_status"].get(draft.status, 0) + 1
        summary["by_content_type"][draft.content_type] = summary["by_content_type"].get(draft.content_type, 0) + 1
    return summary
