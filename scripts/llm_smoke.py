import argparse
import json
import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from studio.config import load_env_file
from studio.generation_options import (
    DEFAULT_GENERATION_OPTIONS,
    get_generation_option_choices,
    get_generation_option_fields,
)
from studio.llm_provider import LLMGenerationError, generate_with_llm


def build_parser():
    parser = argparse.ArgumentParser(
        description="Smoke-test GemmaStudio LLM generation without saving a draft."
    )
    parser.add_argument("--topic", required=True, help="Topic to generate a package for.")
    parser.add_argument(
        "--content-type",
        required=True,
        choices=["ai_tool", "tutorial", "news"],
        help="Content type to generate.",
    )
    parser.add_argument(
        "--brief",
        default="",
        help="Optional concrete brief, angle, facts, or audience context.",
    )
    for field in get_generation_option_fields():
        parser.add_argument(
            f"--{field.replace('_', '-')}",
            default=DEFAULT_GENERATION_OPTIONS[field],
            choices=[value for value, _label in get_generation_option_choices(field)],
            help=f"Prompt control: {field.replace('_', ' ')}.",
        )
    return parser


def main(argv=None, generate_func=generate_with_llm, stdout=None, stderr=None):
    stdout = stdout or sys.stdout
    stderr = stderr or sys.stderr
    parser = build_parser()
    args = parser.parse_args(argv)

    load_env_file()
    generation_options = {field: getattr(args, field) for field in get_generation_option_fields()}

    try:
        package = generate_func(
            args.topic,
            args.content_type,
            content_brief=args.brief,
            generation_options=generation_options,
        )
    except LLMGenerationError as exc:
        print(f"LLM smoke failed: {exc}", file=stderr)
        return 1

    print(json.dumps(package, indent=2, ensure_ascii=False), file=stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
