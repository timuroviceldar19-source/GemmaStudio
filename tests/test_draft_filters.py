import unittest
from studio.draft_filters import filter_drafts, summarize_drafts
from studio.models import Draft


class TestDraftFilters(unittest.TestCase):
    def setUp(self):
        self.ai_tool = Draft(
            id="draft_ai",
            status="draft",
            content_type="ai_tool",
            topic="Video editor",
            telegram_text="AI video workflow",
            hashtags=["#ai", "#video"],
            assets=[{"kind": "image", "filename": "video.png"}],
        )
        self.news = Draft(
            id="draft_news",
            status="approved",
            content_type="news",
            topic="Market update",
            threads_text="Shipping news",
            hashtags=["#news"],
        )

    def test_filter_by_status_type_and_query(self):
        drafts = [self.ai_tool, self.news]
        result = filter_drafts(drafts, status_filter="draft", content_type_filter="ai_tool", query="video")
        self.assertEqual(result, [self.ai_tool])

    def test_query_searches_text_and_hashtags(self):
        drafts = [self.ai_tool, self.news]
        self.assertEqual(filter_drafts(drafts, query="#news"), [self.news])
        self.assertEqual(filter_drafts(drafts, query="workflow"), [self.ai_tool])

    def test_summarize_drafts(self):
        summary = summarize_drafts([self.ai_tool, self.news])
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["assets"], 1)
        self.assertEqual(summary["by_status"]["draft"], 1)
        self.assertEqual(summary["by_status"]["approved"], 1)
        self.assertEqual(summary["by_content_type"]["ai_tool"], 1)
        self.assertEqual(summary["by_content_type"]["news"], 1)


if __name__ == "__main__":
    unittest.main()
