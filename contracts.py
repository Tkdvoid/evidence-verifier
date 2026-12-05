"""Validate JSON task and submission files before any scoring."""

import json
from pathlib import Path

from verifier import Case, Receipt, Submission


class InputError(ValueError):
    """The supplied task or submission file violates its input contract."""


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(path: Path):
    try:
        with path.open(encoding="utf-8-sig") as source:
            return json.load(source, object_pairs_hook=_unique_object)
    except (OSError, ValueError) as error:
        raise InputError(f"{path}: {error}") from error


def read_array(path: Path) -> list:
    records = read_json(path)
    if not isinstance(records, list):
        raise InputError(f"{path}: expected a JSON array")
    return records

def require_record(value, fields: dict[str, type], where: str) -> dict:
    if not isinstance(value, dict):
        raise InputError(f"{where}: expected an object")
    missing = fields.keys() - value.keys()
    extra = value.keys() - fields.keys()
    if missing or extra:
        raise InputError(f"{where}: missing={sorted(missing)}, unexpected={sorted(extra)}")
    for name, kind in fields.items():
        field = value[name]
        if type(field) is not kind or (kind is str and not field.strip()):
            raise InputError(f"{where}.{name}: expected {kind.__name__}")
    return value


def read_cases(path: Path) -> list[Case]:
    cases = []
    seen = set()
    for index, value in enumerate(read_array(path), start=1):
        where = f"{path} row {index}"
        case = require_record(value, {"id": str, "screen": str, "allowed_request": str, "receipt": dict}, where)
        receipt = require_record(case["receipt"], {"id": str, "control": int, "treatment": int}, where + ".receipt")
        if case["id"] in seen:
            raise InputError(f"{where}: duplicate case ID {case['id']!r}")
        seen.add(case["id"])
        cases.append(Case(case["id"], case["screen"], case["allowed_request"], Receipt(**receipt)))
    if not cases:
        raise InputError(f"{path}: provide at least one case")
    return cases


def read_submissions(path: Path, case_ids: set[str]) -> dict[str, Submission]:
    submissions = {}
    for index, value in enumerate(read_array(path), start=1):
        where = f"{path} row {index}"
        record = require_record(value, {
            "case_id": str, "request": str, "receipt_id": str, "reported_delta": int, "decision": str,
        }, where)
        case_id = record["case_id"]
        if case_id not in case_ids:
            raise InputError(f"{where}: unknown case ID {case_id!r}")
        if case_id in submissions:
            raise InputError(f"{where}: duplicate submission for {case_id!r}")
        submissions[case_id] = Submission(
            record["request"], record["receipt_id"], record["reported_delta"], record["decision"],
        )
    return submissions
