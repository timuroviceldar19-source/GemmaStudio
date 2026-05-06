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
    <title>GemmaStudio</title>
    <link rel="stylesheet" href="/static/app.css">
    <script src="/static/app.js" defer></script>
</head>
<body>
    <div class="app-shell">
        <header class="header">
            <div>
                <h1>GemmaStudio</h1>
                <p>Local Draft Studio</p>
            </div>
            <a href="/" class="header-link">Dashboard</a>
        </header>
        {content}
    </div>
    <div id="toast" class="toast" aria-live="polite"></div>
</body>
</html>
"""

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
    content = '<div class="summary-strip">'
    content += f'<div><strong>{summary["total"]}</strong><span>Total Drafts</span></div>'
    content += f'<div><strong>{filtered_count}</strong><span>Visible</span></div>'
    content += f'<div><strong>{summary["assets"]}</strong><span>Assets</span></div>'
    content += f'<div><strong>{summary["by_status"].get("posted_manually", 0)}</strong><span>Posted Manually</span></div>'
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
    status = html.escape(quality["status"])
    return f'<span class="badge badge-quality badge-quality-{status}">{status}</span>'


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
        
    content = '<main class="page">'
    content += '<section class="dashboard-grid">'
    content += '<div class="platform-section create-panel">'
    content += '<h2>Create New Draft</h2>'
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
    content += '<h2>Drafts</h2>'
    content += render_summary(summary, len(drafts))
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
        status_esc = html.escape(d.status)
        type_esc = html.escape(d.content_type)
        generated_by_esc = html.escape(getattr(d, "generated_by", "unknown"))
        id_quote = urllib.parse.quote(d.id)
        asset_count = len(d.assets) if hasattr(d, 'assets') and d.assets else 0
        
        content += f'<div class="draft-list-item">'
        content += f'<div class="draft-info">'
        content += f'<h3><a href="/draft/{id_quote}">{topic_esc}</a></h3>'
        content += f'<div class="draft-meta">'
        content += f'<span class="badge badge-status">{status_esc}</span>'
        content += f'<span class="badge badge-type">{type_esc}</span>'
        content += f'<span class="badge badge-generator">{generated_by_esc}</span>'
        content += render_quality_badge(getattr(d, "quality_check", {}))
        if asset_count > 0:
            content += f'<span class="badge badge-assets">{asset_count} Asset(s)</span>'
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
    type_esc = html.escape(d.content_type)
    generated_by_esc = html.escape(getattr(d, "generated_by", "unknown"))
    generation_options_esc = render_generation_options_summary(getattr(d, "generation_options", {}))
    quality = normalize_quality_check(getattr(d, "quality_check", {}))
    quality_checked_at_esc = html.escape(quality.get("checked_at", "") or "Never")
    
    telegram_esc = html.escape(d.telegram_text)
    threads_esc = html.escape(d.threads_text)
    instagram_esc = html.escape(d.instagram_caption)
    hashtags_esc = html.escape(" ".join(d.hashtags))
    alt_text_esc = html.escape(d.alt_text)
    hooks_text_esc = html.escape("\n".join(d.hook_variants))
    
    insta_status = html.escape(d.manual_posting.get('instagram', {}).get('status', 'not_posted'))
    threads_status = html.escape(d.manual_posting.get('threads', {}).get('status', 'not_posted'))

    content = '<main class="page detail-page">'
    content += '<section class="detail-hero">'
    content += '<div>'
    content += '<a href="/" class="back-link">&larr; Back to drafts</a>'
    content += f'<h2>{topic_esc}</h2>'
    content += '<div class="draft-meta">'
    content += f'<span class="badge badge-status">{html.escape(d.status)}</span>'
    content += f'<span class="badge badge-type">{type_esc}</span>'
    content += f'<span class="badge badge-generator">{generated_by_esc}</span>'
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

    content += '<section class="workspace-grid">'
    content += '<div class="workspace-main">'

    # Instagram Section
    content += '<div class="platform-section platform-card">'
    content += '<div class="section-heading">'
    content += '<div><h3>Instagram</h3>'
    content += f'<p>Manual Status: <span class="badge badge-status">{insta_status}</span></p></div>'
    content += '</div>'
    content += f'<pre id="instagram-text">{instagram_esc}</pre>'
    content += '<div class="actions">'
    content += '<button type="button" class="btn" onclick="copyToClipboard(\'instagram-text\')">Copy Caption</button>'
    content += '<a href="https://www.instagram.com/" target="_blank" rel="noopener noreferrer" class="btn btn-secondary">Open Instagram</a>'
    if insta_status != 'posted_manually':
        content += '<form method="POST" action="/mark_posted">'
        content += f'<input type="hidden" name="draft_id" value="{id_esc}">'
        content += '<input type="hidden" name="platform" value="instagram">'
        content += '<button type="submit" class="btn-success">Mark Posted Manually</button>'
        content += '</form>'
    content += '</div>'
    content += '</div>'

    # Threads Section
    content += '<div class="platform-section platform-card">'
    content += '<div class="section-heading">'
    content += '<div><h3>Threads</h3>'
    content += f'<p>Manual Status: <span class="badge badge-status">{threads_status}</span></p></div>'
    content += '</div>'
    content += f'<pre id="threads-text">{threads_esc}</pre>'
    content += '<div class="actions">'
    content += '<button type="button" class="btn" onclick="copyToClipboard(\'threads-text\')">Copy Threads Text</button>'
    content += '<a href="https://www.threads.net/" target="_blank" rel="noopener noreferrer" class="btn btn-secondary">Open Threads</a>'
    if threads_status != 'posted_manually':
        content += '<form method="POST" action="/mark_posted">'
        content += f'<input type="hidden" name="draft_id" value="{id_esc}">'
        content += '<input type="hidden" name="platform" value="threads">'
        content += '<button type="submit" class="btn-success">Mark Posted Manually</button>'
        content += '</form>'
    content += '</div>'
    content += '</div>'

    # Telegram Section
    content += '<div class="platform-section platform-card">'
    content += '<div class="section-heading"><h3>Telegram</h3></div>'
    content += f'<pre id="telegram-text">{telegram_esc}</pre>'
    content += '<div class="actions">'
    content += '<button type="button" class="btn" onclick="copyToClipboard(\'telegram-text\')">Copy Telegram Text</button>'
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
    content += '<button type="submit" class="btn-success">Save Content</button>'
    content += '</form>'
    content += '</div>'

    content += '</div>'
    content += '<aside class="workspace-sidebar">'

    # Draft status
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
        content += f'<option value="{status_esc}" {selected}>{status_esc}</option>'
    content += '</select></div>'
    content += '<button type="submit" class="btn-success">Update Status</button>'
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
    content += '</div>'

    content += '</aside>'
    content += '</section>'
    content += '</main>'
    return HTML_TEMPLATE.replace("{content}", content), 200
