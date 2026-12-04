import json
from pathlib import Path
import subprocess
import sys
import unittest

from evidence import DATA, Index, evaluate, one_edit


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(DATA.read_text(encoding="utf-8"))
        cls.index = Index(cls.fixture["documents"])

    def test_quote_is_verbatim_and_resolves_to_document(self):
        result = self.index.ask("When do we rotate a service key?")
        citation, = result["citations"]
        self.assertEqual(citation["id"], "IT-04")
        self.assertEqual(result["answer"], self.index.docs["IT-04"]["text"])
        self.assertEqual(citation["quote"], result["answer"])

    def test_hybrid_recovers_spelling_error(self):
        query = "multifator authentcator"
        self.assertEqual(self.index.ask(query, "bm25")["status"], "insufficient_evidence")
        result = self.index.ask(query)
        self.assertEqual(result["citations"][0]["id"], "IT-02")
        self.assertEqual(result["trace"][0]["spelling_matches"]["multifator"], "multifactor")

    def test_mixed_intent_has_no_citation(self):
        result = self.index.ask("What is the refund for a missing laptop?")
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertIsNone(result["answer"])
        self.assertEqual(result["citations"], [])
        self.assertIn("refund", next(row for row in result["trace"] if row["id"] == "IT-03")["missing_intents"])

    def test_no_signal_and_stopwords_abstain(self):
        for query in ("where when how", "zxqv", ""):
            with self.subTest(query=query):
                self.assertEqual(self.index.ask(query)["citations"], [])

    def test_eval_and_fixture_labels(self):
        for q in self.fixture["queries"]:
            self.assertTrue(set(q["sources"]) <= self.index.docs.keys())
        result = evaluate(self.index, self.fixture["queries"], 3)
        self.assertEqual(result["hybrid"]["correct_cited_answers"], "14/14")
        self.assertEqual(result["hybrid"]["negative_abstentions"], "4/4")
        self.assertEqual(result["hybrid"]["unsupported_answers"], 0)
        self.assertLess(result["bm25"]["recall@3"], result["hybrid"]["recall@3"])

    def test_one_edit_rejects_arbitrary_changes(self):
        self.assertTrue(one_edit("retentin", "retention"))
        self.assertTrue(one_edit("retantion", "retention"))
        self.assertFalse(one_edit("retention", "rotation"))

    def test_invalid_index_options(self):
        for kwargs in ({"mode": "wrong"}, {"k": 0}, {"k": 21}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                self.index.retrieve("account", **kwargs)
        with self.assertRaises(ValueError):
            Index([{"id": "same"}, {"id": "same"}])

    def test_cli_returns_trace(self):
        raw = subprocess.check_output(
            [sys.executable, str(Path(__file__).with_name("evidence.py")), "ask",
             "Where can I enroll MFA?"], text=True)
        result = json.loads(raw)
        self.assertEqual(result["citations"][0]["id"], "IT-02")
        self.assertIn("bm25_rank", result["trace"][0])


if __name__ == "__main__":
    unittest.main()
