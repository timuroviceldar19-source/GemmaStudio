import unittest
from unittest.mock import patch

from studio.draft_factory import DraftCreationError, create_draft_from_topic
from studio.generation_service import GenerationServiceError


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
        draft = create_draft_from_topic("Topic", "news", generator_name="llm", draft_id="draft_test")

        self.assertEqual(draft.id, "draft_test")
        self.assertEqual(draft.telegram_text, "Telegram")
        mock_save.assert_called_once_with(draft)

    @patch("studio.draft_factory.save_draft")
    @patch("studio.draft_factory.generate_content_package")
    def test_create_draft_from_topic_does_not_save_generation_failures(self, mock_generate, mock_save):
        mock_generate.side_effect = GenerationServiceError("provider failed")

        with self.assertRaises(DraftCreationError):
            create_draft_from_topic("Topic", "news", generator_name="llm", draft_id="draft_test")

        mock_save.assert_not_called()


if __name__ == "__main__":
    unittest.main()
