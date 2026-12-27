import json
import unittest
from pathlib import Path


CARDS_PATH = Path(__file__).resolve().parents[1] / "knowledge" / "cards" / "2026-12.json"


class GoogleAIGuidanceCardTests(unittest.TestCase):
    def test_google_ai_search_card_uses_current_official_source_and_caveats(self):
        library = json.loads(CARDS_PATH.read_text(encoding="utf-8"))
        card = next(
            item for item in library["cards"]
            if item["id"] == "genai_features_use_query_fanout"
        )
        self.assertEqual(
            card["source"]["url"],
            "https://developers.google.com/search/docs/fundamentals/ai-optimization-guide",
        )
        self.assertEqual(card["source"]["published"], "2026-12-02")
        self.assertIn("llms.txt", card["claim"])
        self.assertIn("人工微切块", card["claim"])
        self.assertIn("不将引用计为流量或询盘", card["metric"])
        self.assertIn("geo-ai-visibility", card["skill_target"])


if __name__ == "__main__":
    unittest.main()
