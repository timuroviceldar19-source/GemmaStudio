import unittest

from studio.content_validation import validate_generated_package


class TestContentValidation(unittest.TestCase):
    def test_validate_generated_package_normalizes_values(self):
        package = validate_generated_package({
            "telegram_text": " Telegram ",
            "threads_text": "Threads",
            "instagram_caption": "Instagram",
            "hashtags": "#ai, #tools",
            "alt_text": "Alt text",
            "hook_variants": [" Hook 1 ", "Hook 2"],
        })

        self.assertEqual(package["telegram_text"], "Telegram")
        self.assertEqual(package["hashtags"], ["#ai", "#tools"])
        self.assertEqual(package["hook_variants"], ["Hook 1", "Hook 2"])

    def test_validate_generated_package_adds_missing_hash_prefixes(self):
        package = validate_generated_package({
            "telegram_text": "Telegram",
            "threads_text": "Threads",
            "instagram_caption": "Instagram",
            "hashtags": ["ai", "#tools", "short-video", "bad!"],
            "alt_text": "Alt text",
            "hook_variants": ["Hook"],
        })

        self.assertEqual(package["hashtags"], ["#ai", "#tools", "#shortvideo", "#bad"])

    def test_validate_generated_package_rejects_empty_required_fields(self):
        with self.assertRaises(ValueError):
            validate_generated_package({
                "telegram_text": "",
                "threads_text": "Threads",
                "instagram_caption": "Instagram",
                "hashtags": ["#ai"],
                "alt_text": "Alt text",
                "hook_variants": ["Hook"],
            })

    def test_validate_generated_package_rejects_empty_lists(self):
        with self.assertRaises(ValueError):
            validate_generated_package({
                "telegram_text": "Telegram",
                "threads_text": "Threads",
                "instagram_caption": "Instagram",
                "hashtags": [],
                "alt_text": "Alt text",
                "hook_variants": ["Hook"],
            })

    def test_validate_generated_package_rejects_serialized_text_objects(self):
        with self.assertRaisesRegex(ValueError, "plain text"):
            validate_generated_package({
                "telegram_text": "{'title': 'Bad', 'text': ['Nested']}",
                "threads_text": "Threads",
                "instagram_caption": "Instagram",
                "hashtags": ["#ai"],
                "alt_text": "Alt text",
                "hook_variants": ["Hook"],
            })


if __name__ == "__main__":
    unittest.main()
