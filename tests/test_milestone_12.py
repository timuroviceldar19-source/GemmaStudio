import unittest
import os
import tempfile
import json
import datetime
from studio.models import Draft
import studio.storage as storage
from studio.validators import validate_draft

class TestMilestone12(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        self.old_data_dir = storage.DATA_DIR
        self.old_drafts_file = storage.DRAFTS_FILE
        
        storage.DATA_DIR = self.test_dir.name
        storage.DRAFTS_FILE = os.path.join(self.test_dir.name, "drafts.json")
        storage.init_storage()

    def tearDown(self):
        storage.DATA_DIR = self.old_data_dir
        storage.DRAFTS_FILE = self.old_drafts_file
        self.test_dir.cleanup()

    def test_draft_notes_persistence(self):
        draft = Draft(
            id="test_notes",
            status="draft",
            content_type="ai_tool",
            topic="Test Notes",
            notes="Initial review: needs more hooks."
        )
        storage.save_draft(draft)
        
        retrieved = storage.get_draft("test_notes")
        self.assertEqual(retrieved.notes, "Initial review: needs more hooks.")
        
        # Update notes
        retrieved.notes = "Updated review: hooks are fine now."
        storage.save_draft(retrieved)
        
        updated = storage.get_draft("test_notes")
        self.assertEqual(updated.notes, "Updated review: hooks are fine now.")

    def test_manual_checklist_persistence(self):
        draft = Draft(
            id="test_checklist",
            status="draft",
            content_type="ai_tool",
            topic="Test Checklist",
            manual_checklist={"text_reviewed": True, "hooks_checked": False}
        )
        storage.save_draft(draft)
        
        retrieved = storage.get_draft("test_checklist")
        self.assertEqual(retrieved.manual_checklist["text_reviewed"], True)
        self.assertEqual(retrieved.manual_checklist["hooks_checked"], False)
        
        # Update checklist
        retrieved.manual_checklist["hooks_checked"] = True
        storage.save_draft(retrieved)
        
        updated = storage.get_draft("test_checklist")
        self.assertEqual(updated.manual_checklist["hooks_checked"], True)

    def test_to_dict_includes_new_fields(self):
        draft = Draft(
            id="test_fields",
            status="draft",
            content_type="ai_tool",
            topic="Test Fields",
            notes="Some notes",
            manual_checklist={"item": True}
        )
        d = draft.to_dict()
        self.assertEqual(d["notes"], "Some notes")
        self.assertEqual(d["manual_checklist"], {"item": True})

    def test_from_dict_includes_new_fields(self):
        data = {
            "id": "test_fields",
            "status": "draft",
            "content_type": "ai_tool",
            "topic": "test",
            "notes": "Some notes",
            "manual_checklist": {"item": True},
            "decision_log": [{"timestamp": "2026-05-07T12:00:00", "note": "Test decision"}]
        }
        draft = Draft.from_dict(data)
        self.assertEqual(draft.notes, "Some notes")
        self.assertEqual(draft.manual_checklist, {"item": True})
        self.assertEqual(len(draft.decision_log), 1)
        self.assertEqual(draft.decision_log[0]["note"], "Test decision")

    def test_add_decision(self):
        draft = Draft(
            id="test_decision",
            status="draft",
            content_type="ai_tool",
            topic="test"
        )
        draft.add_decision("Approving for publication", to_status="approved")
        
        self.assertEqual(draft.status, "approved")
        self.assertEqual(len(draft.decision_log), 1)
        self.assertEqual(draft.decision_log[0]["note"], "Approving for publication")
        self.assertEqual(draft.decision_log[0]["from_status"], "draft")
        self.assertEqual(draft.decision_log[0]["to_status"], "approved")
        self.assertIn("timestamp", draft.decision_log[0])

if __name__ == "__main__":
    unittest.main()
