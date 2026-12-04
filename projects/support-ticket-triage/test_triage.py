import json
import subprocess
import sys
import unittest

from triage import DATA, Router, evaluate


class TriageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(DATA.read_text(encoding="utf-8"))
        cls.router = Router(cls.data["training"])

    def test_obvious_intents(self):
        for text, label in (("refund duplicate subscription charge", "billing"),
                            ("reset login password", "access"),
                            ("dashboard crashes during export", "technical")):
            with self.subTest(label=label):
                result = self.router.predict(text)
                self.assertEqual(result["route"], label)
                self.assertTrue(result["evidence"])

    def test_unknown_goes_to_manual_review(self):
        result = self.router.predict("quokka tulips")
        self.assertEqual(result["route"], "manual_review")
        self.assertEqual(result["reason"], "no_known_terms")
        self.assertIsNone(result["candidate"])

    def test_ambiguous_goes_to_manual_review(self):
        result = self.router.predict("dashboard invoice password")
        self.assertEqual(result["route"], "manual_review")
        self.assertEqual(result["reason"], "low_score_or_margin")

    def test_holdout_split_is_disjoint(self):
        training = {line for group in self.data["training"].values() for line in group}
        holdout = {line for group in self.data["holdout"].values() for line in group}
        self.assertFalse(training & holdout)
        metrics = evaluate(self.router, self.data["holdout"])
        self.assertEqual(metrics["examples"], 12)
        self.assertEqual(metrics["manual_review"] + metrics["routed"], 12)

    def test_cli(self):
        result = subprocess.run(
            [sys.executable, str(DATA.with_name("triage.py")), "predict", "account login password"],
            check=True, capture_output=True, text=True,
        )
        self.assertEqual(json.loads(result.stdout)["route"], "access")


if __name__ == "__main__":
    unittest.main()
