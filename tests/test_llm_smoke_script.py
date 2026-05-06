import io
import json
import unittest
from unittest.mock import patch

from scripts.llm_smoke import main
from studio.llm_provider import LLMGenerationError


VALID_PACKAGE = {
    "telegram_text": "Telegram",
    "threads_text": "Threads",
    "instagram_caption": "Instagram",
    "hashtags": ["#ai"],
    "alt_text": "Alt text",
    "hook_variants": ["Hook 1"],
}


class TestLLMSmokeScript(unittest.TestCase):
    def test_main_prints_package_without_saving(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        def fake_generate(topic, content_type, content_brief=None, generation_options=None):
            self.assertEqual(topic, "AI video tools")
            self.assertEqual(content_type, "ai_tool")
            self.assertEqual(content_brief, "Use concrete workflow examples.")
            self.assertEqual(generation_options["tone"], "direct")
            self.assertEqual(generation_options["language"], "russian")
            return VALID_PACKAGE

        with patch("scripts.llm_smoke.load_env_file") as mock_load_env_file:
            code = main(
                [
                    "--topic", "AI video tools",
                    "--content-type", "ai_tool",
                    "--brief", "Use concrete workflow examples.",
                    "--tone", "direct",
                    "--language", "russian",
                ],
                generate_func=fake_generate,
                stdout=stdout,
                stderr=stderr,
            )

        self.assertEqual(code, 0)
        self.assertEqual(json.loads(stdout.getvalue()), VALID_PACKAGE)
        self.assertEqual(stderr.getvalue(), "")
        mock_load_env_file.assert_called_once()

    def test_main_returns_one_on_llm_error(self):
        stdout = io.StringIO()
        stderr = io.StringIO()

        def fake_generate(topic, content_type, content_brief=None, generation_options=None):
            raise LLMGenerationError("missing key")

        code = main(
            ["--topic", "AI video tools", "--content-type", "ai_tool"],
            generate_func=fake_generate,
            stdout=stdout,
            stderr=stderr,
        )

        self.assertEqual(code, 1)
        self.assertEqual(stdout.getvalue(), "")
        self.assertIn("missing key", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
