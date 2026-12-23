from __future__ import annotations
import copy
import json
from pathlib import Path
import pytest

from hardware.models.verification_gate import evaluate_verification_matrix

ROOT = Path(__file__).resolve().parents[1]
BASELINE = json.loads((ROOT / "experiments/v0.6/verification_matrix_baseline.v0.6.3.json").read_text())


def make_fully_evidenced_matrix():
    matrix = copy.deepcopy(BASELINE)
    for req in matrix["requirements"]:
        if req["requirement_status"] == "RETIRED":
            continue
        req["requirement_status"] = "APPROVED"
        req["approval_ref"] = f"ADR:{req['requirement_id']}"
        req["owner_role"] = "system-owner"
    for test in matrix["tests"]:
        req = next(r for r in matrix["requirements"] if test["test_id"] in r["acceptance_test_ids"])
        test["test_status"] = "PASS"
        test["evidence_class"] = req["allowed_evidence_classes"][0]
        test["raw_artifact_sha256"] = ["9" * 64]
        if test["evidence_class"] in {"MEASURED_BENCH", "MEASURED_USER_STUDY", "INDEPENDENTLY_REPLICATED"}:
            test["instrument_refs"] = ["INSTRUMENT-TRACE-001"]
            test["calibration_refs"] = ["CAL-C0-001", "CAL-C2-001"]
            test["uncertainty_ref"] = "UNCERTAINTY-001"
        if test["evidence_class"] == "INDEPENDENTLY_REPLICATED":
            test["independent_review_ref"] = "INDEPENDENT-REVIEW-001"
        if test["evidence_class"] == "MEASURED_USER_STUDY":
            test["governance_ref"] = "GOVERNANCE-APPROVAL-001"
    return matrix


def test_baseline_is_schema_like_valid_but_expected_open():
    result = evaluate_verification_matrix(BASELINE)
    assert result["overall_status"] == "OPEN"
    assert result["requirements_active"] == 10
    assert result["requirements_owner_approved"] == 0
    assert result["requirements_closed_for_review"] == 0
    assert result["production_or_safety_release_authorized"] is False
    assert "ACCEPTANCE_TEST_NOT_EXECUTED" in {issue["code"] for issue in result["issues"]}


def test_fully_linked_and_qualified_matrix_stops_at_independent_review():
    result = evaluate_verification_matrix(make_fully_evidenced_matrix())
    assert result["overall_status"] == "READY_FOR_INDEPENDENT_REVIEW"
    assert result["requirements_closed_for_review"] == result["requirements_active"]
    assert result["independent_review_required"] is True
    assert result["production_or_safety_release_authorized"] is False


def test_requirement_cannot_close_without_approval_reference():
    matrix = make_fully_evidenced_matrix()
    matrix["requirements"][0].pop("approval_ref")
    result = evaluate_verification_matrix(matrix)
    assert result["overall_status"] == "OPEN"
    assert "APPROVAL_REFERENCE_MISSING" in {x["code"] for x in result["issues"]}


def test_failed_acceptance_test_blocks_gate():
    matrix = copy.deepcopy(BASELINE)
    matrix["requirements"][0]["requirement_status"] = "APPROVED"
    matrix["requirements"][0]["approval_ref"] = "ADR:test"
    matrix["requirements"][0]["owner_role"] = "system-owner"
    matrix["tests"][0]["test_status"] = "FAIL"
    result = evaluate_verification_matrix(matrix)
    assert result["overall_status"] == "BLOCKED_FAILED_TEST"
    assert result["failed_test_ids"] == [matrix["tests"][0]["test_id"]]


def test_planned_test_never_counts_as_pass():
    matrix = copy.deepcopy(BASELINE)
    matrix["requirements"][0]["requirement_status"] = "APPROVED"
    matrix["requirements"][0]["approval_ref"] = "ADR:test"
    matrix["requirements"][0]["owner_role"] = "system-owner"
    result = evaluate_verification_matrix(matrix)
    assert result["overall_status"] == "OPEN"
    assert "ACCEPTANCE_TEST_NOT_EXECUTED" in {x["code"] for x in result["issues"]}


def test_disallowed_evidence_class_does_not_close_requirement():
    matrix = make_fully_evidenced_matrix()
    target = next(r for r in matrix["requirements"] if r["requirement_id"] == "OPT-001")
    test = next(t for t in matrix["tests"] if t["test_id"] == target["acceptance_test_ids"][0])
    test["evidence_class"] = "SYNTHETIC"
    result = evaluate_verification_matrix(matrix)
    assert result["overall_status"] == "OPEN"
    assert test["test_id"] in result["unqualified_test_ids"]
    assert "EVIDENCE_CLASS_NOT_ALLOWED" in {x["code"] for x in result["issues"]}


