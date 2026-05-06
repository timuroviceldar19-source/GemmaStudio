import unittest
import os
import tempfile
import json
import studio.storage as storage
from studio.models import Draft

class TestStorage(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        self.old_data_dir = storage.DATA_DIR
        self.old_drafts_file = storage.DRAFTS_FILE
        
        storage.DATA_DIR = self.test_dir.name
        storage.DRAFTS_FILE = os.path.join(self.test_dir.name, "drafts.json")

    def tearDown(self):
        storage.DATA_DIR = self.old_data_dir
        storage.DRAFTS_FILE = self.old_drafts_file
        self.test_dir.cleanup()

    def test_init_storage(self):
        storage.init_storage()
        self.assertTrue(os.path.exists(storage.DRAFTS_FILE))
        with open(storage.DRAFTS_FILE, "r") as f:
            self.assertEqual(json.load(f), [])

    def test_save_and_get_draft(self):
        draft = Draft(
            id="draft_1",
            status="draft",
            content_type="ai_tool",
            topic="Test"
        )
        storage.save_draft(draft)
        
        retrieved = storage.get_draft("draft_1")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.topic, "Test")

    def test_update_draft(self):
        draft = Draft(
            id="draft_1",
            status="draft",
            content_type="ai_tool",
            topic="Original"
        )
        storage.save_draft(draft)
        
        draft.topic = "Updated"
        storage.save_draft(draft)
        
        all_drafts = storage.get_all_drafts()
        self.assertEqual(len(all_drafts), 1)
        self.assertEqual(all_drafts[0].topic, "Updated")

    def test_loads_legacy_draft_without_generated_by(self):
        storage.init_storage()
        legacy = {
            "id": "draft_legacy",
            "status": "draft",
            "content_type": "ai_tool",
            "topic": "Legacy"
        }
        with open(storage.DRAFTS_FILE, "w", encoding="utf-8") as file:
            json.dump([legacy], file)

        retrieved = storage.get_draft("draft_legacy")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.content_brief, "")
        self.assertEqual(retrieved.generated_by, "unknown")
        self.assertEqual(retrieved.generation_options, {})
        self.assertEqual(retrieved.quality_check["status"], "not_checked")

if __name__ == "__main__":
    unittest.main()
