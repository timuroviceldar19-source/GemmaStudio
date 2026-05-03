import unittest
from studio.generator import generate_package

class TestGenerator(unittest.TestCase):
    def test_generate_ai_tool(self):
        res = generate_package("Test Topic", "ai_tool")
        self.assertTrue(res["telegram_text"])
        self.assertTrue(res["threads_text"])
        self.assertTrue(res["instagram_caption"])
        self.assertTrue(res["hashtags"])
        self.assertTrue(res["alt_text"])
        self.assertEqual(len(res["hook_variants"]), 3)

    def test_distinct_content_types(self):
        ai_tool = generate_package("Topic", "ai_tool")
        tutorial = generate_package("Topic", "tutorial")
        news = generate_package("Topic", "news")
        
        self.assertNotEqual(ai_tool["telegram_text"], tutorial["telegram_text"])
        self.assertNotEqual(tutorial["telegram_text"], news["telegram_text"])
        self.assertNotEqual(ai_tool["instagram_caption"], news["instagram_caption"])

if __name__ == "__main__":
    unittest.main()
