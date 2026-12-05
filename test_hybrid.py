import json
from pathlib import Path
import tempfile
import unittest

from contracts import InputError, read_submissions
from hybrid import _read_judgments, combine, prepare_judge_prompt
from replay import CASES, load_cases
from report import evaluate_cases


class HybridTests(unittest.TestCase):
    def setUp(self):
        self.cases = load_cases()
        self.explanations = {
            row["case_id"]: row for row in json.loads(CASES.with_name("judge_explanations.json").read_text("utf-8"))
        }
        self.submissions = read_submissions(CASES.with_name("submissions.json"), set(self.explanations))
        self.submissions.pop("S1")
        self.report = evaluate_cases(self.cases, self.submissions)

    def test_failed_hard_gate_never_reaches_judge(self):
        prompt = prepare_judge_prompt(self.cases, self.submissions, self.report, self.explanations)
        self.assertNotIn('"case_id": "S1"', prompt)
        self.assertIn('"case_id": "S2"', prompt)

    def test_optional_request_context_changes_receipt_only(self):
        with_route = prepare_judge_prompt(self.cases, self.submissions, self.report, self.explanations)
        without_route = prepare_judge_prompt(self.cases, self.submissions, self.report, self.explanations, False)
        self.assertIn('"approved_request": "independent_panel"', with_route)
        self.assertNotIn('"approved_request"', without_route)
        left = json.loads(with_route.split("\n\n", 1)[1])
        right = json.loads(without_route.split("\n\n", 1)[1])
        for case in left["cases"]:
            case["receipt"].pop("approved_request")
        self.assertEqual(left, right)

    def test_missing_verdict_is_unjudged(self):
        report = combine(self.report, {}, self.explanations.keys())
        self.assertEqual(report["cases"][0]["rationale_status"], "deterministic_fail")
        self.assertEqual(report["cases"][1]["rationale_status"], "unjudged")
        self.assertEqual(report["summary"]["hybrid_passed"], 0)

    def test_verdict_for_failed_case_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "ineligible.json"
            path.write_text(json.dumps({"judgments": [
                {"case_id": "S1", "rating": "supported", "reason": "A verdict supplied for a failed case."}
            ]}), encoding="utf-8")
            with self.assertRaisesRegex(InputError, "ineligible"):
                _read_judgments(path, {"S2", "S3", "S4", "S5"})

    def test_supported_only_passes_with_correct_deterministic_checks(self):
        report = combine(self.report, {
            "S2": {"rating": "insufficient", "reason": "No receipt is cited."},
            "S3": {"rating": "supported", "reason": "Fixture for testing merge behavior."},
        }, self.explanations.keys())
        self.assertEqual(report["summary"]["judge_reviewed"], 2)
        self.assertEqual(report["summary"]["hybrid_passed"], 1)
        self.assertFalse(report["cases"][0]["hybrid_pass"])


if __name__ == "__main__":
    unittest.main()
