import unittest
from unittest.mock import patch

from studio.draft_factory import DraftCreationError, create_draft_from_topic, regenerate_draft_content
from studio.generation_service import GenerationServiceError
from studio.models import Draft


VALID_PACKAGE = {
    "telegram_text": "Telegram",
    "threads_text": "Threads",
    "instagram_caption": "Instagram",
    "hashtags": ["#ai"],
    "alt_text": "Alt text",
    "hook_variants": ["Hook 1"],
}


class TestDraftFactory(unittest.TestCase):
    @patch("studio.draft_factory.save_draft")
    @patch("studio.draft_factory.generate_content_package")
    def test_create_draft_from_topic_saves_valid_draft(self, mock_generate, mock_save):
        mock_generate.return_value = VALID_PACKAGE
        draft = create_draft_from_topic(
            "Topic",
            "news",
            generator_name="llm",
            generation_options={"tone": "direct", "language": "russian"},
            content_brief="Use source notes.",
            draft_id="draft_test",
        )

        self.assertEqual(draft.id, "draft_test")
        self.assertEqual(draft.telegram_text, "Telegram")
        self.assertEqual(draft.generated_by, "llm")
        self.assertEqual(draft.content_brief, "Use source notes.")
        self.assertEqual(draft.generation_options["tone"], "direct")
        self.assertEqual(draft.generation_options["language"], "russian")
        mock_save.assert_called_once_with(draft)

    @patch("studio.draft_factory.save_draft")
    @patch("studio.draft_factory.generate_content_package")
    def test_create_draft_from_topic_does_not_save_generation_failures(self, mock_generate, mock_save):
        mock_generate.side_effect = GenerationServiceError("provider failed")

        with self.assertRaises(DraftCreationError):
            create_draft_from_topic("Topic", "news", generator_name="llm", draft_id="draft_test")

        mock_save.assert_not_called()

    @patch("studio.draft_factory.save_draft")
    @patch("studio.draft_factory.generate_content_package")
    @patch("studio.draft_factory.get_draft")
    def test_regenerate_draft_content_preserves_state_and_updates_source(self, mock_get, mock_generate, mock_save):
        draft = Draft(
            id="draft_test",
            status="approved",
            content_type="ai_tool",
            topic="Topic",
            generated_by="deterministic",
            assets=[{"kind": "image", "filename": "image.png"}],
            manual_posting={
                "instagram": {"status": "posted_manually", "url": ""},
                "threads": {"status": "not_posted", "url": ""},
            },
        )
        mock_get.return_value = draft
        mock_generate.return_value = VALID_PACKAGE

        updated = regenerate_draft_content(
            "draft_test",
            generator_name="llm",
            generation_options={"tone": "educational", "length": "long"},
            content_brief="Updated brief",
        )

        self.assertEqual(updated.generated_by, "llm")
        self.assertEqual(updated.content_brief, "Updated brief")
        self.assertEqual(updated.generation_options["tone"], "educational")
        self.assertEqual(updated.generation_options["length"], "long")
        self.assertEqual(updated.telegram_text, "Telegram")
        self.assertEqual(updated.status, "approved")
        self.assertEqual(updated.assets, [{"kind": "image", "filename": "image.png"}])
        self.assertEqual(updated.manual_posting["instagram"]["status"], "posted_manually")
        mock_save.assert_called_once_with(updated)


if __name__ == "__main__":
    unittest.main()
