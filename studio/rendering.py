import html
import urllib.parse
import os
from studio.models import ALLOWED_STATUSES
from studio.config import get_default_generator
from studio.generation_options import (
    get_generation_option_choices,
    get_generation_option_fields,
    get_generation_option_label,
    normalize_generation_options,
)
from studio.quality import normalize_quality_check
from studio.storage import get_all_drafts, get_draft
from studio.exporter import get_export_path
from studio.draft_filters import filter_drafts, summarize_drafts

HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>GemmaStudio</title>
    <link rel="icon" href="data:,">
    <link rel="stylesheet" href="/static/app.css">
    <script src="/static/app.js" defer></script>
</head>
<body>
    <div class="app-layout">
        <aside class="sidebar">
            <a href="/" class="brand">
                <span class="brand-mark">G</span>
                <span>
                    <strong>GemmaStudio</strong>
                    <small>AI Content OS</small>
                </span>
            </a>
            <nav class="side-nav" aria-label="Primary">
                <a href="/"><span>Dashboard</span></a>
                <a href="/?status=draft"><span>Drafts</span></a>
                <a href="/?status=ready"><span>Queue</span></a>
                <a href="/analytics"><span>Analytics</span></a>
                <a href="/assets_manager"><span>Assets</span></a>
            </nav>
            <div class="sidebar-card">
                <span class="eyebrow">Safety Boundary</span>
                <p>Manual publishing only. No Meta auto-posting, stored sessions, or browser automation.</p>
            </div>
        </aside>
        <div class="app-frame">
            <header class="topbar">
                <div>
                    <span class="eyebrow">Creator workspace</span>
                    <h1>GemmaStudio</h1>
                </div>
                <div class="topbar-actions">
                    <span class="system-pill">Local only</span>
                    <a href="/" class="header-link">Dashboard</a>
                </div>
            </header>
            {content}
        </div>
    </div>
    <div id="toast" class="toast" aria-live="polite"></div>
