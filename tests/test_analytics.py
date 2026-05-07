import unittest
from studio.draft_filters import summarize_drafts
from studio.models import Draft

class TestAnalytics(unittest.TestCase):
    def test_summarize_drafts_extended(self):
        drafts = [
            Draft(id="1", status="draft", content_type="ai_tool", topic="A", generated_by="llm"),
            Draft(id="2", status="ready", content_type="tutorial", topic="B", generated_by="deterministic"),
            Draft(id="3", status="posted_manually", content_type="ai_tool", topic="C", generated_by="llm",
                  manual_posting={"instagram": {"status": "posted_manually"}, "threads": {"status": "not_posted"}}),
            Draft(id="4", status="draft", content_type="news", topic="D", generated_by="unknown",
                  quality_check={"status": "needs_work"}),
        ]
        
        summary = summarize_drafts(drafts)
        
        self.assertEqual(summary["total"], 4)
        self.assertEqual(summary["by_status"]["draft"], 2)
        self.assertEqual(summary["by_status"]["ready"], 1)
        self.assertEqual(summary["by_status"]["posted_manually"], 1)
        
        self.assertEqual(summary["by_content_type"]["ai_tool"], 2)
        self.assertEqual(summary["by_content_type"]["tutorial"], 1)
        self.assertEqual(summary["by_content_type"]["news"], 1)
        
        self.assertEqual(summary["by_generator"]["llm"], 2)
        self.assertEqual(summary["by_generator"]["deterministic"], 1)
        self.assertEqual(summary["by_generator"]["unknown"], 1)
        
        self.assertEqual(summary["by_quality"]["needs_work"], 1)
        self.assertEqual(summary["by_quality"]["not_checked"], 3)
        
        self.assertEqual(summary["posting"]["instagram_posted"], 1)
        self.assertEqual(summary["posting"]["threads_posted"], 0)

if __name__ == "__main__":
    unittest.main()
