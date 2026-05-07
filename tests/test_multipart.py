import unittest
import io
from studio.multipart import parse_multipart

class TestMultipartParser(unittest.TestCase):
    def test_parse_simple_form(self):
        boundary = "v2_5b248a3d-4c3e-4f3a-8b3d-4c3e4f3a8b3d"
        body = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="draft_id"\r\n\r\n'
            "test_draft\r\n"
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="asset_file"; filename="test.txt"\r\n'
            "Content-Type: text/plain\r\n\r\n"
            "hello world\r\n"
            f"--{boundary}--\r\n"
        ).encode('utf-8')
        
        headers = {
            'Content-Type': f'multipart/form-data; boundary={boundary}',
            'Content-Length': str(len(body))
        }
        
        fp = io.BytesIO(body)
        form = parse_multipart(fp, headers)
        
        self.assertIn("draft_id", form)
        self.assertEqual(form.getvalue("draft_id"), "test_draft")
        
        self.assertIn("asset_file", form)
        file_part = form["asset_file"]
        self.assertEqual(file_part.filename, "test.txt")
        self.assertEqual(file_part.content, b"hello world")
        self.assertEqual(file_part.file.read(), b"hello world")

    def test_invalid_content_type(self):
        headers = {'Content-Type': 'application/json', 'Content-Length': '0'}
        form = parse_multipart(io.BytesIO(b""), headers)
        self.assertEqual(len(form.parts), 0)

if __name__ == "__main__":
    unittest.main()
