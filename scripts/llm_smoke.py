import argparse
import json
import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from studio.config import load_env_file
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
    return parser


def main(argv=None, generate_func=generate_with_llm, stdout=None, stderr=None):
    stdout = stdout or sys.stdout
    stderr = stderr or sys.stderr
    parser = build_parser()
    args = parser.parse_args(argv)

    load_env_file()

    try:
        package = generate_func(args.topic, args.content_type)
    except LLMGenerationError as exc:
        print(f"LLM smoke failed: {exc}", file=stderr)
        return 1

    print(json.dumps(package, indent=2, ensure_ascii=False), file=stdout)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
