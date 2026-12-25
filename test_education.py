"""Check the visitor-facing arithmetic using the actual Streamlit dashboard."""

import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest
from education import lessons, practice, operating, worksheet, chat_response, button


class ExplanationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        a = AppTest.from_file(str(Path(__file__).with_name("app.py").resolve()), default_timeout=45).run()
        assert not a.exception, a.exception
        cls.c = a.session_state["_current"]
        cls.books = a.session_state["_books"]

    def test_sections(self):
        for book in self.books.values():
            for card in book.values():
                self.assertEqual(len(card.sections()), 5)
                self.assertTrue(all(s for _, s in card.sections()))
                self.assertEqual(button(card).count("<section>"), 5)

    def test_run_three(self):
        buy, wait = self.books["buy"], self.books["wait"]
        for subject, txt in [
            ("risk", "5,738"),
            ("minimum_cash", "$3,910"),
            ("extra", "$1,810"),
            ("break", "15 jobs"),
            ("delta", "$715"),
            ("ceiling", "$190"),
        ]:
            self.assertIn(txt, buy[subject].example)
        self.assertIn("16 jobs", wait["break"].example)
        self.assertIn("3.89%", wait["risk"].example)

    def test_limits(self):
        p = dict(self.c["inputs"], price=0, savings=0)
        self.assertIsNone(operating(p, 25, True)[2])
        self.assertEqual(operating(dict(p, maintenance=0, fixed_cost=0), 25, True)[2], 0)
        data = dict(self.c, max_price=None)
        self.assertIn("Even free", lessons(data)["ceiling"].example)

    def test_tutorial(self):
        self.assertIn("−$900", practice(0, 3000)[2].example)
        self.assertIn("$20", practice(1, jobs=16)[3].example)
        self.assertIn("−$20", practice(2, jobs=13, decline=35)[3].example)
        self.assertIn("57.38%", practice(3)[1].example)

    def test_chat(self):
        old = {"lesson": ("fixed", "buy")}
        for question, section in [
            ("How is that calculated?", "calculation"),
            ("How does that affect my business?", "impact"),
            ("What can I change?", "action"),
        ]:
            reply, link = chat_response(question, "unknown", "", self.books, old)
            self.assertIn(getattr(self.books["buy"]["fixed"], section), reply)
            self.assertEqual(link, old["lesson"])

    def test_sheet(self):
        sheet = worksheet(self.c, "<script>bad()</script>").decode()
        for txt in ["57.38%", "$3,910", "$1,810", "Neither option meets"]:
            self.assertIn(txt, sheet)
        self.assertNotIn("<script", sheet.lower())
        self.assertNotIn("https:", sheet)
