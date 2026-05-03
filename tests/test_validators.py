import unittest
from studio.validators import validate_draft

class TestValidators(unittest.TestCase):
    def test_valid_draft(self):
        data = {
            "id": "draft_1",
            "status": "draft",
            "topic": "AI",
            "content_type": "ai_tool",
            "manual_posting": {
                "instagram": {"status": "not_posted"},
                "threads": {"status": "posted_manually"}
            }
        }
        errors = validate_draft(data)
        self.assertEqual(len(errors), 0)

    def test_invalid_status(self):
        data = {
            "id": "draft_1",
            "status": "invalid_status",
            "topic": "AI",
            "content_type": "ai_tool"
        }
        errors = validate_draft(data)
        self.assertIn("Invalid status: invalid_status", errors)

    def test_invalid_manual_posting_status(self):
        data = {
            "id": "draft_1",
            "status": "draft",
            "topic": "AI",
            "content_type": "ai_tool",
            "manual_posting": {
                "instagram": {"status": "posted_by_bot"}
            }
        }
        errors = validate_draft(data)
        self.assertIn("Invalid manual_posting status for instagram: posted_by_bot", errors)

if __name__ == "__main__":
    unittest.main()
