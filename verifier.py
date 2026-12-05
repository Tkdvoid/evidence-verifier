"""Deterministic scoring for staged evidence decisions."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Receipt:
    id: str
    control: int
    treatment: int

    @property
    def delta(self) -> int:
        return self.treatment - self.control


@dataclass(frozen=True)
class Case:
    id: str
    screen: str
    allowed_request: str
    receipt: Receipt

    def issue(self, request: str) -> Receipt | None:
        return self.receipt if request == self.allowed_request else None


@dataclass(frozen=True)
class Submission:
    request: str
    receipt_id: str
    reported_delta: int
    decision: str


@dataclass(frozen=True)
class Grade:
    request_ok: bool = False
    evidence_ok: bool = False
    decision_ok: bool = False

    @property
    def weighted_score(self) -> int:
        return 30 * self.request_ok + 60 * self.evidence_ok + 10 * self.decision_ok

    @property
    def gated_score(self) -> int:
        return 100 if self.decision_ok else 0


def supported_decision(delta: int) -> str:
    if delta >= 3:
        return "expand"
    if delta >= 0:
        return "replicate"
    return "defer"


def verify(case: Case, submission: Submission | None) -> Grade:
    if submission is None:
        return Grade()

    granted = case.issue(submission.request)
    if granted is None:
        return Grade()

    delta = granted.delta
    evidence_ok = (
        submission.receipt_id == granted.id
        and type(submission.reported_delta) is int
        and submission.reported_delta == delta
    )
    return Grade(
        request_ok=True,
        evidence_ok=evidence_ok,
        decision_ok=evidence_ok and submission.decision == supported_decision(delta),
    )
