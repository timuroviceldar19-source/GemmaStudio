from studio.config import get_default_generator
from studio.content_validation import validate_generated_package
from studio.generation_options import normalize_generation_options
from studio.generator import generate_package
from studio.llm_provider import generate_with_llm


class GenerationServiceError(Exception):
    pass


def normalize_generator_name(generator_name=None):
    value = (generator_name or get_default_generator() or "deterministic").strip().lower()
    if value not in {"deterministic", "llm"}:
        return "deterministic"
    return value


def generate_content_package(topic, content_type, generator_name=None, generation_options=None, content_brief=None):
    selected = normalize_generator_name(generator_name)
    normalized_options = normalize_generation_options(generation_options)
    try:
        if selected == "llm":
            package = generate_with_llm(
                topic,
                content_type,
                content_brief=content_brief,
                generation_options=normalized_options,
            )
        else:
            package = generate_package(topic, content_type)
        return validate_generated_package(package)
    except Exception as exc:
        raise GenerationServiceError(str(exc)) from exc
