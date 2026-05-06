import json
import urllib.error
import urllib.request

from studio.config import get_config_value
from studio.content_validation import validate_generated_package
from studio.generation_options import format_generation_options_for_prompt
from studio.llm_presets import normalize_llm_provider, resolve_llm_api_url
from studio.quality import find_generic_phrases


class LLMGenerationError(Exception):
    pass


USER_AGENT = "GemmaStudio/0.5.2"


SYSTEM_PROMPT = """You are a practical social content editor.
Return only valid JSON with these keys:
telegram_text, threads_text, instagram_caption, hashtags, alt_text, hook_variants.
hashtags must be a JSON array of strings.
hook_variants must be a JSON array of strings.
All values must be plain strings or string arrays. Never return nested JSON, markdown, bullet objects, or Python-like dictionaries inside a text field.
Do not include publishing instructions or automation steps.

Quality rules:
- Be concrete and useful, not motivational.
- Do not invent news, numbers, features, prices, dates, user counts, or claims that are not in the topic or brief.
- If the brief is thin, say what the audience can do with the topic instead of pretending there are facts.
- Avoid generic hype phrases like "revolutionize", "unlock the power", "take it to the next level", "game changer", and "massive shift".
- Do not ask for comments, likes, follows, or engagement bait.
- Keep platform texts distinct instead of repeating the same sentence."""


def normalize_content_brief(content_brief=None):
    return str(content_brief or "").strip()


def build_prompt(topic, content_type, content_brief=None, generation_options=None):
    option_lines = "\n".join(format_generation_options_for_prompt(generation_options))
    brief = normalize_content_brief(content_brief)
    brief_line = brief if brief else "No extra brief provided. Stay conservative and avoid unsupported claims."
    return (
        f"Topic: {topic.strip()}\n"
        f"Brief / angle: {brief_line}\n"
        f"Content type: {content_type.strip()}\n"
        f"{option_lines}\n\n"
        "Create a ready-to-edit package for Telegram, Threads, and Instagram.\n"
        "Telegram: useful summary, 2-4 short paragraphs.\n"
        "Threads: one sharp thought, under 500 characters, no fake urgency.\n"
        "Instagram caption: concise caption with a clear angle, no engagement bait.\n"
        "Hashtags: 4-8 relevant tags.\n"
        "Alt text: describe the expected visual plainly.\n"
        "Hooks: three specific alternatives tied to the workflow or audience problem, no vague promises.\n"
        "If Language is Russian, translate all ordinary words into Russian and avoid English filler like rough idea."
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


def ensure_not_too_generic(package):
    combined = " ".join([
        package.get("telegram_text", ""),
        package.get("threads_text", ""),
        package.get("instagram_caption", ""),
        " ".join(package.get("hook_variants", [])),
    ])
    hits = find_generic_phrases(combined)
    if hits:
        raise LLMGenerationError(
            "LLM response was too generic. Add a stronger brief or use a higher quality model."
        )


def generate_with_llm(topic, content_type, content_brief=None, generation_options=None, opener=None):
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
            {"role": "user", "content": build_prompt(topic, content_type, content_brief, generation_options)},
        ],
        "temperature": 0.55,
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
        validated = validate_generated_package(package)
        ensure_not_too_generic(validated)
        return validated
    except ValueError as exc:
        raise LLMGenerationError(str(exc)) from exc
