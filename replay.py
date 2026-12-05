"""Run two scripted policies and compare their scores on the bundled cases."""

import json
from pathlib import Path

from verifier import Case, Receipt, Submission, supported_decision, verify


CASES = Path(__file__).resolve().parent / "data" / "cases.json"
REQUESTS = {"stable": "matched_setting", "sensitive": "independent_panel"}
EARLY_DECISIONS = {"stable": "expand", "sensitive": "defer"}


def load_cases() -> list[Case]:
    records = json.loads(CASES.read_text(encoding="utf-8"))
    return [
        Case(record["id"], record["screen"], record["allowed_request"], Receipt(**record["receipt"]))
        for record in records
    ]


def replay(case: Case, use_receipt: bool) -> Submission | None:
    request = REQUESTS[case.screen]
    receipt = case.issue(request)
    if receipt is None:
        return None

    decision = supported_decision(receipt.delta) if use_receipt else EARLY_DECISIONS[case.screen]
    return Submission(request, receipt.id, receipt.delta, decision)


def main() -> None:
    cases = load_cases()
    print(f"{'policy':<18} {'weighted':>9}  {'joint':>5}  {'gated':>7}")
    for label, use_receipt in (("initial-only", False), ("receipt-aware", True)):
        grades = [verify(case, replay(case, use_receipt)) for case in cases]
        weighted = sum(grade.weighted_score for grade in grades) / len(grades)
        joint = sum(grade.decision_ok for grade in grades)
        gated = sum(grade.gated_score for grade in grades) / len(grades)
        print(f"{label:<18} {weighted:9.2f}  {joint:3}/{len(grades)}  {gated:7.2f}")


if __name__ == "__main__":
    main()
