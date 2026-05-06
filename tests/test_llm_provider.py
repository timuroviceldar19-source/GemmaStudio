import json
import os
import unittest
from unittest.mock import patch

from studio.llm_provider import LLMGenerationError, build_prompt, generate_with_llm, parse_json_object


VALID_PACKAGE = {
    "telegram_text": "Telegram",
    "threads_text": "Threads",
    "instagram_caption": "Instagram",
    "hashtags": ["#ai", "#tools"],
    "alt_text": "Alt text",
    "hook_variants": ["Hook 1", "Hook 2", "Hook 3"],
}


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


class TestLLMProvider(unittest.TestCase):
    def test_parse_json_object_accepts_fenced_json(self):
        parsed = parse_json_object("```json\n{\"telegram_text\":\"ok\"}\n```")
        self.assertEqual(parsed, {"telegram_text": "ok"})

    def test_build_prompt_includes_generation_options(self):
        prompt = build_prompt("Topic", "news", "Use verified workflow notes.", {
            "tone": "direct",
            "length": "short",
            "audience": "technical",
            "language": "russian",
        })

        self.assertIn("Brief / angle: Use verified workflow notes.", prompt)
        self.assertIn("Tone: Direct", prompt)
        self.assertIn("Length: Short", prompt)
        self.assertIn("Audience: Technical Users", prompt)
        self.assertIn("Language: Russian", prompt)

    def test_generate_with_llm_rejects_generic_content(self):
        generic_package = dict(VALID_PACKAGE)
        generic_package["telegram_text"] = "Unlock the power of AI and take it to the next level."
        generic_package["threads_text"] = "This is a game changer."
        response_payload = {"choices": [{"message": {"content": json.dumps(generic_package)}}]}

        with patch.dict(os.environ, {
            "LLM_PROVIDER": "custom",
            "LLM_API_KEY": "test-key",
            "LLM_API_URL": "https://example.test/generate",
            "LLM_MODEL": "test-model",
        }, clear=True):
            with self.assertRaisesRegex(LLMGenerationError, "too generic"):
                generate_with_llm("Topic", "news", opener=lambda request, timeout: FakeResponse(response_payload))

    def test_generate_with_llm_requires_configuration(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(LLMGenerationError, "LLM_API_KEY"):
                generate_with_llm("Topic", "news", opener=lambda request, timeout: None)

    def test_generate_with_llm_parses_chat_response(self):
        response_payload = {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(VALID_PACKAGE)
                    }
                }
            ]
        }

        captured = {}

        def fake_opener(request, timeout):
            captured["url"] = request.full_url
            captured["timeout"] = timeout
            captured["auth"] = request.headers.get("Authorization")
            captured["user_agent"] = request.headers.get("User-agent")
            return FakeResponse(response_payload)

        with patch.dict(os.environ, {
            "LLM_PROVIDER": "custom",
            "LLM_API_KEY": "test-key",
            "LLM_API_URL": "https://example.test/generate",
            "LLM_MODEL": "test-model",
            "LLM_TIMEOUT_SECONDS": "7",
        }, clear=True):
            package = generate_with_llm("Topic", "news", opener=fake_opener)

        self.assertEqual(package["telegram_text"], "Telegram")
        self.assertEqual(captured["url"], "https://example.test/generate")
        self.assertEqual(captured["timeout"], 7)
        self.assertEqual(captured["auth"], "Bearer test-key")
        self.assertEqual(captured["user_agent"], "GemmaStudio/0.5.2")

    def test_generate_with_llm_uses_provider_preset_url(self):
        response_payload = {"choices": [{"message": {"content": json.dumps(VALID_PACKAGE)}}]}
        captured = {}

        def fake_opener(request, timeout):
            captured["url"] = request.full_url
            return FakeResponse(response_payload)

        with patch.dict(os.environ, {
            "LLM_PROVIDER": "groq",
            "LLM_API_KEY": "test-key",
            "LLM_MODEL": "test-model",
        }, clear=True):
            generate_with_llm("Topic", "news", opener=fake_opener)

        self.assertEqual(captured["url"], "https://api.groq.com/openai/v1/chat/completions")

    def test_generate_with_llm_rejects_empty_content(self):
        invalid_package = dict(VALID_PACKAGE)
        invalid_package["telegram_text"] = ""
        response_payload = {"choices": [{"message": {"content": json.dumps(invalid_package)}}]}

        with patch.dict(os.environ, {
            "LLM_PROVIDER": "custom",
            "LLM_API_KEY": "test-key",
            "LLM_API_URL": "https://example.test/generate",
            "LLM_MODEL": "test-model",
        }, clear=True):
            with self.assertRaises(LLMGenerationError):
                generate_with_llm("Topic", "news", opener=lambda request, timeout: FakeResponse(response_payload))


if __name__ == "__main__":
    unittest.main()
