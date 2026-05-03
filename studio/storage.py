import json
import os
import tempfile
from .models import Draft
from .validators import validate_draft

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
DRAFTS_FILE = os.path.join(DATA_DIR, "drafts.json")

def init_storage():
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(DRAFTS_FILE):
        with open(DRAFTS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)

def get_all_drafts() -> list[Draft]:
    init_storage()
    with open(DRAFTS_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return [Draft.from_dict(d) for d in data]

def get_draft(draft_id: str) -> Draft | None:
    drafts = get_all_drafts()
    for d in drafts:
        if d.id == draft_id:
            return d
    return None

def save_draft(draft: Draft):
    errors = validate_draft(draft.to_dict())
    if errors:
        raise ValueError(f"Validation failed: {errors}")
        
    drafts = get_all_drafts()
    updated = False
    for i, d in enumerate(drafts):
        if d.id == draft.id:
            drafts[i] = draft
            updated = True
            break
    if not updated:
        drafts.append(draft)
        
    # Atomic write
    fd, temp_path = tempfile.mkstemp(dir=DATA_DIR)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump([d.to_dict() for d in drafts], f, indent=2)
    os.replace(temp_path, DRAFTS_FILE)
