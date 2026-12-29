import unittest
from types import SimpleNamespace
from unittest.mock import patch

from evaluation_engine.rag import LocalRAGIndex
from evaluation_engine.scoring import calculate_vendor_scores, get_ranking
from agents import compliance


class BidEvidenceTests(unittest.TestCase):
    def test_batch_excludes_rfp_and_other_vendor_with_same_filename(self):
        index = LocalRAGIndex()
        index.add_document("Electrical license required.", "rfp.pdf", "rfp")
        index.add_document("--- Page 3 ---\nElectrical license alpha.", "bid.pdf", "vendor", vendor_id="alpha")
        index.add_document("--- Page 2 ---\nElectrical license beta.", "bid.pdf", "vendor", vendor_id="beta")
        clause = {"clause_id": "REQ-001", "text": "Electrical license required."}
        with patch.object(compliance, "llm") as model:
            model.invoke.return_value = SimpleNamespace(content='{"1":"C1"}')
            result = compliance._evaluate_clauses_batch([clause], "alpha", index)[0]["evaluation"]
            prompt = model.invoke.call_args.args[0][-1].content
        self.assertNotIn("license beta", prompt)
        self.assertNotIn("1: Electrical license required.", prompt)
        self.assertEqual(result["evidence"], "Electrical license alpha.")
        self.assertIn("page 3", result["evidence_location"])

    def test_unknown_evidence_needs_review_and_unrelated_price_cannot_change_score(self):
        state = {
            "clauses": [{"clause_id": "REQ-001", "severity": "MANDATORY"}],
            "evaluations": [{"vendor_id": "alpha", "clause_id": "REQ-001", "status": "UNABLE_TO_DETERMINE"}],
            "vendor_profiles": {"alpha": {"proposed_price": 100}},
        }
        baseline = calculate_vendor_scores(state)["alpha"]
        state["vendor_profiles"]["beta"] = {"proposed_price": 200}
        state["evaluations"].append({"vendor_id": "beta", "clause_id": "REQ-001", "status": "COMPLIANT"})
        scores = calculate_vendor_scores(state)
        self.assertTrue(scores["alpha"]["requires_review"])
        self.assertEqual(scores["alpha"], baseline)
        self.assertEqual(get_ranking(scores)[0]["vendor_id"], "beta")


if __name__ == "__main__":
    unittest.main()
