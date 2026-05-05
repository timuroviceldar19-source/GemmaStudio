import unittest

from studio.llm_presets import normalize_llm_provider, resolve_llm_api_url


class TestLLMPresets(unittest.TestCase):
    def test_normalize_llm_provider(self):
        self.assertEqual(normalize_llm_provider("OpenAI"), "openai")
        self.assertEqual(normalize_llm_provider("groq"), "groq")
        self.assertEqual(normalize_llm_provider("openrouter"), "openrouter")
        self.assertEqual(normalize_llm_provider("unknown"), "custom")

    def test_resolve_llm_api_url_presets(self):
        self.assertEqual(resolve_llm_api_url("openai"), "https://api.openai.com/v1/chat/completions")
        self.assertEqual(resolve_llm_api_url("groq"), "https://api.groq.com/openai/v1/chat/completions")
        self.assertEqual(resolve_llm_api_url("openrouter"), "https://openrouter.ai/api/v1/chat/completions")

    def test_resolve_llm_api_url_custom(self):
        self.assertEqual(resolve_llm_api_url("custom", "https://example.test/chat"), "https://example.test/chat")
        self.assertEqual(resolve_llm_api_url("unknown", "https://example.test/chat"), "https://example.test/chat")


if __name__ == "__main__":
    unittest.main()
