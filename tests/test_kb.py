import unittest
from pathlib import Path

from agent.kb import KnowledgeBase, tokenize

KB_DIR = Path(__file__).resolve().parent.parent / "kb"


class KnowledgeBaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KnowledgeBase(KB_DIR)

    def test_all_six_articles_load(self):
        self.assertEqual(len(self.kb.articles), 6)

    def test_vpn_query_finds_vpn_article_first(self):
        hits = self.kb.search("vpn disconnects error while working from home")
        self.assertTrue(hits)
        self.assertIn("VPN", hits[0].title)

    def test_outlook_query_finds_outlook_article_first(self):
        hits = self.kb.search("outlook not receiving email mailbox disconnected")
        self.assertIn("Outlook", hits[0].title)

    def test_password_query_finds_password_article_first(self):
        hits = self.kb.search("forgot password account locked out")
        self.assertIn("Password", hits[0].title)

    def test_hits_are_ranked_and_bounded(self):
        hits = self.kb.search("printer paper jam toner", top_k=2)
        self.assertLessEqual(len(hits), 2)
        if len(hits) == 2:
            self.assertGreaterEqual(hits[0].score, hits[1].score)

    def test_checklist_extracted_from_article(self):
        hits = self.kb.search("network down no internet dns dhcp")
        self.assertTrue(hits[0].checklist)

    def test_empty_kb_dir_returns_no_hits(self):
        self.assertEqual(KnowledgeBase("/nonexistent-kb-dir").search("vpn"), [])

    def test_tokenize_drops_stopwords(self):
        self.assertNotIn("the", tokenize("the vpn is down"))


if __name__ == "__main__":
    unittest.main()
