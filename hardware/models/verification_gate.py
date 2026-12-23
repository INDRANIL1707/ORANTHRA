""""Evidence-aware product verification gate for ORANTHRA.

This is a traceability/claim-control evaluator, not a test runner or hardware
acceptance mechanism. A green result means only that declared evidence is linked
and qualified enough for independent review; it never certifies a product.
"""
from __future__ import annotations

import re
from typing import Any, Mapping

SCHEMA_VERSION = "0.6.3"
EVIDENCE_CLASSES = {
    "TEST_DESIGN_ONLY", "SYNTHETIC", "SIMULATED", "MEASURED_BENCH",
    "MEASURED_USER_STUDY", "INDEPENDENTLY_REPLICATED",
}
MEASURED_CLASSES = {"MEASURED_BENCH", "MEASURED_USER_STUDY", "INDEPENDENTLY_REPLICATED"}
HEX64 = re.compile(r"^[0-9a-f]{64}$")
HEX40 = re.compile(r"^[0-9a-f]{40}$")


def _nonempty(value: Any, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{path} must be a non-empty string")
    return value.strip()


def _unique_ids(items: list[Mapping[str, Any]], key: str, path: str) -> None:
    ids = [_nonempty(item.get(key), f"{path}[{i}].{key}") for i, item in enumerate(items)]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{key} values in {path} must be unique")


def _hash_ok(value: Any, *, length: int = 64) -> bool:
    if not isinstance(value, str):
        return False
    return bool((HEX64 if length == 64 else HEX40).fullmatch(value))


def _commit_ok(value: Any) -> bool:
    # ORANTHRA's connected repository currently returns 64-hex Git object IDs;
    # 40-hex SHA-1 IDs remain accepted for compatibility with older clones.
    return isinstance(value, str) and bool(re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", value))


def evaluate_verification_matrix(matrix: Mapping[str, Any]) -> dict[str, Any]:
    """Evaluate requirements-to-test-to-evidence closure without upgrading evidence.

    Validate the full input against the bundled JSON Schema before calling this
    function. Semantic checks remain here so library callers also fail closed.
    """
    if not isinstance(matrix, Mapping):
        raise ValueError("matrix must be an object")
    if matrix.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"schema_version must be {SCHEMA_VERSION}")

    requirements = matrix.get("requirements")
    tests = matrix.get("tests")
    if not isinstance(requirements, list) or not isinstance(tests, list):
        raise ValueError("requirements and tests must be arrays")
    _unique_ids(requirements, "requirement_id", "requirements")
    _unique_ids(tests, "test_id", "tests")

    test_map = {str(t["test_id"]): t for t in tests}
    req_results: list[dict[str, Any]] = []
    all_issues: list[dict[str, str]] = []
    failed_test_ids: set[str] = set()
    unqualified_test_ids: set[str] = set()
    linked_test_ids: set[str] = set()
    approved_count = 0
    fully_closed_count = 0

    for req in requirements:
        req_id = _nonempty(req.get("requirement_id"), "requirement_id")
        req_status = req.get("requirement_status")
        if req_status not in {"PROPOSED", "APPROVED", "DEFERRED", "RETIRED"}:
            raise ValueError(f"{req_id}: unsupported requirement_status {req_status!r}")
        test_ids = req.get("acceptance_test_ids")
        allowed = req.get("allowed_evidence_classes")
        if not isinstance(test_ids, list) or not test_ids:
            raise ValueError(f"{req_id}: acceptance_test_ids must be a non-empty array")
        if not isinstance(allowed, list) or not allowed or any(e not in EVIDENCE_CLASSES for e in allowed):
            raise ValueError(f"{req_id}: allowed_evidence_classes must be a non-empty list of known evidence classes")

        local_issues: list[dict[str, str]] = []
        if req_status == "APPROVED":
            approved_count += 1
            if not isinstance(req.get("approval_ref"), str) or not req["approval_ref"].strip():
                local_issues.append({"code": "APPROVAL_REFERENCE_MISSING", "detail": "APPROVED requirement has no decision/approval reference"})
            if not isinstance(req.get("owner_role"), str) or not req["owner_role"].strip():
                local_issues.append({"code": "REQUIREMENT_OWNER_MISSING", "detail": "APPROVED requirement has no accountable owner role"})
        elif req_status == "PROPOSED":
            local_issues.append({"code": "REQUIREMENT_NOT_APPROVED", "detail": "candidate requirement has not been approved by its owner"})
        elif req_status == "DEFERRED":
            local_issues.append({"code": "REQUIREMENT_DEFERRED", "detail": "requirement is deferred and cannot be counted as closed"})
        elif req_status == "RETIRED":
            req_results.append({"requirement_id": req_id, "status": "RETIRED_FROM_SCOPE", "issues": [], "linked_tests": list(test_ids)})
            continue

        all_tests_qualified = True
        for test_id in test_ids:
            linked_test_ids.add(str(test_id))
            test = test_map.get(str(test_id))
            if test is None:
                all_tests_qualified = False
                local_issues.append({"code": "ACCEPTANCE_TEST_MISSING", "detail": f"referenced acceptance test {test_id!r} is not defined"})
                continue

            state = test.get("test_status")
            evidence_class = test.get("evidence_class")
            if evidence_class not in EVIDENCE_CLASSES:
                raise ValueError(f"{test_id}: unsupported evidence_class {evidence_class!r}")
            if state != "PASS":
                all_tests_qualified = False
                if state == "FAIL":
                    failed_test_ids.add(str(test_id))
                    local_issues.append({"code": "ACCEPTANCE_TEST_FAILED", "detail": f"test {test_id} is recorded as FAIL"})
                elif state in {"PLANNED", "NOT_RUN"}:
                    local_issues.append({"code": "ACCEPTANCE_TEST_NOT_EXECUTED", "detail": f"test {test_id} is {state}; a test plan is not result evidence"})
                else:
                    local_issues.append({"code": "ACCEPTANCE_TEST_INCONCLUSIVE", "detail": f"test {test_id} is {state}"})
                continue

            evidence_issues: list[dict[str, str]] = []
            if evidence_class == "TEST_DESIGN_ONLY":
                evidence_issues.append({"code": "DESIGN_ONLY_IS_NOT_RESULT_EVIDENCE", "detail": f"{test_id} is a procedure/design record, not a test result"})
            if evidence_class not in allowed:
                evidence_issues.append({"code": "EVIDENCE_CLASS_NOT_ALLOWED", "detail": f"{evidence_class} is not an accepted class for {req_id}"})
            if not _commit_ok(test.get("source_commit")):
                evidence_issues.append({"code": "SOURCE_COMMIT_INVALID", "detail": f"{test_id} has no valid 40/64-hex source commit"})
            if not _hash_ok(test.get("configuration_sha256")):
                evidence_issues.append({"code": "CONFIGURATION_HASH_INVALID", "detail": f"{test_id} has no valid configuration SHA-256"})
            artifact_hashes = test.get("raw_artifact_sha256")
            if not isinstance(artifact_hashes, list) or not artifact_hashes or any(not _hash_ok(h) for h in artifact_hashes):
                evidence_issues.append({"code": "ARTIFACT_HASH_MISSING_OR_INVALID", "detail": f"{test_id} must reference at least one SHA-256 hashed raw/result artifact"})
            if evidence_class == "MEASURED_USER_STUDY":
                if not isinstance(test.get("governance_ref"), str) or not test["governance_ref"].strip():
                    evidence_issues.append({"code": "USER_STUDY_GOVERNANCE_MISSING", "detail": f"{test_id} lacks ethics/consent/data-governance provenance"})
            if evidence_class in MEASURED_CLASSES:
                if not isinstance(test.get("instrument_refs"), list) or not test["instrument_refs"]:
                    evidence_issues.append({"code": "INSTRUMENT_TRACEABILITY_MISSING", "detail": f"{test_id} measured evidence lacks instrument/reference records"})
                if not isinstance(test.get("calibration_refs"), list) or not test["calibration_refs"]:
                    evidence_issues.append({"code": "CALIBRATION_LINEAGE_MISSING", "detail": f"{test_id} measured evidence lacks calibration lineage"})
                if not isinstance(test.get("uncertainty_ref"), str) or not test["uncertainty_ref"].strip():
                    evidence_issues.append({"code": "UNCERTAINTY_RECORD_MISSING", "detail": f"{test_id} measured evidence lacks an uncertainty record"})
            if evidence_class == "INDEPENDENTLY_REPLICATED":
                if not isinstance(test.get("independent_review_ref"), str) or not test["independent_review_ref"].strip():
                    evidence_issues.append({"code": "INDEPENDENT_REVIEW_MISSING", "detail": f"{test_id} lacks a separately recorded independent replication/review reference"})

            if evidence_issues:
                unqualified_test_ids.add(str(test_id))
                all_tests_qualified = False
                local_issues.extend(evidence_issues)

        if all_tests_qualified and not local_issues:
            fully_closed_count += 1
            status = "CLOSED_FOR_REVIEW"
        else:
            status = "OPEN"
        for issue in local_issues:
            all_issues.append({"requirement_id": req_id, **issue})
        req_results.append({"requirement_id": req_id, "status": status, "issues": local_issues, "linked_tests": list(test_ids)})

    unmapped_test_ids = sorted(set(test_map) - linked_test_ids)
    if unmapped_test_ids:
        all_issues.append({"requirement_id": "__MATRIX__", "code": "UNMAPPED_TESTS", "detail": "tests are not referenced by any in-scope requirement: " + ", ".join(unmapped_test_ids)})

    active_requirements = [r for r in requirements if r.get("requirement_status") != "RETIRED"]
    if failed_test_ids:
        overall = "BLOCKED_FAILED_TEST"
    elif all_issues or fully_closed_count != len(active_requirements):
        overall = "OPEN"
    else:
        overall = "READY_FOR_INDEPENDENT_REVIEW"

    denominator = len(active_requirements)
    closure_fraction = 1.0 if denominator == 0 else fully_closed_count / denominator
    return {
        "schema_version": SCHEMA_VERSION,
        "matrix_id": matrix.get("matrix_id"),
        "profile_id": matrix.get("profile_id"),
        "baseline_commit": matrix.get("baseline_commit"),
        "overall_status": overall,
        "requirements_total": len(requirements),
        "requirements_active": denominator,
        "requirements_owner_approved": approved_count,
        "requirements_closed_for_review": fully_closed_count,
        "closure_fraction": closure_fraction,
        "failed_test_ids": sorted(failed_test_ids),
        "unqualified_test_ids": sorted(unqualified_test_ids),
        "unmapped_test_ids": unmapped_test_ids,
        "requirement_results": req_results,
        "issues": all_issues,
        "independent_review_required": True,
        "production_or_safety_release_authorized": False,
        "claims": [
            "This output evaluates traceability and evidence metadata only.",
            "READY_FOR_INDEPENDENT_REVIEW is not a product acceptance, safety certification, or release authorization.",
            "No planned, synthetic, simulated, measured, or independently replicated class is silently promoted to another class.",
        ],
    }
"