</body>
</html>
"""

STATUS_LABELS = {
    "draft": "Needs Review",
    "approved": "Approved",
    "ready": "Ready",
    "posted_manually": "Published Manually",
    "archived": "Archived",
    "needs_revision": "Needs Revision",
}

CONTENT_TYPE_LABELS = {
    "ai_tool": "AI Tool",
    "tutorial": "Tutorial",
    "news": "News",
}

GENERATOR_LABELS = {
    "unknown": "Source Unknown",
    "deterministic": "Template Draft",
    "llm": "AI Generated",
}

QUALITY_LABELS = {
    "not_checked": "Not Checked",
    "ok": "Quality OK",
    "needs_work": "Needs Work",
}

MANUAL_STATUS_LABELS = {
    "not_posted": "Not Posted",
    "posted_manually": "Published Manually",
}

CONTENT_TYPE_FILTERS = [
    ("All Types", None),
    ("AI Tool", "ai_tool"),
    ("Tutorial", "tutorial"),
    ("News", "news"),
]

GENERATOR_OPTIONS = [
    ("Deterministic", "deterministic"),
    ("LLM", "llm"),
]

WORKFLOW_STEPS = [
    ("Generate", "Create or regenerate the draft package."),
    ("Review", "Run quality checks and inspect platform previews."),
    ("Edit", "Tune captions, hooks, hashtags, and alt text."),
    ("Preview", "Copy or export the reviewed package."),
    ("Publish", "Open platforms and publish manually."),
]


def friendly_status(value):
    return STATUS_LABELS.get(value, str(value or "unknown").replace("_", " ").title())


def friendly_content_type(value):
    return CONTENT_TYPE_LABELS.get(value, str(value or "unknown").replace("_", " ").title())


def friendly_generator(value):
    return GENERATOR_LABELS.get(value, str(value or "unknown").replace("_", " ").title())


def friendly_quality(value):
    return QUALITY_LABELS.get(value, str(value or "not_checked").replace("_", " ").title())


def friendly_manual_status(value):
    return MANUAL_STATUS_LABELS.get(value, str(value or "not_posted").replace("_", " ").title())


def render_badge(kind, raw_value, label=None):
    raw = html.escape(str(raw_value or "unknown"))
    display = html.escape(label or str(raw_value or "unknown"))
    return f'<span class="badge badge-{kind} badge-{kind}-{raw}">{display}</span>'


def render_workflow_steps(active_index=1):
    content = '<div class="workflow-steps">'
    for index, (label, detail) in enumerate(WORKFLOW_STEPS, start=1):
        active_class = ' active' if index == active_index else ''
        content += f'<div class="workflow-step{active_class}">'
        content += f'<span>{index}</span><strong>{html.escape(label)}</strong><small>{html.escape(detail)}</small>'
        content += '</div>'
    content += '</div>'
    return content


def build_filter_url(status_filter=None, content_type_filter=None, query=None):
    params = {}
    if status_filter:
        params["status"] = status_filter
    if content_type_filter:
        params["content_type"] = content_type_filter
    if query:
        params["q"] = query
    encoded = urllib.parse.urlencode(params)
    return f"/?{encoded}" if encoded else "/"


def render_summary(summary, filtered_count):
    total = summary["total"]
    approved = summary["by_status"].get("approved", 0) + summary["by_status"].get("ready", 0)
    approval_rate = round((approved / total) * 100) if total else 0
    queue_health = summary["by_status"].get("ready", 0) + summary["by_status"].get("draft", 0)
    content = '<div class="summary-strip">'
    content += f'<div><strong>{total}</strong><span>Total Drafts</span></div>'
    content += f'<div><strong>{filtered_count}</strong><span>Visible</span></div>'
    content += f'<div><strong>{summary["assets"]}</strong><span>Assets</span></div>'
    content += f'<div><strong>{approval_rate}%</strong><span>Approval Rate</span></div>'
    content += f'<div><strong>{queue_health}</strong><span>Queue Health</span></div>'
    content += '</div>'
    return content


def render_ai_recommendations(summary):
    ready = summary["by_status"].get("ready", 0)
    drafts = summary["by_status"].get("draft", 0)
    needs_revision = summary["by_status"].get("needs_revision", 0)
    top_type = "None yet"
    if summary["by_content_type"]:
        top_type = friendly_content_type(max(summary["by_content_type"], key=summary["by_content_type"].get))

    content = '<div class="insight-grid">'
    content += '<div class="insight-card"><span class="eyebrow">AI Recommendation</span>'
    if needs_revision:
        content += f'<p>{needs_revision} draft(s) need revision. Run quality checks before exporting.</p>'
    elif drafts:
        content += f'<p>{drafts} draft(s) are waiting for review. Approve the strongest ones before manual publishing.</p>'
    else:
        content += '<p>Your reviewed queue is clear. Generate a new batch with a concrete brief.</p>'
    content += '</div>'
    content += f'<div class="insight-card"><span class="eyebrow">Best Content Type</span><p>{html.escape(top_type)}</p></div>'
    content += f'<div class="insight-card"><span class="eyebrow">Ready Queue</span><p>{ready} package(s) ready for manual publishing.</p></div>'
    content += '</div>'
    return content


def render_generation_option_controls(selected_options=None):
    normalized_options = normalize_generation_options(selected_options)
    content = '<div class="prompt-controls">'
    for field in get_generation_option_fields():
        field_esc = html.escape(field)
        label_esc = html.escape(field.replace("_", " ").title())
        content += f'<div class="form-group"><label>{label_esc}</label><select name="{field_esc}">'
        for value, label in get_generation_option_choices(field):
            value_esc = html.escape(value)
            selected = 'selected' if normalized_options.get(field) == value else ''
            content += f'<option value="{value_esc}" {selected}>{html.escape(label)}</option>'
        content += '</select></div>'
    content += '</div>'
    return content


def render_generation_options_summary(options=None):
    if not isinstance(options, dict) or not options:
        return "Not stored"
    normalized_options = normalize_generation_options(options)
    values = []
    for field in get_generation_option_fields():
        label = get_generation_option_label(field, normalized_options[field])
        values.append(f'{html.escape(field.title())}: {html.escape(label)}')
    return " | ".join(values)


def render_quality_badge(quality_check=None):
    quality = normalize_quality_check(quality_check)
    return render_badge("quality", quality["status"], friendly_quality(quality["status"]))


def render_quality_issues(quality_check=None):
    quality = normalize_quality_check(quality_check)
    if quality["status"] == "not_checked":
        return '<p>Quality has not been checked yet.</p>'
    if not quality["issues"]:
        return '<p>No quality issues found.</p>'

    content = '<ul class="quality-issues">'
    for issue in quality["issues"]:
        severity = html.escape(issue.get("severity", "warning"))
        field = html.escape(issue.get("field", "content"))
        message = html.escape(issue.get("message", ""))
        content += f'<li><span class="quality-severity">{severity}</span> <strong>{field}</strong>: {message}</li>'
    content += '</ul>'
    return content


def render_list(status_filter=None, content_type_filter=None, query=None, error=None):
    all_drafts = get_all_drafts()
    all_drafts.sort(key=lambda x: x.created_at, reverse=True)
    drafts = filter_drafts(all_drafts, status_filter=status_filter, content_type_filter=content_type_filter, query=query)
    summary = summarize_drafts(all_drafts)
        
    content = '<main class="page dashboard-page">'
    content += '<section class="command-hero">'
    content += '<div><span class="eyebrow">AI Content Operating System</span>'
    content += '<h2>Generate, review, and ship creator content from one local workspace.</h2>'
    content += '<p>Keep AI assistance, human approval, assets, and manual publishing actions in a clear production flow.</p></div>'
    content += '<div class="hero-metric"><strong>5</strong><span>Workflow stages</span></div>'
    content += '</section>'
    content += '<section class="dashboard-grid">'
    content += '<div class="platform-section create-panel">'
    content += '<div class="section-heading"><div><span class="eyebrow">Step 1</span><h2>Generate Draft</h2></div></div>'
    if error:
        content += f'<div class="notice notice-error">{html.escape(error)}</div>'
    content += '<form method="POST" action="/create">'
    content += '<div class="form-group"><label>Topic</label><input type="text" name="topic" required></div>'
    content += '<div class="form-group"><label>Brief / Angle</label>'
    content += '<textarea name="content_brief" class="brief-input" placeholder="Concrete facts, audience pain, product details, source notes, or what the post should argue."></textarea></div>'
    content += '<div class="form-group"><label>Content Type</label><select name="content_type"><option value="ai_tool">AI Tool</option><option value="tutorial">Tutorial</option><option value="news">News</option></select></div>'
    content += '<div class="form-group"><label>Generator</label><select name="generator">'
    selected_generator = get_default_generator()
    for label, value in GENERATOR_OPTIONS:
        selected = 'selected' if selected_generator == value else ''
        content += f'<option value="{value}" {selected}>{html.escape(label)}</option>'
    content += '</select></div>'
    content += render_generation_option_controls()
    content += '<button type="submit" class="btn-success">Create Draft</button>'
    content += '</form>'
    content += '<form method="POST" action="/seed_demo" class="demo-form">'
    content += '<button type="submit" class="btn btn-secondary">Load Demo Drafts</button>'
    content += '</form>'
    content += '</div>'
    
    content += '<div class="dashboard-overview">'
    content += '<div class="section-heading"><div><span class="eyebrow">System Overview</span><h2>Draft Command Center</h2></div></div>'
    content += render_summary(summary, len(drafts))
    content += render_ai_recommendations(summary)
    content += '</div>'
    content += '</section>'
    
    query_esc = html.escape(query or "")
    status_value_esc = html.escape(status_filter or "")
    content += '<form method="GET" action="/" class="search-form">'
    content += f'<input type="text" name="q" value="{query_esc}" placeholder="Search drafts">'
    content += '<select name="content_type">'
    for label, val in CONTENT_TYPE_FILTERS:
        value_esc = html.escape(val or "")
        selected = 'selected' if content_type_filter == val else ''
        content += f'<option value="{value_esc}" {selected}>{html.escape(label)}</option>'
    content += '</select>'
    if status_filter:
        content += f'<input type="hidden" name="status" value="{status_value_esc}">'
    content += '<button type="submit" class="btn">Search</button>'
    if status_filter or content_type_filter or query:
        content += '<a href="/" class="btn btn-secondary">Clear</a>'
    content += '</form>'
    
    filters = [
        ("All", None),
        ("Draft", "draft"),
        ("Approved", "approved"),
        ("Ready", "ready"),
        ("Posted Manually", "posted_manually"),
        ("Needs Revision", "needs_revision"),
        ("Archived", "archived")
    ]
    
    content += '<div class="filters">'
    for label, val in filters:
        active_class = 'active' if status_filter == val or (val is None and not status_filter) else ''
        href = build_filter_url(status_filter=val, content_type_filter=content_type_filter, query=query)
        content += f'<a href="{href}" class="{active_class}">{label}</a>'
    content += '</div>'

    if not drafts:
        content += '<p>No drafts found.</p>'
    for d in drafts:
        topic_esc = html.escape(d.topic)
        status_label = friendly_status(d.status)
        type_label = friendly_content_type(d.content_type)
        generated_by = getattr(d, "generated_by", "unknown")
        id_quote = urllib.parse.quote(d.id)
        asset_count = len(d.assets) if hasattr(d, 'assets') and d.assets else 0
        
        content += f'<div class="draft-list-item">'
        content += f'<div class="draft-info">'
        content += f'<h3><a href="/draft/{id_quote}">{topic_esc}</a></h3>'
        content += f'<div class="draft-meta">'
        content += render_badge("status", d.status, status_label)
        content += render_badge("type", d.content_type, type_label)
        content += render_badge("generator", generated_by, friendly_generator(generated_by))
        content += render_quality_badge(getattr(d, "quality_check", {}))
        if asset_count > 0:
            content += render_badge("assets", "attached", f"{asset_count} Asset(s)")
        content += f'</div>'
        content += f'<div class="draft-created">Created: {d.created_at}</div>'
        content += f'</div>'
        content += f'</div>'
    content += '</main>'
    return HTML_TEMPLATE.replace("{content}", content)

def render_draft(draft_id, error=None, notice=None):
    d = get_draft(draft_id)
    if not d:
        return "Draft not found", 404
        
    topic_esc = html.escape(d.topic)
    brief_esc = html.escape(getattr(d, "content_brief", "") or "")
    id_esc = html.escape(d.id)
    type_esc = html.escape(friendly_content_type(d.content_type))
    generated_by = getattr(d, "generated_by", "unknown")
    generated_by_esc = html.escape(friendly_generator(generated_by))
    generation_options_esc = render_generation_options_summary(getattr(d, "generation_options", {}))
    quality = normalize_quality_check(getattr(d, "quality_check", {}))
    quality_checked_at_esc = html.escape(quality.get("checked_at", "") or "Never")
    
    telegram_esc = html.escape(d.telegram_text)
    threads_esc = html.escape(d.threads_text)
    instagram_esc = html.escape(d.instagram_caption)
    hashtags_esc = html.escape(" ".join(d.hashtags))
    alt_text_esc = html.escape(d.alt_text)
    hooks_text_esc = html.escape("\n".join(d.hook_variants))
    
    insta_status_raw = d.manual_posting.get('instagram', {}).get('status', 'not_posted')
    threads_status_raw = d.manual_posting.get('threads', {}).get('status', 'not_posted')
    insta_status = html.escape(friendly_manual_status(insta_status_raw))
    threads_status = html.escape(friendly_manual_status(threads_status_raw))

    notes_esc = html.escape(getattr(d, "notes", "") or "")
    checklist = getattr(d, "manual_checklist", {}) or {}

    content = '<main class="page detail-page">'
    content += '<section class="detail-hero">'
    content += '<div>'
    content += '<a href="/" class="back-link">&larr; Back to drafts</a>'
    content += f'<h2>{topic_esc}</h2>'
    content += '<div class="draft-meta">'
    content += render_badge("status", d.status, friendly_status(d.status))
    content += render_badge("type", d.content_type, friendly_content_type(d.content_type))
    content += render_badge("generator", generated_by, friendly_generator(generated_by))
    content += render_quality_badge(quality)
    content += '</div>'
    content += '</div>'
    content += '<div class="hero-facts">'
    content += f'<div><span>ID</span><strong>{id_esc}</strong></div>'
    content += f'<div><span>Created</span><strong>{html.escape(d.created_at)}</strong></div>'
    content += '</div>'
    content += '</section>'

    if error:
        content += f'<div class="notice notice-error">{html.escape(error)}</div>'
    if notice:
        content += f'<div class="notice notice-success">{html.escape(notice)}</div>'

    content += render_workflow_steps(active_index=2)

    content += '<section class="workspace-grid">'
    content += '<div class="workspace-main">'

    # Platform preview tabs
    content += '<div class="platform-section platform-card preview-shell" data-tabs>'
    content += '<div class="section-heading">'
    content += '<div><span class="eyebrow">Step 4</span><h3>Platform Preview</h3>'
    content += '<p>Inspect how the package will read before opening each platform manually.</p></div>'
    content += '<span class="autosave-pill">Saved locally</span>'
    content += '</div>'
    content += '<div class="tab-list" role="tablist" aria-label="Platform previews">'
    content += '<button type="button" class="tab-button active" data-tab-target="preview-instagram">Instagram</button>'
    content += '<button type="button" class="tab-button" data-tab-target="preview-threads">Threads</button>'
    content += '<button type="button" class="tab-button" data-tab-target="preview-telegram">Telegram</button>'
    content += '</div>'

    insta_media_html = '<span>Asset Preview</span>'
    if getattr(d, 'assets', []):
        for asset in d.assets:
            if isinstance(asset, dict) and asset.get('kind') == 'image':
                filename_esc = html.escape(asset.get('filename', ''))
                asset_url = f"/assets/{urllib.parse.quote(d.id)}/{urllib.parse.quote(asset.get('filename', ''))}"
                insta_media_html = f'<img src="{asset_url}" alt="{filename_esc}" style="width: 100%; height: 100%; object-fit: cover; display: block;" />'
                break

    content += '<div id="preview-instagram" class="tab-panel active" data-tab-panel>'
    content += '<article class="social-preview instagram-preview">'
    content += '<div class="social-header"><span class="avatar">G</span><div><strong>gemmastudio.creator</strong><small>AI content workspace</small></div></div>'
    content += f'<div class="instagram-media" style="padding: 0; overflow: hidden;">{insta_media_html}</div>'
    content += '<div class="social-actions-row"><span>Like</span><span>Comment</span><span>Share</span><span>Save</span></div>'
    content += f'<p id="instagram-text"><strong>gemmastudio.creator</strong> {instagram_esc}</p>'
    content += f'<div class="manual-status">Instagram: {render_badge("manual", insta_status_raw, insta_status)}</div>'
    content += '</article>'
    content += '<div class="actions">'
    content += '<button type="button" class="btn" onclick="copyToClipboard(\'instagram-text\')">Copy Caption</button>'
    content += '<a href="https://www.instagram.com/" target="_blank" rel="noopener noreferrer" class="btn btn-secondary">Open Instagram</a>'
    if insta_status_raw != 'posted_manually':
        content += '<form method="POST" action="/mark_posted">'
        content += f'<input type="hidden" name="draft_id" value="{id_esc}">'
        content += '<input type="hidden" name="platform" value="instagram">'
        content += '<button type="submit" class="btn-success">Mark Posted Manually</button>'
        content += '</form>'
    content += '</div>'
    content += '</div>'

    content += '<div id="preview-threads" class="tab-panel" data-tab-panel>'
    content += '<article class="social-preview threads-preview">'
    content += '<div class="social-header"><span class="avatar">G</span><div><strong>GemmaStudio</strong><small>@creatorops</small></div></div>'
    content += f'<p id="threads-text">{threads_esc}</p>'
    content += '<div class="thread-line"></div>'
    content += '<div class="social-actions-row"><span>Reply</span><span>Repost</span><span>Quote</span><span>Share</span></div>'
    content += f'<div class="manual-status">Threads: {render_badge("manual", threads_status_raw, threads_status)}</div>'
    content += '</article>'
    content += '<div class="actions">'
    content += '<button type="button" class="btn" onclick="copyToClipboard(\'threads-text\')">Copy Threads Text</button>'
    content += '<a href="https://www.threads.net/" target="_blank" rel="noopener noreferrer" class="btn btn-secondary">Open Threads</a>'
    if threads_status_raw != 'posted_manually':
        content += '<form method="POST" action="/mark_posted">'
        content += f'<input type="hidden" name="draft_id" value="{id_esc}">'
        content += '<input type="hidden" name="platform" value="threads">'
        content += '<button type="submit" class="btn-success">Mark Posted Manually</button>'
        content += '</form>'
    content += '</div>'
    content += '</div>'

    content += '<div id="preview-telegram" class="tab-panel" data-tab-panel>'
    content += '<article class="social-preview telegram-preview">'
    content += '<div class="telegram-chat">'
    content += '<div class="telegram-bubble">'
    content += '<strong>GemmaStudio Channel</strong>'
    content += f'<p id="telegram-text">{telegram_esc}</p>'
    content += '<small>Now · manual send</small>'
    content += '</div>'
    content += '</div>'
    content += '</article>'
    content += '<div class="actions">'
    content += '<button type="button" class="btn" onclick="copyToClipboard(\'telegram-text\')">Copy Telegram Text</button>'
    content += '</div>'
    content += '</div>'
    content += '</div>'

    # Hooks Section
    content += '<div class="platform-section platform-card">'
    content += '<div class="section-heading"><h3>Hook Variants</h3></div>'
    if not d.hook_variants:
        content += '<p>No hooks generated.</p>'
    else:
        for i, hook in enumerate(d.hook_variants):
            hook_esc = html.escape(hook)
            hook_id = f"hook-variant-{i}"
            content += '<div class="hook-variant">'
            content += f'<p id="{hook_id}">{hook_esc}</p>'
            content += f'<button type="button" class="btn btn-small" onclick="copyToClipboard(\'{hook_id}\')">Copy Hook</button>'
            content += '</div>'
    content += '</div>'

    # Metadata Section
    content += '<div class="platform-section platform-card">'
    content += '<div class="section-heading"><h3>Metadata</h3></div>'
    content += '<div class="metadata-grid">'
    content += '<div>'
    content += '<h4>Hashtags</h4>'
    content += f'<pre id="hashtags-text">{hashtags_esc}</pre>'
    content += '<button type="button" class="btn btn-small" onclick="copyToClipboard(\'hashtags-text\')">Copy Hashtags</button>'
    content += '</div>'
    content += '<div>'
    content += '<h4>Alt Text</h4>'
    content += f'<pre id="alt-text">{alt_text_esc}</pre>'
    content += '<button type="button" class="btn btn-small" onclick="copyToClipboard(\'alt-text\')">Copy Alt Text</button>'
    content += '</div>'
    content += '</div>'
    content += '</div>'

    # Edit Content Form
    content += '<div class="platform-section platform-card">'
    content += '<div class="section-heading"><h3>Edit Content</h3></div>'
    content += '<form method="POST" action="/update_content">'
    content += f'<input type="hidden" name="draft_id" value="{id_esc}">'
    content += '<div class="form-group"><label>Telegram Text</label>'
    content += f'<textarea name="telegram_text">{telegram_esc}</textarea></div>'
    content += '<div class="form-group"><label>Threads Text</label>'
    content += f'<textarea name="threads_text">{threads_esc}</textarea></div>'
    content += '<div class="form-group"><label>Instagram Caption</label>'
    content += f'<textarea name="instagram_caption">{instagram_esc}</textarea></div>'
    content += '<div class="form-group"><label>Hashtags (space-separated)</label>'
    content += f'<input type="text" name="hashtags" value="{hashtags_esc}"></div>'
    content += '<div class="form-group"><label>Alt Text</label>'
    content += f'<textarea name="alt_text">{alt_text_esc}</textarea></div>'
    content += '<div class="form-group"><label>Hook Variants (one per line)</label>'
    content += f'<textarea name="hook_variants">{hooks_text_esc}</textarea></div>'
    content += '<div class="form-group"><label>Review Notes (Internal)</label>'
    content += f'<textarea name="notes" placeholder="Add custom notes here...">{notes_esc}</textarea></div>'
    content += '<button type="submit" class="btn-success">Save Content</button>'
    content += '</form>'
    content += '</div>'

    content += '</div>'
    content += '<aside class="workspace-sidebar">'

    content += '<div class="side-panel">'
    content += '<h3>Workflow</h3>'
    if brief_esc:
        content += f'<p><strong>Brief / Angle:</strong><br><span class="draft-created">{brief_esc}</span></p>'
    content += f'<p><strong>Prompt Controls:</strong><br><span class="draft-created">{generation_options_esc}</span></p>'
    content += '<form method="POST" action="/update_status">'
    content += f'<input type="hidden" name="draft_id" value="{id_esc}">'
    content += '<div class="form-group"><label>Status</label>'
    content += '<select name="status">'
    for status in ALLOWED_STATUSES:
        status_esc = html.escape(status)
        selected = 'selected' if d.status == status else ''
        content += f'<option value="{status_esc}" {selected}>{html.escape(friendly_status(status))}</option>'
    content += '</select></div>'
    content += '<div class="form-group"><label>Decision Note</label>'
    content += '<textarea name="note" placeholder="Optional reason for status change..." style="height: 60px;"></textarea></div>'
    content += '<button type="submit" class="btn-success">Update Status</button>'
    content += '</form>'
    content += '</div>'

    # Decision Log Section
    if getattr(d, 'decision_log', []):
        content += '<div class="side-panel">'
        content += '<h3>Decision Log</h3>'
        content += '<div class="decision-log" style="font-size: 0.85em; max-height: 300px; overflow-y: auto;">'
        for entry in reversed(d.decision_log):
            ts = html.escape(entry.get('timestamp', ''))
            note = html.escape(entry.get('note', ''))
            from_st = html.escape(friendly_status(entry.get('from_status', '')))
            to_st = html.escape(friendly_status(entry.get('to_status', '')))
            
            content += '<div class="log-entry" style="margin-bottom: 12px; padding-bottom: 8px; border-bottom: 1px solid var(--border-color);">'
            content += f'<div style="color: var(--text-muted); font-size: 0.8em;">{ts}</div>'
            content += f'<div><strong>{from_st} &rarr; {to_st}</strong></div>'
            content += f'<div style="margin-top: 4px;">{note}</div>'
            content += '</div>'
        content += '</div>'
        content += '</div>'

    # Checklist Section
    checklist_items = [
        ("text_reviewed", "Text Reviewed"),
        ("hooks_checked", "Hooks Checked"),
        ("images_attached", "Images Attached"),
        ("links_added", "Links Added")
    ]
    content += '<div class="side-panel">'
    content += '<h3>Pre-flight Checklist</h3>'
    for key, label in checklist_items:
        checked = "checked" if checklist.get(key) else ""
        content += '<form method="POST" action="/update_checklist" class="checklist-form" style="margin-bottom: 8px;">'
        content += f'<input type="hidden" name="draft_id" value="{id_esc}">'
        content += f'<input type="hidden" name="item_key" value="{key}">'
        # We use javascript to auto-submit the form when the checkbox is clicked
        content += f'<label style="display: flex; align-items: center; gap: 8px; cursor: pointer; font-size: 0.9em;">'
        content += f'<input type="checkbox" name="is_checked" {checked} onchange="this.form.submit()">'
        content += f'<span>{label}</span>'
        content += '</label>'
        content += '</form>'
    content += '</div>'

    # Quality Section
    content += '<div class="side-panel">'
    content += '<h3>Quality Check</h3>'
    content += f'<p><strong>Status:</strong> {render_quality_badge(quality)}</p>'
    content += f'<p><strong>Checked:</strong> <span class="draft-created">{quality_checked_at_esc}</span></p>'
    content += render_quality_issues(quality)
    content += '<form method="POST" action="/check_quality">'
    content += f'<input type="hidden" name="draft_id" value="{id_esc}">'
    content += '<button type="submit" class="btn btn-secondary">Check Quality</button>'
    content += '</form>'
    content += '</div>'

    # Regenerate Section
    content += '<div class="side-panel">'
    content += '<h3>Regenerate Content</h3>'
    content += '<form method="POST" action="/regenerate_content">'
    content += f'<input type="hidden" name="draft_id" value="{id_esc}">'
    content += '<div class="form-group"><label>Generator</label><select name="generator">'
    current_generator = getattr(d, "generated_by", "unknown")
    if current_generator == "unknown":
        current_generator = get_default_generator()
    for label, value in GENERATOR_OPTIONS:
        selected = 'selected' if current_generator == value else ''
        content += f'<option value="{value}" {selected}>{html.escape(label)}</option>'
    content += '</select></div>'
    content += '<div class="form-group"><label>Brief / Angle</label>'
    content += f'<textarea name="content_brief" class="brief-input">{brief_esc}</textarea></div>'
    content += render_generation_option_controls(getattr(d, "generation_options", {}))
    content += '<button type="submit" class="btn btn-secondary">Regenerate Content</button>'
    content += '</form>'
    content += '</div>'

    # Export Section
    content += '<div class="side-panel">'
    content += '<h3>Export Package</h3>'
    content += '<form method="POST" action="/export_draft">'
    content += f'<input type="hidden" name="draft_id" value="{id_esc}">'
    content += '<button type="submit" class="btn-success">Generate Export Package</button>'
    content += '</form>'
    
    export_path = get_export_path(d.id)
    if export_path and os.path.exists(export_path):
        content += f' <a href="/exports/{urllib.parse.quote(d.id)}.zip" class="btn btn-secondary">Download Exported Zip</a>'
    content += '</div>'

    # Assets Section
    content += '<div class="side-panel">'
    content += '<h3>Assets</h3>'
    if not getattr(d, 'assets', []):
        content += '<p>No assets attached.</p>'
    else:
        for asset in d.assets:
            if isinstance(asset, dict) and asset.get('kind') == 'image':
                filename_esc = html.escape(asset.get('filename', ''))
                asset_url = f"/assets/{urllib.parse.quote(d.id)}/{urllib.parse.quote(asset.get('filename', ''))}"
                download_url = f"/download/{urllib.parse.quote(d.id)}/{urllib.parse.quote(asset.get('filename', ''))}"
                content += f'<div class="asset">'
                content += f'<p><strong>{filename_esc}</strong></p>'
                content += f'<img src="{asset_url}" alt="{filename_esc}" />'
                content += f'<br><a href="{download_url}" class="btn btn-secondary">Download {filename_esc}</a> '
                content += f'<form method="POST" action="/delete_asset" style="display:inline;">'
                content += f'<input type="hidden" name="draft_id" value="{id_esc}">'
                content += f'<input type="hidden" name="filename" value="{filename_esc}">'
                content += f'<button type="submit" class="btn btn-danger">Delete</button>'
                content += f'</form>'
                content += f'</div>'
                
    content += '<h4>Upload Asset</h4>'
    content += '<form method="POST" action="/upload_asset" enctype="multipart/form-data">'
    content += f'<input type="hidden" name="draft_id" value="{id_esc}">'
    content += '<div class="form-group"><input type="file" name="asset_file" accept=".png,.jpg,.jpeg,.webp" required></div>'
    content += '<button type="submit" class="btn-success">Upload</button>'
    content += '</form>'

    content += '<h4 style="margin-top: 1rem;">Generate AI Image</h4>'
    content += '<form method="POST" action="/generate_image">'
    content += f'<input type="hidden" name="draft_id" value="{id_esc}">'
    
    default_prompt = d.hook_variants[0] if getattr(d, 'hook_variants', None) else getattr(d, 'topic', '')
    default_prompt_esc = html.escape(default_prompt)
    
    content += f'<div class="form-group"><textarea name="image_prompt" placeholder="Image prompt... (requires TOGETHER_API_KEY)" required>{default_prompt_esc}</textarea></div>'
    content += '<button type="submit" class="btn btn-secondary">Generate with FLUX</button>'
    content += '</form>'

    content += '</div>'

    content += '</aside>'
    content += '</section>'
    content += '</main>'
    return HTML_TEMPLATE.replace("{content}", content), 200

def render_analytics():
    all_drafts = get_all_drafts()
    summary = summarize_drafts(all_drafts)
    
    content = '<main class="page analytics-page">'
    content += '<section class="detail-hero">'
    content += '<div><span class="eyebrow">Milestone 13</span><h2>Local Insights</h2>'
    content += '<p>Data-driven overview of your local content production.</p></div>'
    content += '</section>'
    
    content += '<div class="insight-grid" style="margin-top: 2rem;">'
    
    # Status Chart
    content += '<div class="insight-card"><h3>By Status</h3><ul class="stats-list">'
    for status, count in summary["by_status"].items():
        label = friendly_status(status)
        percent = round((count / summary["total"]) * 100) if summary["total"] else 0
        content += f'<li><strong>{label}</strong>: {count} ({percent}%)</li>'
    content += '</ul></div>'
    
    # Content Type Chart
    content += '<div class="insight-card"><h3>By Content Type</h3><ul class="stats-list">'
    for ct, count in summary["by_content_type"].items():
        label = friendly_content_type(ct)
        percent = round((count / summary["total"]) * 100) if summary["total"] else 0
        content += f'<li><strong>{label}</strong>: {count} ({percent}%)</li>'
    content += '</ul></div>'
    
    # Generator Chart
    content += '<div class="insight-card"><h3>By Generator</h3><ul class="stats-list">'
    for gen, count in summary["by_generator"].items():
        label = friendly_generator(gen)
        percent = round((count / summary["total"]) * 100) if summary["total"] else 0
        content += f'<li><strong>{label}</strong>: {count} ({percent}%)</li>'
    content += '</ul></div>'
    
    # Quality Chart
    content += '<div class="insight-card"><h3>By Quality</h3><ul class="stats-list">'
    for q, count in summary["by_quality"].items():
        label = friendly_quality(q)
        percent = round((count / summary["total"]) * 100) if summary["total"] else 0
        content += f'<li><strong>{label}</strong>: {count} ({percent}%)</li>'
    content += '</ul></div>'
    
    # Posting Stats
    content += '<div class="insight-card"><h3>Manual Publishing</h3><ul class="stats-list">'
    total_posted = summary["posting"]["instagram_posted"] + summary["posting"]["threads_posted"]
    content += f'<li><strong>Instagram Posted</strong>: {summary["posting"]["instagram_posted"]}</li>'
    content += f'<li><strong>Threads Posted</strong>: {summary["posting"]["threads_posted"]}</li>'
    content += f'<li><strong>Total Manual Actions</strong>: {total_posted}</li>'
    content += '</ul></div>'
    
    # Asset Stats
    content += '<div class="insight-card"><h3>Asset Management</h3><ul class="stats-list">'
    content += f'<li><strong>Total Assets Attached</strong>: {summary["assets"]}</li>'
    avg_assets = round(summary["assets"] / summary["total"], 1) if summary["total"] else 0
    content += f'<li><strong>Avg Assets Per Draft</strong>: {avg_assets}</li>'
    content += '</ul></div>'
    
    content += '</div>'
    content += '</main>'
    return HTML_TEMPLATE.replace("{content}", content), 200

def render_assets_manager():
    all_drafts = get_all_drafts()
    content = '<main class="page assets-page">'
    content += '<section class="detail-hero">'
    content += '<div><span class="eyebrow">Workspace</span><h2>Asset Manager</h2>'
    content += '<p>Review all local image assets across all drafts.</p></div>'
    content += '</section>'
    
    content += '<div class="workspace-grid" style="margin-top: 2rem;">'
    has_assets = False
    for d in all_drafts:
        if getattr(d, 'assets', []):
            has_assets = True
            for asset in d.assets:
                if isinstance(asset, dict) and asset.get('kind') == 'image':
                    filename = asset.get('filename', '')
                    asset_url = f"/assets/{urllib.parse.quote(d.id)}/{urllib.parse.quote(filename)}"
                    content += f'<div class="asset-card platform-card" style="margin-bottom: 1rem;">'
                    content += f'<img src="{asset_url}" style="max-width: 150px; border-radius: 4px;" />'
                    content += f'<div style="margin-top: 8px;">'
                    content += f'<strong>{html.escape(filename)}</strong><br>'
                    content += f'<small>Draft: <a href="/draft/{urllib.parse.quote(d.id)}">{html.escape(d.topic)}</a></small>'
                    content += '</div></div>'
                    
    if not has_assets:
        content += '<p>No assets found in any drafts.</p>'
        
    content += '</div></main>'
    return HTML_TEMPLATE.replace("{content}", content), 200