@pytest.mark.parametrize("field,code", [
    ("instrument_refs", "INSTRUMENT_TRACEABILITY_MISSING"),
    ("calibration_refs", "CALIBRATION_LINEAGE_MISSING"),
    ("uncertainty_ref", "UNCERTAINTY_RECORD_MISSING"),
])
def test_measured_bench_evidence_needs_instrument_calibration_uncertainty(field, code):
    matrix = make_fully_evidenced_matrix()
    test = next(t for t in matrix["tests"] if t["test_id"] == "OR-TST-OPTICAL-PUPIL-MAP")
    test[field] = [] if field in {"instrument_refs", "calibration_refs"} else None
    result = evaluate_verification_matrix(matrix)
    assert result["overall_status"] == "OPEN"
    assert code in {x["code"] for x in result["issues"]}


def test_independent_replication_requires_a_review_reference():
    matrix = make_fully_evidenced_matrix()
    test = next(t for t in matrix["tests"] if t["test_id"] == "OR-TST-OPTICAL-PUPIL-MAP")
    test["evidence_class"] = "INDEPENDENTLY_REPLICATED"
    test["independent_review_ref"] = None
    result = evaluate_verification_matrix(matrix)
    assert result["overall_status"] == "OPEN"
    assert "INDEPENDENT_REVIEW_MISSING" in {x["code"] for x in result["issues"]}


def test_invalid_hashes_make_a_pass_record_unqualified():
    matrix = make_fully_evidenced_matrix()
    matrix["tests"][0]["configuration_sha256"] = "not-a-hash"
    result = evaluate_verification_matrix(matrix)
    assert result["overall_status"] == "OPEN"
    assert "CONFIGURATION_HASH_INVALID" in {x["code"] for x in result["issues"]}


def test_unknown_acceptance_test_reference_is_open_not_silently_ignored():
    matrix = copy.deepcopy(BASELINE)
    matrix["requirements"][0]["acceptance_test_ids"] = ["OR-TST-DOES-NOT-EXIST"]
    result = evaluate_verification_matrix(matrix)
    assert result["overall_status"] == "OPEN"
    assert "ACCEPTANCE_TEST_MISSING" in {x["code"] for x in result["issues"]}


def test_duplicate_requirement_ids_are_rejected():
    matrix = copy.deepcopy(BASELINE)
    matrix["requirements"].append(copy.deepcopy(matrix["requirements"][0]))
    with pytest.raises(ValueError, match="must be unique"):
        evaluate_verification_matrix(matrix)


def test_unmapped_tests_are_visible_and_keep_matrix_open():
    matrix = copy.deepcopy(BASELINE)
    extra = copy.deepcopy(matrix["tests"][0])
    extra["test_id"] = "OR-TST-UNMAPPED-EXPERIMENT"
    matrix["tests"].append(extra)
    result = evaluate_verification_matrix(matrix)
    assert result["overall_status"] == "OPEN"
    assert "OR-TST-UNMAPPED-EXPERIMENT" in result["unmapped_test_ids"]
    assert "UNMAPPED_TESTS" in {x["code"] for x in result["issues"]}


def test_deferred_requirement_does_not_count_as_closed():
    matrix = make_fully_evidenced_matrix()
    matrix["requirements"][0]["requirement_status"] = "DEFERRED"
    result = evaluate_verification_matrix(matrix)
    assert result["overall_status"] == "OPEN"
    assert "REQUIREMENT_DEFERRED" in {x["code"] for x in result["issues"]}


def test_wrong_schema_version_rejected():
    matrix = copy.deepcopy(BASELINE)
    matrix["schema_version"] = "0.6.2"
    with pytest.raises(ValueError, match="schema_version"):
        evaluate_verification_matrix(matrix)


def test_empty_acceptance_test_list_rejected():
    matrix = copy.deepcopy(BASELINE)
    matrix["requirements"][0]["acceptance_test_ids"] = []
    with pytest.raises(ValueError, match="acceptance_test_ids"):
        evaluate_verification_matrix(matrix)


def test_measured_user_study_requires_governance_reference():
    matrix = make_fully_evidenced_matrix()
    req = next(r for r in matrix["requirements"] if r["requirement_id"] == "NEU-001")
    req["allowed_evidence_classes"] = ["MEASURED_USER_STUDY"]
    test = next(t for t in matrix["tests"] if t["test_id"] == req["acceptance_test_ids"][0])
    test["evidence_class"] = "MEASURED_USER_STUDY"
    test["governance_ref"] = None
    result = evaluate_verification_matrix(matrix)
    assert result["overall_status"] == "OPEN"
    assert "USER_STUDY_GOVERNANCE_MISSING" in {x["code"] for x in result["issues"]}


def test_design_only_record_never_closes_a_requirement():
    matrix = make_fully_evidenced_matrix()
    test = matrix["tests"][0]
    target = next(r for r in matrix["requirements"] if test["test_id"] in r["acceptance_test_ids"])
    target["allowed_evidence_classes"] = ["TEST_DESIGN_ONLY"]
    test["evidence_class"] = "TEST_DESIGN_ONLY"
    result = evaluate_verification_matrix(matrix)
    assert result["overall_status"] == "OPEN"
    assert "DESIGN_ONLY_IS_NOT_RESULT_EVIDENCE" in {x["code"] for x in result["issues"]}
"