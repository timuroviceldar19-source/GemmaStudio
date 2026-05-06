from dataclasses import dataclass, field, fields
from datetime import datetime
from typing import List, Dict, Any

ALLOWED_STATUSES = [
    "draft",
    "approved",
    "ready",
    "posted_manually",
    "archived",
    "needs_revision"
]

@dataclass
class Draft:
    id: str
    status: str
    content_type: str
    topic: str
    content_brief: str = ""
    generated_by: str = "unknown"
    generation_options: Dict[str, str] = field(default_factory=dict)
    quality_check: Dict[str, Any] = field(default_factory=lambda: {
        "status": "not_checked",
        "issues": [],
        "checked_at": "",
    })
    telegram_text: str = ""
    threads_text: str = ""
    instagram_caption: str = ""
    hashtags: List[str] = field(default_factory=list)
    alt_text: str = ""
    hook_variants: List[str] = field(default_factory=list)
    assets: List[Dict[str, str]] = field(default_factory=list)
    manual_posting: Dict[str, Any] = field(default_factory=lambda: {
        "instagram": {"status": "not_posted", "url": ""},
        "threads": {"status": "not_posted", "url": ""}
    })
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    def to_dict(self):
        return {
            "id": self.id,
            "status": self.status,
            "content_type": self.content_type,
            "topic": self.topic,
            "content_brief": self.content_brief,
            "generated_by": self.generated_by,
            "generation_options": self.generation_options,
            "quality_check": self.quality_check,
            "telegram_text": self.telegram_text,
            "threads_text": self.threads_text,
            "instagram_caption": self.instagram_caption,
            "hashtags": self.hashtags,
            "alt_text": self.alt_text,
            "hook_variants": self.hook_variants,
            "assets": self.assets,
            "manual_posting": self.manual_posting,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }
        
    @classmethod
    def from_dict(cls, data):
        known_fields = {field.name for field in fields(cls)}
        values = {key: value for key, value in data.items() if key in known_fields}
        return cls(**values)
