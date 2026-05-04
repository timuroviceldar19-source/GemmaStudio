import os
import zipfile
import json
import re
from studio.storage import get_draft
import studio.assets as assets

def get_exports_dir():
    return os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(__file__)), "exports"))

def sanitize_export_filename(draft_id):
    if not draft_id:
        return None
    temp_id = str(draft_id).replace('\\', '/').split('/')[-1]
    safe_id = re.sub(r'[^a-zA-Z0-9_\-\.]', '', temp_id)
    safe_id = safe_id.lstrip('.')
    if not safe_id:
        return None
    return safe_id

def export_filename_for_draft(draft_id):
    safe_id = sanitize_export_filename(draft_id)
    if not safe_id:
        return None
    return f"{safe_id}.zip"

def is_within_directory(base_dir, target_path):
    try:
        return os.path.commonpath([base_dir, target_path]) == base_dir
    except ValueError:
        return False

def get_export_path(draft_id):
    exports_dir = get_exports_dir()
    zip_filename = export_filename_for_draft(draft_id)
    if not zip_filename:
        return None
    filepath = os.path.abspath(os.path.join(exports_dir, zip_filename))
    if not is_within_directory(exports_dir, filepath):
        return None
    return filepath

def export_draft_package(draft_id):
    draft = get_draft(draft_id)
    if not draft:
        return None

    exports_dir = get_exports_dir()
    os.makedirs(exports_dir, exist_ok=True)
    
    # Ensure .gitkeep is there if directory is newly created, so git tracks it
    gitkeep_path = os.path.join(exports_dir, ".gitkeep")
    if not os.path.exists(gitkeep_path):
        with open(gitkeep_path, 'w') as f:
            pass

    zip_filepath = get_export_path(draft_id)
    if not zip_filepath:
        return None

    with zipfile.ZipFile(zip_filepath, 'w', zipfile.ZIP_DEFLATED) as zipf:
        zipf.writestr("telegram.txt", draft.telegram_text or "")
        zipf.writestr("threads.txt", draft.threads_text or "")
        zipf.writestr("instagram_caption.txt", draft.instagram_caption or "")
        zipf.writestr("hashtags.txt", " ".join(draft.hashtags) if draft.hashtags else "")
        zipf.writestr("alt_text.txt", draft.alt_text or "")
        zipf.writestr("hooks.txt", "\n".join(draft.hook_variants) if draft.hook_variants else "")
        
        # Serialize draft model to dict
        draft_dict = {
            "id": draft.id,
            "status": draft.status,
            "content_type": draft.content_type,
            "topic": draft.topic,
            "telegram_text": draft.telegram_text,
            "threads_text": draft.threads_text,
            "instagram_caption": draft.instagram_caption,
            "hashtags": draft.hashtags,
            "alt_text": draft.alt_text,
            "hook_variants": draft.hook_variants,
            "manual_posting": draft.manual_posting,
            "assets": draft.assets,
            "created_at": draft.created_at,
            "updated_at": draft.updated_at
        }
        zipf.writestr("metadata.json", json.dumps(draft_dict, indent=2))

        # Include image assets
        if getattr(draft, 'assets', None):
            for asset in draft.assets:
                if isinstance(asset, dict) and asset.get('kind') == 'image':
                    filename = asset.get('filename')
                    if filename:
                        asset_filepath = assets.get_asset_path(draft_id, filename)
                        if asset_filepath and os.path.exists(asset_filepath):
                            safe_asset_name = os.path.basename(filename.replace('\\', '/'))
                            zipf.write(asset_filepath, arcname=f"assets/{safe_asset_name}")

    return zip_filepath
