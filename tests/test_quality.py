import unittest

from studio.models import Draft
from studio.quality import check_draft_quality, normalize_quality_check, reset_quality_check


class TestQuality(unittest.TestCase):
    def test_check_draft_quality_returns_ok_for_complete_package(self):
        draft = Draft(
            id="draft_quality_ok",
            status="draft",
            content_type="ai_tool",
            topic="AI video tools",
            telegram_text="A useful Telegram summary for creators who need better short video workflows.",
            threads_text="A concise Threads post for creators.",
            instagram_caption="A clear Instagram caption for creators.",
            hashtags=["#ai", "#video", "#creators"],
            alt_text="Creator editing a short video with an AI tool interface visible.",
            hook_variants=["Hook one", "Hook two", "Hook three"],
        )

        result = check_draft_quality(draft)

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["issues"], [])
        self.assertTrue(result["checked_at"])

    def test_check_draft_quality_finds_common_issues(self):
        draft = Draft(
            id="draft_quality_bad",
            status="draft",
            content_type="ai_tool",
            topic="AI",
            telegram_text="Short",
            threads_text="x" * 501,
            instagram_caption="Instagram",
            hashtags=["ai", "ai"],
            alt_text="Image",
            hook_variants=["Hook", "Hook"],
        )

        result = check_draft_quality(draft)
        messages = [issue["message"] for issue in result["issues"]]

        self.assertEqual(result["status"], "needs_work")
        self.assertIn("Threads text is over 500 characters.", messages)
        self.assertIn("Every hashtag should start with #.", messages)
        self.assertIn("Duplicate hook variants detected.", messages)

    def test_check_draft_quality_finds_generic_marketing_phrases(self):
        draft = Draft(
            id="draft_generic",
            status="draft",
            content_type="ai_tool",
            topic="AI",
            telegram_text="Unlock the power of AI and take your content to the next level.",
            threads_text="Specific enough.",
            instagram_caption="A clear caption for creators.",
            hashtags=["#ai", "#video", "#creators"],
            alt_text="Creator editing a short video with an AI tool interface visible.",
            hook_variants=["Hook one", "Hook two", "Hook three"],
        )

        result = check_draft_quality(draft)
        messages = [issue["message"] for issue in result["issues"]]

        self.assertTrue(any("Generic marketing phrases detected" in message for message in messages))

    def test_reset_quality_check_returns_to_not_checked(self):
        draft = Draft(
            id="draft_quality_reset",
            status="draft",
            content_type="ai_tool",
            topic="AI",
        )
        check_draft_quality(draft)

        reset_quality_check(draft)

        self.assertEqual(draft.quality_check["status"], "not_checked")
        self.assertEqual(draft.quality_check["issues"], [])

    def test_normalize_quality_check_accepts_legacy_strings(self):
        normalized = normalize_quality_check({
            "status": "needs_work",
            "issues": ["Needs hashtags"],
            "checked_at": "now",
        })

        self.assertEqual(normalized["issues"][0]["message"], "Needs hashtags")


if __name__ == "__main__":
    unittest.main()
