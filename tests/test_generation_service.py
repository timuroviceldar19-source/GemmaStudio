import unittest
from unittest.mock import patch

from studio.generation_service import generate_content_package, normalize_generator_name


VALID_PACKAGE = {
    "telegram_text": "Telegram",
    "threads_text": "Threads",
    "instagram_caption": "Instagram",
    "hashtags": ["#ai"],
    "alt_text": "Alt text",
    "hook_variants": ["Hook 1"],
}


class TestGenerationService(unittest.TestCase):
    def test_normalize_generator_name(self):
        self.assertEqual(normalize_generator_name("llm"), "llm")
        self.assertEqual(normalize_generator_name("bad"), "deterministic")

    def test_generate_content_package_uses_deterministic_default(self):
        package = generate_content_package("Topic", "news", generator_name="deterministic")
        self.assertTrue(package["telegram_text"])
        self.assertTrue(package["hashtags"])

    @patch("studio.generation_service.generate_with_llm")
    def test_generate_content_package_uses_llm_provider(self, mock_generate_with_llm):
        mock_generate_with_llm.return_value = VALID_PACKAGE
        package = generate_content_package(
            "Topic",
            "news",
            generator_name="llm",
            generation_options={"tone": "direct"},
            content_brief="Concrete angle",
        )
        self.assertEqual(package["telegram_text"], "Telegram")
        mock_generate_with_llm.assert_called_once_with(
            "Topic",
            "news",
            content_brief="Concrete angle",
            generation_options={
                "tone": "direct",
                "length": "medium",
                "audience": "creators",
                "language": "english",
            },
        )


if __name__ == "__main__":
    unittest.main()
