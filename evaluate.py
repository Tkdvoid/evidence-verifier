"""Command-line interface for policy replay and grading JSON submissions."""

import argparse
import json
from pathlib import Path

from contracts import InputError, read_cases, read_submissions
from replay import CASES, compare, print_comparison
from report import evaluate_cases


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    replay = commands.add_parser("replay", help="compare the two built-in policies")
    replay.add_argument("--cases", type=Path, default=CASES, help="case file, defaults to bundled cases")
    replay.add_argument("--json", action="store_true", help="emit per-case reports as JSON")

    grade = commands.add_parser("grade", help="grade a JSON file of submitted decisions")
    grade.add_argument("--cases", type=Path, required=True, help="trusted case file")
    grade.add_argument("--submissions", type=Path, required=True, help="candidate submission file")
    grade.add_argument("--require-all", action="store_true", help="exit with code 1 if any case fails")

    args = parser.parse_args(argv)
    try:
        cases = read_cases(args.cases)
        if args.command == "replay":
            reports = compare(cases)
            if args.json:
                print(json.dumps(reports, ensure_ascii=False, indent=2))
            else:
                print_comparison(reports)
            return 0

        submissions = read_submissions(args.submissions, {case.id for case in cases})
        report = evaluate_cases(cases, submissions)
    except InputError as error:
        parser.error(str(error))

    print(json.dumps(report, ensure_ascii=False, indent=2))
    summary = report["summary"]
    return int(args.require_all and summary["joint_correct"] != summary["total"])


if __name__ == "__main__":
    raise SystemExit(main())
