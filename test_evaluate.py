from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest

from contracts import InputError, read_submissions
from evaluate import main
from replay import CASES, load_cases
from report import evaluate_cases


FIXTURES = CASES.with_name("submissions.json")


class EvaluationTests(unittest.TestCase):
    def test_grade_command_accepts_valid_submissions(self):
        output = StringIO()
        with redirect_stdout(output):
            result = main(["grade", "--cases", str(CASES), "--submissions", str(FIXTURES), "--require-all"])
        self.assertEqual(result, 0)
        report = json.loads(output.getvalue())
        self.assertEqual(report["summary"]["joint_correct"], 5)
        self.assertEqual(report["summary"]["weighted_mean"], 100)
        self.assertEqual({row["status"] for row in report["cases"]}, {"passed"})

    def test_shuffled_submissions_preserve_full_credit(self):
        cases = load_cases()
        case_ids = {case.id for case in cases}
        records = json.loads(FIXTURES.read_text(encoding="utf-8"))
        shuffled = [records[index] for index in (2, 0, 4, 1, 3)]
        expected = evaluate_cases(cases, read_submissions(FIXTURES, case_ids))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "shuffled-submissions.json"
            path.write_text(json.dumps(shuffled), encoding="utf-8")
            actual = evaluate_cases(cases, read_submissions(path, case_ids))
        self.assertEqual(actual, expected)
        self.assertEqual(actual["summary"]["weighted_mean"], 100)

    def test_require_all_fails_when_a_case_is_missing(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "submissions.json"
            path.write_text("[]", encoding="utf-8")
            output = StringIO()
            with redirect_stdout(output):
                result = main(["grade", "--cases", str(CASES), "--submissions", str(path), "--require-all"])
        self.assertEqual(result, 1)
        report = json.loads(output.getvalue())
        self.assertEqual({row["status"] for row in report["cases"]}, {"missing_submission"})

    def test_duplicate_submissions_are_rejected(self):
        case = json.loads(FIXTURES.read_text(encoding="utf-8"))[0]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "submissions.json"
            path.write_text(json.dumps([case, case]), encoding="utf-8")
            with self.assertRaisesRegex(InputError, "duplicate submission"):
                read_submissions(path, {"S1"})

    def test_bad_case_file_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "cases.json"
            path.write_text("[]", encoding="utf-8")
            with redirect_stderr(StringIO()) as error, self.assertRaises(SystemExit) as stopped:
                main(["replay", "--cases", str(path)])
        self.assertEqual(stopped.exception.code, 2)
        self.assertIn("at least one case", error.getvalue())

    def test_per_case_report_preserves_case_order(self):
        cases = list(reversed(load_cases()))
        report = evaluate_cases(cases, {})
        self.assertEqual([row["case_id"] for row in report["cases"]], [case.id for case in cases])


if __name__ == "__main__":
    unittest.main()
