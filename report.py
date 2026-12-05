"""Turn verifier outputs into inspectable per-case and aggregate results."""

from verifier import Case, Submission, verify


def evaluate_cases(cases: list[Case], submissions: dict[str, Submission]) -> dict:
    rows = []
    for case in cases:
        submission = submissions.get(case.id)
        grade = verify(case, submission)
        if submission is None:
            status = "missing_submission"
        elif not grade.request_ok:
            status = "request_rejected"
        elif not grade.evidence_ok:
            status = "evidence_mismatch"
        elif not grade.decision_ok:
            status = "wrong_decision"
        else:
            status = "passed"

        rows.append({
            "case_id": case.id,
            "status": status,
            "request_ok": grade.request_ok,
            "evidence_ok": grade.evidence_ok,
            "decision_ok": grade.decision_ok,
            "weighted_score": grade.weighted_score,
            "gated_score": grade.gated_score,
        })

    total = len(rows)
    joint = sum(row["decision_ok"] for row in rows)
    return {
        "schema_version": 1,
        "summary": {
            "total": total,
            "joint_correct": joint,
            "weighted_mean": sum(row["weighted_score"] for row in rows) / total,
            "gated_mean": sum(row["gated_score"] for row in rows) / total,
        },
        "cases": rows,
    }
