import unittest
import os
import zipfile
import json
import tempfile
from unittest.mock import patch
from studio.exporter import export_draft_package, get_export_path, sanitize_export_filename
from studio.models import Draft

class TestExporter(unittest.TestCase):
    def setUp(self):
        self.draft = Draft(
            id="draft_test_export",
            status="draft",
            content_type="news",
            topic="Test Topic",
            telegram_text="Telegram",
            threads_text="Threads",
            instagram_caption="Insta",
            hashtags=["#test"],
            alt_text="Alt",
            hook_variants=["Hook1"]
        )

    @patch('studio.exporter.get_draft')
    @patch('studio.exporter.get_exports_dir')
    def test_export_draft_package(self, mock_get_exports_dir, mock_get_draft):
        mock_get_draft.return_value = self.draft
        
        with tempfile.TemporaryDirectory() as temp_dir:
            mock_get_exports_dir.return_value = temp_dir
            
            zip_path = export_draft_package("draft_test_export")
            
            self.assertIsNotNone(zip_path)
            self.assertTrue(os.path.exists(zip_path))
            self.assertEqual(os.path.dirname(zip_path), temp_dir)
            
            with zipfile.ZipFile(zip_path, 'r') as zipf:
                files = zipf.namelist()
                self.assertIn("telegram.txt", files)
                self.assertIn("metadata.json", files)
                
                metadata_str = zipf.read("metadata.json").decode('utf-8')
                metadata = json.loads(metadata_str)
                self.assertEqual(metadata["id"], "draft_test_export")
                self.assertEqual(metadata["telegram_text"], "Telegram")
                
                telegram_content = zipf.read("telegram.txt").decode('utf-8')
                self.assertEqual(telegram_content, "Telegram")
                
    @patch('studio.exporter.get_draft')
    @patch('studio.exporter.get_exports_dir')
    @patch('studio.assets.get_asset_path')
    @patch('os.path.exists')
    def test_export_draft_with_assets_sanitization(self, mock_exists, mock_get_asset_path, mock_get_exports_dir, mock_get_draft):
        # Create a draft with traversal in its ID and an asset with a nested path
        traversal_draft = Draft(
            id="../sneaky/draft_id\r\n\"",
            status="draft",
            content_type="news",
            topic="Sneaky",
            assets=[{"kind": "image", "filename": "evil/../nested/image.jpg"}]
        )
        mock_get_draft.return_value = traversal_draft
        mock_get_asset_path.return_value = "/fake/path/to/evil/../nested/image.jpg"
        mock_exists.return_value = True

        with tempfile.TemporaryDirectory() as temp_dir:
            mock_get_exports_dir.return_value = temp_dir
            
            # To mock zipf.write reading from a real file, we'll patch zipfile.ZipFile.write
            with patch('zipfile.ZipFile.write') as mock_zip_write:
                zip_path = export_draft_package("../sneaky/draft_id\r\n\"")
                
                # Check that the draft_id was sanitized for the zip filename
                self.assertIsNotNone(zip_path)
                expected_filename = "draft_id.zip"
                self.assertEqual(os.path.basename(zip_path), expected_filename)
                
                # Check that the asset filename was sanitized when added to the zip
                mock_zip_write.assert_called_once()
                args, kwargs = mock_zip_write.call_args
                self.assertEqual(kwargs['arcname'], 'assets/image.jpg')
                
    @patch('studio.exporter.get_draft')
    def test_export_draft_not_found(self, mock_get_draft):
        mock_get_draft.return_value = None
        result = export_draft_package("nonexistent")
        self.assertIsNone(result)

    def test_get_export_path_windows_drive(self):
        path = get_export_path("D:\\foo")
        self.assertIsNotNone(path)
        self.assertTrue(path.endswith("foo.zip"))

    def test_sanitize_export_filename_strict(self):
        self.assertEqual(sanitize_export_filename("my-draft_123.test"), "my-draft_123.test")
        self.assertEqual(sanitize_export_filename("C:\\Windows\\System32\\cmd.exe"), "cmd.exe")
        self.assertEqual(sanitize_export_filename("draft:123/../../foo"), "foo")
        self.assertEqual(sanitize_export_filename("draft\r\n123\"'"), "draft123")
        self.assertIsNone(sanitize_export_filename(""))
        self.assertIsNone(sanitize_export_filename("!@#$%^&*()"))
        self.assertIsNone(sanitize_export_filename("\r\n"))
        self.assertIsNone(sanitize_export_filename("/"))
        self.assertIsNone(sanitize_export_filename(".."))

from app import GemmaStudioHandler

class TestAppExports(unittest.TestCase):
    def test_exports_windows_drive_containment(self):
        handler = GemmaStudioHandler.__new__(GemmaStudioHandler)
        handler.path = "/exports/D:%5Cfoo.zip"
        handler.responses = []
        
        def mock_send_response(code, message=None):
            handler.responses.append(code)
            
        def mock_end_headers(): pass
        def mock_send_header(k, v): pass
        
        handler.send_response = mock_send_response
        handler.end_headers = mock_end_headers
        handler.send_header = mock_send_header
        
        handler.do_GET()
        
        self.assertIn(404, handler.responses)

if __name__ == '__main__':
    unittest.main()
