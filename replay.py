"""Run two scripted policies against the bundled evidence decisions."""

from pathlib import Path

from contracts import InputError, read_cases
from report import evaluate_cases
from verifier import Case, Submission, supported_decision


CASES = Path(__file__).resolve().parent / "data" / "cases.json"
REQUESTS = {"stable": "matched_setting", "sensitive": "independent_panel"}
EARLY_DECISIONS = {"stable": "expand", "sensitive": "defer"}


def load_cases() -> list[Case]:
    return read_cases(CASES)


def replay(case: Case, use_receipt: bool) -> Submission | None:
    if case.screen not in REQUESTS:
        raise InputError(f"{case.id}: built-in policies do not support screen {case.screen!r}")
    request = REQUESTS[case.screen]
    receipt = case.issue(request)
    if receipt is None:
        return None

    decision = supported_decision(receipt.delta) if use_receipt else EARLY_DECISIONS[case.screen]
    return Submission(request, receipt.id, receipt.delta, decision)


def compare(cases: list[Case]) -> dict:
    reports = {}
    for label, use_receipt in (("initial-only", False), ("receipt-aware", True)):
        submissions = {}
        for case in cases:
            submission = replay(case, use_receipt)
            if submission is not None:
                submissions[case.id] = submission
        reports[label] = evaluate_cases(cases, submissions)
    return reports


def print_comparison(reports: dict) -> None:
    print(f"{'policy':<18} {'weighted':>9}  {'joint':>5}  {'gated':>7}")
    for label, report in reports.items():
        stats = report["summary"]
        joint, total = stats["joint_correct"], stats["total"]
        print(f"{label:<18} {stats['weighted_mean']:9.2f}  {joint:3}/{total}  {stats['gated_mean']:7.2f}")


if __name__ == "__main__":
    print_comparison(compare(load_cases()))
