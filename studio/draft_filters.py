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
        "by_generator": {},
        "by_quality": {"ok": 0, "needs_work": 0, "not_checked": 0},
        "posting": {
            "instagram_posted": 0,
            "threads_posted": 0,
        },
    }
    for draft in drafts:
        summary["total"] += 1
        summary["assets"] += len(draft.assets) if getattr(draft, "assets", None) else 0
        
        st = draft.status or "unknown"
        summary["by_status"][st] = summary["by_status"].get(st, 0) + 1
        
        ct = draft.content_type or "unknown"
        summary["by_content_type"][ct] = summary["by_content_type"].get(ct, 0) + 1
        
        gen = getattr(draft, "generated_by", "unknown")
        summary["by_generator"][gen] = summary["by_generator"].get(gen, 0) + 1
        
        q = getattr(draft, "quality_check", {}).get("status", "not_checked")
        summary["by_quality"][q] = summary["by_quality"].get(q, 0) + 1
        
        mp = getattr(draft, "manual_posting", {})
        if mp.get("instagram", {}).get("status") == "posted_manually":
            summary["posting"]["instagram_posted"] += 1
        if mp.get("threads", {}).get("status") == "posted_manually":
            summary["posting"]["threads_posted"] += 1
            
    return summary
