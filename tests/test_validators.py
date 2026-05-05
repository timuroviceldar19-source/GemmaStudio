import unittest
from studio.validators import validate_draft

class TestValidators(unittest.TestCase):
    def test_valid_draft(self):
        data = {
            "id": "draft_1",
            "status": "draft",
            "topic": "AI",
            "content_type": "ai_tool",
            "generated_by": "llm",
            "generation_options": {"tone": "direct", "language": "russian"},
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

    def test_invalid_generated_by(self):
        data = {
            "id": "draft_1",
            "status": "draft",
            "topic": "AI",
            "content_type": "ai_tool",
            "generated_by": "bot",
            "manual_posting": {
                "instagram": {"status": "not_posted"},
                "threads": {"status": "not_posted"}
            }
        }
        errors = validate_draft(data)
        self.assertIn("Invalid generated_by: bot", errors)

    def test_invalid_generation_option_key(self):
        data = {
            "id": "draft_1",
            "status": "draft",
            "topic": "AI",
            "content_type": "ai_tool",
            "generation_options": {"unsafe": "value"},
            "manual_posting": {
                "instagram": {"status": "not_posted"},
                "threads": {"status": "not_posted"}
            }
        }
        errors = validate_draft(data)
        self.assertIn("Invalid generation option: unsafe", errors)

    def test_invalid_generation_option_value(self):
        data = {
            "id": "draft_1",
            "status": "draft",
            "topic": "AI",
            "content_type": "ai_tool",
            "generation_options": {"tone": "loud"},
            "manual_posting": {
                "instagram": {"status": "not_posted"},
                "threads": {"status": "not_posted"}
            }
        }
        errors = validate_draft(data)
        self.assertIn("Invalid generation option value for tone: loud", errors)

if __name__ == "__main__":
    unittest.main()
