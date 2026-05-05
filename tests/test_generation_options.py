import unittest

from studio.generation_options import (
    format_generation_options_for_prompt,
    normalize_generation_options,
)


class TestGenerationOptions(unittest.TestCase):
    def test_normalize_generation_options_uses_defaults_for_invalid_values(self):
        options = normalize_generation_options({
            "tone": "direct",
            "length": "bad",
            "audience": "technical",
            "language": "russian",
        })

        self.assertEqual(options["tone"], "direct")
        self.assertEqual(options["length"], "medium")
        self.assertEqual(options["audience"], "technical")
        self.assertEqual(options["language"], "russian")

    def test_format_generation_options_for_prompt_uses_labels(self):
        lines = format_generation_options_for_prompt({
            "tone": "educational",
            "length": "short",
            "audience": "beginners",
            "language": "russian",
        })

        self.assertIn("Tone: Educational", lines)
        self.assertIn("Length: Short", lines)
        self.assertIn("Audience: Beginner Creators", lines)
        self.assertIn("Language: Russian", lines)


if __name__ == "__main__":
    unittest.main()
