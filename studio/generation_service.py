from studio.config import get_default_generator
from studio.content_validation import validate_generated_package
from studio.generator import generate_package
from studio.llm_provider import generate_with_llm


class GenerationServiceError(Exception):
    pass


def normalize_generator_name(generator_name=None):
    value = (generator_name or get_default_generator() or "deterministic").strip().lower()
    if value not in {"deterministic", "llm"}:
        return "deterministic"
    return value


def generate_content_package(topic, content_type, generator_name=None):
    selected = normalize_generator_name(generator_name)
    try:
        if selected == "llm":
            package = generate_with_llm(topic, content_type)
        else:
            package = generate_package(topic, content_type)
        return validate_generated_package(package)
    except Exception as exc:
        raise GenerationServiceError(str(exc)) from exc
