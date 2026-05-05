import os
import tempfile
import unittest
from unittest.mock import patch

from studio.config import get_default_generator, load_env_file


class TestConfig(unittest.TestCase):
    def test_load_env_file_does_not_override_existing_values(self):
        with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8") as file:
            file.write("EXISTING_VALUE=from_file\n")
            file.write("NEW_VALUE=loaded\n")
            path = file.name

        try:
            with patch.dict(os.environ, {"EXISTING_VALUE": "from_env"}, clear=False):
                loaded = load_env_file(path)
                self.assertEqual(os.environ["EXISTING_VALUE"], "from_env")
                self.assertEqual(os.environ["NEW_VALUE"], "loaded")
                self.assertEqual(loaded, {"NEW_VALUE": "loaded"})
                del os.environ["NEW_VALUE"]
        finally:
            os.remove(path)

    def test_get_default_generator(self):
        with patch.dict(os.environ, {"GEMMASTUDIO_GENERATOR": "llm"}):
            self.assertEqual(get_default_generator(), "llm")
        with patch.dict(os.environ, {"GEMMASTUDIO_GENERATOR": "unknown"}):
            self.assertEqual(get_default_generator(), "deterministic")


if __name__ == "__main__":
    unittest.main()
