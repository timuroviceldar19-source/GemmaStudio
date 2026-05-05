LLM_PROVIDER_URLS = {
    "openai": "https://api.openai.com/v1/chat/completions",
    "groq": "https://api.groq.com/openai/v1/chat/completions",
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
}


def normalize_llm_provider(provider):
    value = str(provider or "custom").strip().lower()
    if value in LLM_PROVIDER_URLS or value == "custom":
        return value
    return "custom"


def resolve_llm_api_url(provider, custom_url=""):
    selected = normalize_llm_provider(provider)
    if selected == "custom":
        return str(custom_url or "").strip()
    return LLM_PROVIDER_URLS[selected]
