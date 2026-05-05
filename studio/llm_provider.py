import json
import urllib.error
import urllib.request

from studio.config import get_config_value
from studio.content_validation import validate_generated_package
from studio.generation_options import format_generation_options_for_prompt
from studio.llm_presets import normalize_llm_provider, resolve_llm_api_url


class LLMGenerationError(Exception):
    pass


USER_AGENT = "GemmaStudio/0.5.2"


SYSTEM_PROMPT = """You generate safe social media draft packages.
Return only valid JSON with these keys:
telegram_text, threads_text, instagram_caption, hashtags, alt_text, hook_variants.
hashtags must be a JSON array of strings.
hook_variants must be a JSON array of strings.
Do not include publishing instructions or automation steps."""


def build_prompt(topic, content_type, generation_options=None):
    option_lines = "\n".join(format_generation_options_for_prompt(generation_options))
    return (
        f"Topic: {topic.strip()}\n"
        f"Content type: {content_type.strip()}\n"
        f"{option_lines}\n\n"
        "Create a concise package for Telegram, Threads, and Instagram. "
        "Include useful hashtags, accessibility-focused alt text, and three hook variants."
    )


def strip_json_fence(text):
    stripped = str(text or "").strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        stripped = "\n".join(lines).strip()
    return stripped


def parse_json_object(text):
    stripped = strip_json_fence(text)
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        start = stripped.find("{")
        end = stripped.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise LLMGenerationError("LLM response did not contain a JSON object.")
        try:
            return json.loads(stripped[start:end + 1])
        except json.JSONDecodeError as exc:
            raise LLMGenerationError("LLM response JSON could not be parsed.") from exc


def extract_message_content(response_data):
    if all(key in response_data for key in ["telegram_text", "threads_text", "instagram_caption"]):
        return json.dumps(response_data)

    choices = response_data.get("choices")
    if not isinstance(choices, list) or not choices:
        raise LLMGenerationError("LLM response did not include choices.")

    first = choices[0]
    if not isinstance(first, dict):
        raise LLMGenerationError("LLM response choice was invalid.")

    message = first.get("message", {})
    if isinstance(message, dict) and message.get("content"):
        return message["content"]
    if first.get("text"):
        return first["text"]

    raise LLMGenerationError("LLM response did not include content.")


def generate_with_llm(topic, content_type, generation_options=None, opener=None):
    api_key = get_config_value("LLM_API_KEY")
    provider = normalize_llm_provider(get_config_value("LLM_PROVIDER", "custom"))
    api_url = resolve_llm_api_url(provider, get_config_value("LLM_API_URL"))
    model = get_config_value("LLM_MODEL")
    try:
        timeout = int(get_config_value("LLM_TIMEOUT_SECONDS", "30"))
    except ValueError:
        timeout = 30

    missing = []
    if not api_key:
        missing.append("LLM_API_KEY")
    if not api_url:
        missing.append("LLM_API_URL")
    if not model:
        missing.append("LLM_MODEL")
    if missing:
        raise LLMGenerationError("Missing LLM configuration: " + ", ".join(missing) + ".")

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_prompt(topic, content_type, generation_options)},
        ],
        "temperature": 0.7,
        "response_format": {"type": "json_object"},
    }
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        api_url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )

    open_request = opener or urllib.request.urlopen
    try:
        with open_request(request, timeout=timeout) as response:
            raw_body = response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        raise LLMGenerationError(f"LLM request failed with HTTP {exc.code}.") from exc
    except urllib.error.URLError as exc:
        raise LLMGenerationError("LLM request failed before receiving a response.") from exc

    try:
        response_data = json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise LLMGenerationError("LLM response was not valid JSON.") from exc

    content = extract_message_content(response_data)
    package = parse_json_object(content)
    try:
        return validate_generated_package(package)
    except ValueError as exc:
        raise LLMGenerationError(str(exc)) from exc
