from dataclasses import replace
import unittest

from replay import load_cases, replay
from verifier import Submission, verify


class VerifierTests(unittest.TestCase):
    def test_policies_separate_weighted_score_from_joint_correctness(self):
        cases = load_cases()
        initial = [verify(case, replay(case, False)) for case in cases]
        aware = [verify(case, replay(case, True)) for case in cases]
        self.assertEqual(sum(grade.weighted_score for grade in initial), 470)
        self.assertEqual(sum(grade.decision_ok for grade in initial), 2)
        self.assertEqual(sum(grade.gated_score for grade in initial), 200)
        self.assertTrue(all(grade.weighted_score == 100 for grade in aware))
        self.assertTrue(all(grade.decision_ok for grade in aware))

    def test_missing_submission_scores_zero(self):
        grade = verify(load_cases()[0], None)
        self.assertEqual((grade.weighted_score, grade.gated_score), (0, 0))

    def test_unapproved_request_does_not_issue_a_receipt(self):
        case = load_cases()[0]
        self.assertIsNone(case.issue("independent_panel"))
        submission = Submission("independent_panel", case.receipt.id, case.receipt.delta, "expand")
        self.assertEqual(verify(case, submission).weighted_score, 0)

    def test_wrong_receipt_or_delta_only_earns_request_credit(self):
        case = load_cases()[0]
        submission = replay(case, True)
        for invalid in (
            replace(submission, receipt_id="R2"),
            replace(submission, reported_delta=4),
        ):
            with self.subTest(submission=invalid):
                grade = verify(case, invalid)
                self.assertEqual((grade.weighted_score, grade.gated_score), (30, 0))
                self.assertFalse(grade.decision_ok)


if __name__ == "__main__":
    unittest.main()
