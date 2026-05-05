import unittest
from unittest.mock import patch

from studio.demo import build_demo_drafts, seed_demo_drafts
from studio.models import Draft


class TestDemo(unittest.TestCase):
    def test_build_demo_drafts(self):
        drafts = build_demo_drafts()
        self.assertEqual(len(drafts), 3)
        self.assertEqual({draft.id for draft in drafts}, {"demo_ai_tool", "demo_tutorial", "demo_news"})
        self.assertEqual({draft.content_type for draft in drafts}, {"ai_tool", "tutorial", "news"})
        for draft in drafts:
            self.assertTrue(draft.topic)
            self.assertTrue(draft.telegram_text)
            self.assertTrue(draft.threads_text)
            self.assertTrue(draft.instagram_caption)
            self.assertEqual(len(draft.hook_variants), 3)

    @patch("studio.demo.save_draft")
    @patch("studio.demo.get_all_drafts")
    def test_seed_demo_drafts_is_idempotent(self, mock_get_all_drafts, mock_save_draft):
        mock_get_all_drafts.return_value = [
            Draft(id="demo_ai_tool", status="draft", content_type="ai_tool", topic="Existing")
        ]

        created_ids = seed_demo_drafts()

        self.assertEqual(created_ids, ["demo_tutorial", "demo_news"])
        self.assertEqual(mock_save_draft.call_count, 2)


if __name__ == "__main__":
    unittest.main()
