"""Offline tests. No key, internet access or paid calls needed."""

import unittest
from unittest.mock import patch
from assistant import Matcher
import numpy as np

import guide


class GuideTests(unittest.TestCase):
    def test_question_topics(self):
        for question, expected in [
            ("When is the first shortfall?", "timing"),
            ("Can I afford the machine?", "ceiling"),
            ("How many jobs cover my bills?", "break"),
            ("What is a risk limit?", "limit"),
            ("Why can I end positive and still run short?", "paradox"),
            ("Where do I start without records?", "start"),
            ("What is a fixed cost?", "fixed"),
            ("What is a shortfall?", "shortfall"),
        ]:
            with self.subTest(question=question):
                self.assertEqual(guide.topic(question), expected)

    @classmethod
    def setUpClass(cls):
        with patch(
            "socket.socket.connect", side_effect=AssertionError("No network during model startup")
        ):
            cls.model = Matcher()
        # Tiny synthetic threshold arrays to check boundary behavior.
        decision = dict(
            needs=np.arange(100),
            count=3,
            ended=1,
            first=2,
            risk_pct=3,
            median=800,
            p10=50,
            p90=900,
            minimum=98,
            extra=0,
            worst=200,
            gap=100,
            duration=2,
        )
        cls.c = dict(
            buy=decision,
            wait=decision,
            simulations=100,
            scenario="Test",
            risk_limit_pct=1,
            effective_cost=25,
            max_price=190,
            operating_reserve=1910,
            fred_pct=17.1,
            inputs=dict(
                initial_cash=2100,
                investment=2000,
                price=120,
                variable_cost=25,
                savings=15,
                fixed_cost=1500,
                maintenance=50,
                min_customers=10,
                likely_customers=20,
                max_customers=35,
            ),
        )

    def test_model_paraphrases(self):
        with patch("socket.socket.connect", side_effect=AssertionError("No external inference")):
            for phrase, key in [
                ("Where does my monthly lease go?", "fixed"),
                ("How many haircuts would pay the overhead?", "break"),
                ("Could I use this for my landscaping business?", "jobs"),
                ("Where do I put my cleaning products?", "variable"),
                ("What is the capital of Canada?", "unknown"),
            ]:
                with self.subTest(phrase=phrase):
                    self.assertEqual(guide.answer(phrase, self.c, self.model)[0], key)

    def test_monthly_cash(self):
        k, a = guide.answer("What if I do 14 jobs?", self.c, self.model)
        self.assertEqual(k, "test_jobs")
        self.assertIn("−$10", a)
        self.assertIn("−$170", a)

    def test_followup(self):
        k, a = guide.answer("How many jobs cover my bills?", self.c, self.model)
        self.assertIn("15 jobs", a)
        self.assertIn("16 jobs", guide.answer("What about waiting?", self.c, self.model, k)[1])
        self.assertIn(
            "8 whole months", guide.answer("How long until it pays for itself?", self.c, self.model)[1]
        )

    def test_bank_balance_and_risk(self):
        k, a = guide.answer("What if I start with $98?", self.c, self.model)
        self.assertIn("1.00%", a)
        self.assertIn("0.00%", guide.answer("What about $99?", self.c, self.model, k)[1])
        self.assertIn("$94", guide.answer("What if I use a 5% risk limit?", self.c, self.model)[1])
        self.assertEqual(self.c["inputs"]["initial_cash"], 2100)

    def test_no_model(self):
        self.assertIn("$190", guide.answer("How much can I spend?", self.c)[1])
        self.assertIn("fixed", guide.answer("What are fixed costs?", self.c)[1].lower())


if __name__ == "__main__":
    unittest.main()
