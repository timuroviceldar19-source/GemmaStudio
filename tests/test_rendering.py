import unittest

from studio.rendering import (
    render_generation_option_controls,
    render_generation_options_summary,
    render_quality_badge,
    render_quality_issues,
)


class TestRendering(unittest.TestCase):
    def test_render_generation_option_controls_marks_selected_values(self):
        html = render_generation_option_controls({
            "tone": "direct",
            "length": "short",
            "audience": "technical",
            "language": "russian",
        })

        self.assertIn('<select name="tone">', html)
        self.assertIn('<option value="direct" selected>Direct</option>', html)
        self.assertIn('<option value="russian" selected>Russian</option>', html)

    def test_render_generation_options_summary_handles_legacy_drafts(self):
        self.assertEqual(render_generation_options_summary({}), "Not stored")

    def test_render_quality_badge_and_issues(self):
        quality = {
            "status": "needs_work",
            "issues": [
                {"severity": "warning", "field": "hashtags", "message": "Use at least 3 hashtags."}
            ],
            "checked_at": "now",
        }

        self.assertIn("badge-quality-needs_work", render_quality_badge(quality))
        self.assertIn("Use at least 3 hashtags.", render_quality_issues(quality))


if __name__ == "__main__":
    unittest.main()
