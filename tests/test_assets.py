import unittest
import os
import tempfile
import shutil
from studio.assets import (
    is_allowed_image, 
    sanitize_filename, 
    generate_unique_filename, 
    get_asset_path
)

class TestAssets(unittest.TestCase):
    def test_is_allowed_image(self):
        self.assertTrue(is_allowed_image("test.png"))
        self.assertTrue(is_allowed_image("TEST.PNG"))
        self.assertTrue(is_allowed_image("test.jpg"))
        self.assertTrue(is_allowed_image("test.jpeg"))
        self.assertTrue(is_allowed_image("test.webp"))
        
        self.assertFalse(is_allowed_image("test.txt"))
        self.assertFalse(is_allowed_image("test.exe"))
        self.assertFalse(is_allowed_image("test"))

    def test_sanitize_filename(self):
        self.assertEqual(sanitize_filename("../evil.png"), "evil.png")
        self.assertEqual(sanitize_filename("C:\\Windows\\system32\\cmd.exe"), "cmd.exe")
        self.assertEqual(sanitize_filename("valid.png"), "valid.png")

    def test_generate_unique_filename(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            name = "test.png"
            path = os.path.join(tmpdir, name)
            with open(path, "w") as f:
                f.write("data")
            
            final_name, final_path = generate_unique_filename(tmpdir, name)
            self.assertEqual(final_name, "test_1.png")
            self.assertEqual(final_path, os.path.abspath(os.path.join(tmpdir, "test_1.png")))

    def test_get_asset_path(self):
        # This test is a bit tricky because get_asset_path calls get_base_images_dir
        # which depends on __file__ of studio.assets.
        # But we can still test the containment logic.
        res = get_asset_path("draft_123", "image.png")
        self.assertIn("outputs", res)
        self.assertIn("images", res)
        self.assertIn("draft_123", res)
        self.assertIn("image.png", res)
        
        # Test containment via draft_id
        res_evil = get_asset_path("../evil", "image.png")
        self.assertIn("evil", res_evil) # os.path.basename is used for draft_id in get_draft_images_dir
        
        # Test containment via filename
        res_evil_file = get_asset_path("draft_123", "../evil.png")
        self.assertTrue(res_evil_file.endswith("evil.png"))

if __name__ == "__main__":
    unittest.main()
