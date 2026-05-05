import os


PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
ENV_FILE = os.path.join(PROJECT_ROOT, ".env")


def load_env_file(path=ENV_FILE):
    if not os.path.isfile(path):
        return {}

    loaded = {}
    with open(path, "r", encoding="utf-8") as file:
        for raw_line in file:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if not key or key in os.environ:
                continue
            os.environ[key] = value
            loaded[key] = value
    return loaded


def get_config_value(name, default=""):
    return os.environ.get(name, default).strip()


def get_default_generator():
    value = get_config_value("GEMMASTUDIO_GENERATOR", "deterministic").lower()
    if value not in {"deterministic", "llm"}:
        return "deterministic"
    return value
