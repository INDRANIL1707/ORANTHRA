"""Attach P0 trace/admission provenance to the product verification matrix.

The importer records links and hashes; it never turns a planned test into PASS,
never changes a test's evidence class, and never closes a requirement. Physical
reviewers must resolve and inspect every artifact before updating disposition.
"""
from __future__ import annotations
import copy, hashlib, json, re
from collections.abc import Mapping
from typing import Any

SHA256_RE = re.compile(r"^[a-fA-F0-9]{64}$")
GIT_ID_RE = re.compile(r"^(?:[a-f0-9]{40}|[a-f0-9]{64})$")
SCHEMA_VERSION = "0.6.3"
P0_SCHEMA_VERSION = "0.6.2"
P0_PROCEDURE_LINKS: dict[str, tuple[str, ...]] = {
    "OR-TST-DATA-PROVENANCE": ("P0-M00", "P0-M09"),
    "OR-TST-CLOCK-EPOCH": ("P0-M04",),
    "OR-TST-OPTICAL-PUPIL-MAP": ("P0-M02", "P0-M03"),
    "OR-TST-CAPTURE-TO-PHOTON": ("P0-M06",),
    "OR-TST-POWER-THERMAL-TRACE": ("P0-M07",),
    "OR-TST-SOURCE-DISABLE": ("P0-M00", "P0-M08"),
    "OR-TST-LOST-ACK-RECONCILIATION": ("P0-M08",),
    "OR-TST-DATUM-THERMAL-DRIFT": ("P0-M01", "P0-M03", "P0-M07"),
    "OR-TST-AFE-ADC-INJECTION": ("P0-M05",),
}

def canonical_sha256(value: Any) -> str:
    """SHA-256 of canonical UTF-8 JSON (sorted keys, compact separators)."""
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def _unique_extend(target: list[str], values: list[str]) -> None:
    for value in values:
        if value and value not in target:
            target.append(value)

def _hashrefs(values: Any, location: str) -> list[str]:
    if not isinstance(values, list):
        raise ValueError(f"{location} must be an array of artifact hash references")
    hashes: list[str] = []
    for i, row in enumerate(values):
        if not isinstance(row, Mapping):
            raise ValueError(f"{location}[{i}] must be an object")
        digest = row.get("sha256")
        if not isinstance(digest, str) or not SHA256_RE.fullmatch(digest):
            raise ValueError(f"{location}[{i}].sha256 must be a 64-hex SHA-256")
        hashes.append(digest.lower())
    return hashes

def _manifest_metadata_issues(manifest: Mapping[str, Any], procedures: list[Mapping[str, Any]]) -> list[str]:
    issues: list[str] = []
    if manifest.get("run_status") != "CLOSED":
        issues.append(f"P0 run_status is {manifest.get('run_status')!r}, not CLOSED")
    if manifest.get("evidence_class") != "MEASURED_BENCH":
        issues.append(f"P0 evidence_class is {manifest.get('evidence_class')!r}, not MEASURED_BENCH")
    if manifest.get("review_state") != "INDEPENDENTLY_REVIEWED":
        issues.append(f"P0 review_state is {manifest.get('review_state')!r}, not INDEPENDENTLY_REVIEWED")
    instruments = manifest.get("instruments", [])
    if not instruments:
        issues.append("P0 manifest has no instruments")
    for instrument in instruments:
        if instrument.get("calibration_state") != "VALID_DOCUMENTED":
            issues.append(f"instrument {instrument.get('instrument_id')!r} lacks VALID_DOCUMENTED calibration")
        if not instrument.get("calibration_certificate_ref") or not instrument.get("reference_chain_ref"):
            issues.append(f"instrument {instrument.get('instrument_id')!r} lacks certificate/reference-chain references")
        if not instrument.get("stated_uncertainty_ref"):
            issues.append(f"instrument {instrument.get('instrument_id')!r} lacks a stated-uncertainty reference")
        if instrument.get("precheck_state") != "PASS" or instrument.get("postcheck_state") != "PASS":
            issues.append(f"instrument {instrument.get('instrument_id')!r} pre/post assurance is not PASS")
    mappings = manifest.get("timebase", {}).get("clock_mappings", [])
    if not mappings:
        issues.append("P0 manifest has no clock mappings")
    for mapping in mappings:
        for field in ("mapping_id", "validity_ref", "uncertainty_ref", "epoch", "clock_id"):
            if not mapping.get(field):
                issues.append(f"clock mapping is missing {field}")
    if manifest.get("timebase", {}).get("reset_policy") != "NEW_EPOCH_AND_REQUALIFY":
        issues.append("P0 timebase reset policy is not NEW_EPOCH_AND_REQUALIFY")
    for procedure in procedures:
        pid = procedure.get("procedure_id", "<unknown>")
        if procedure.get("result_state") != "VALID":
            issues.append(f"procedure {pid!r} result_state is not VALID")
        if not procedure.get("calibration_lineage"):
            issues.append(f"procedure {pid!r} has no calibration lineage")
        if not procedure.get("uncertainty_budget_ref"):
            issues.append(f"procedure {pid!r} has no uncertainty budget reference")
        if not procedure.get("raw_data_refs"):
            issues.append(f"procedure {pid!r} has no raw data artifact hashes")
        if not procedure.get("acceptance_requirement_ref") or not procedure.get("decision_rule_ref"):
            issues.append(f"procedure {pid!r} has no acceptance requirement/decision rule reference")
    return issues

def import_p0_evidence_links(
    matrix: Mapping[str, Any], manifest: Mapping[str, Any], *, source_commit: str,
    procedure_links: Mapping[str, tuple[str, ...] | list[str]] | None = None,
    procedure_instrument_links: Mapping[str, list[str]] | None = None,
    admission_report: Mapping[str, Any] | None = None,
    admission_test_id: str = "OR-TST-RESOURCE-ADMISSION",
) -> dict[str, Any]:
    """Attach provenance references only; preserve status and evidence class."""
    if not isinstance(matrix, Mapping) or matrix.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"matrix schema_version must be {SCHEMA_VERSION}")
    if not isinstance(manifest, Mapping) or manifest.get("schema_version") != P0_SCHEMA_VERSION:
        raise ValueError(f"manifest schema_version must be {P0_SCHEMA_VERSION}")
    if manifest.get("profile_id") != "P0_BENCH_REFERENCE":
        raise ValueError("P0 evidence importer accepts only P0_BENCH_REFERENCE")
    if not isinstance(source_commit, str) or not GIT_ID_RE.fullmatch(source_commit):
        raise ValueError("source_commit must be a 40- or 64-character lowercase Git object ID")
    out = copy.deepcopy(dict(matrix))
    tests = out.get("tests")
    if not isinstance(tests, list):
        raise ValueError("matrix.tests must be an array")
    test_map = {str(t.get("test_id")): t for t in tests}
    if len(test_map) != len(tests):
        raise ValueError("matrix contains duplicate test IDs")
    manifest_hash = canonical_sha256(manifest)
    configuration_hash = canonical_sha256(manifest.get("configuration", {}))
    manifest_artifacts = _hashrefs(manifest.get("artifacts"), "manifest.artifacts")
    procedure_rows = manifest.get("measurement_procedures")
    if not isinstance(procedure_rows, list):
        raise ValueError("manifest.measurement_procedures must be an array")
    procedure_map = {str(p.get("procedure_id")): p for p in procedure_rows}
    if len(procedure_map) != len(procedure_rows):
        raise ValueError("manifest contains duplicate procedure IDs")
    test_links = dict(procedure_links or P0_PROCEDURE_LINKS)
    record_issues = _manifest_metadata_issues(manifest, list(procedure_map.values()))
    report_links: list[dict[str, Any]] = []
    linked_tests: set[str] = set()
    run_hashes = [manifest_hash]
    declared_instrument_ids = {str(i.get("instrument_id")) for i in manifest.get("instruments", []) if i.get("instrument_id")}
    explicit_instrument_links = dict(procedure_instrument_links or {})
    for test_id, procedure_ids_raw in test_links.items():
        if test_id not in test_map:
            report_links.append({"test_id": test_id, "status": "TARGET_TEST_MISSING", "closure_effect": "NONE", "issues": ["target test does not exist in the matrix"]})
            continue
        linked_tests.add(test_id)
        test = test_map[test_id]
        procedure_ids = list(procedure_ids_raw)
        selected = [procedure_map[pid] for pid in procedure_ids if pid in procedure_map]
        missing_procedures = [pid for pid in procedure_ids if pid not in procedure_map]
        raw_hashes = list(run_hashes)
        calibration_refs: list[str] = []
        uncertainty_refs: list[str] = []
        for row in selected:
            raw_hashes.extend(_hashrefs(row.get("raw_data_refs", []), f"procedure {row.get('procedure_id')}.raw_data_refs"))
            _unique_extend(calibration_refs, list(row.get("calibration_lineage", [])))
            if row.get("uncertainty_budget_ref"):
                _unique_extend(uncertainty_refs, [str(row["uncertainty_budget_ref"])])
        # A run-level instrument register is not proof that every instrument served every measurand.
        instrument_ids: list[str] = []
        link_issues: list[str] = []
        for pid in procedure_ids:
            refs = explicit_instrument_links.get(pid, [])
            if not isinstance(refs, list):
                link_issues.append(f"procedure instrument mapping for {pid!r} must be a list")
                refs = []
            for instrument_id in refs:
                if instrument_id not in declared_instrument_ids:
                    link_issues.append(f"procedure {pid!r} references undeclared instrument {instrument_id!r}")
                else:
                    _unique_extend(instrument_ids, [instrument_id])
        test["source_commit"] = source_commit
        test["configuration_sha256"] = configuration_hash
        test["raw_artifact_sha256"] = sorted(set(h.lower() for h in raw_hashes))
        test["instrument_refs"] = instrument_ids
        test["calibration_refs"] = calibration_refs
        test["uncertainty_ref"] = ";".join(uncertainty_refs) if uncertainty_refs else None
        test["notes"] = (str(test.get("notes", "")) + f" P0 trace linked: run={manifest.get('run_id')}; manifest_sha256={manifest_hash}; procedures={','.join(procedure_ids)}. Status/evidence class preserved by importer.").strip()
        link_issues.extend(record_issues)
        if missing_procedures:
            link_issues.extend(f"required P0 procedure {pid!r} missing" for pid in missing_procedures)
        if not procedure_ids:
            link_issues.append("no P0 procedure mapping was supplied")
        if not selected:
            link_issues.append("no selected P0 procedure was resolved")
        requirement_ids = {str(r.get("requirement_id")) for r in out.get("requirements", [])}
        for row in selected:
            requirement_ref = row.get("acceptance_requirement_ref")
            if requirement_ref and requirement_ref not in requirement_ids:
                link_issues.append(f"procedure {row.get('procedure_id')!r} references unknown requirement {requirement_ref!r}")
        report_links.append({
            "test_id": test_id, "linked_procedure_ids": procedure_ids,
            "resolved_procedure_count": len(selected), "missing_procedure_ids": missing_procedures,
            "provenance_status": "METADATA_COMPLETE_FOR_REVIEW" if not link_issues else "PROVENANCE_INCOMPLETE",
            "evidence_class_preserved": test.get("evidence_class"), "test_status_preserved": test.get("test_status"),
            "closure_effect": "NONE", "issues": link_issues,
        })
    if admission_report is not None:
        if admission_test_id not in test_map:
            report_links.append({"test_id": admission_test_id, "status": "TARGET_TEST_MISSING", "closure_effect": "NONE", "issues": ["admission target test does not exist"]})
        else:
            report_hash = canonical_sha256(admission_report)
            test = test_map[admission_test_id]
            test["source_commit"] = source_commit
            test["configuration_sha256"] = configuration_hash
            hashes = list(test.get("raw_artifact_sha256", []))
            _unique_extend(hashes, [report_hash])
            test["raw_artifact_sha256"] = sorted(set(h.lower() for h in hashes))
            test["notes"] = (str(test.get("notes", "")) + f" Resource-admission report linked by canonical SHA-256={report_hash}; report status/evidence class do not independently close this test.").strip()
            report_links.append({
                "test_id": admission_test_id, "linked_report_sha256": report_hash,
                "report_status": admission_report.get("screen_status", admission_report.get("status", "UNKNOWN")),
                "evidence_class_preserved": test.get("evidence_class"), "test_status_preserved": test.get("test_status"),
                "closure_effect": "NONE", "issues": ["rate-envelope output is not a deadline/WCET or physical-system acceptance result"],
            })
    return {
        "schema_version": SCHEMA_VERSION, "importer_id": "OR-EVIDENCE-IMPORTER-P0-v0.6.3",
        "source_commit": source_commit, "manifest_sha256_canonical_json": manifest_hash,
        "manifest_artifact_sha256": manifest_artifacts, "configuration_sha256_canonical_json": configuration_hash,
        "manifest_run_id": manifest.get("run_id"), "manifest_run_status": manifest.get("run_status"),
        "manifest_evidence_class": manifest.get("evidence_class"), "manifest_review_state": manifest.get("review_state"),
        "result_matrix": out, "links": report_links,
        "all_tests_preserved": all(
            test_map[test_id].get("test_status") == next(t for t in matrix.get("tests", []) if t.get("test_id") == test_id).get("test_status")
            and test_map[test_id].get("evidence_class") == next(t for t in matrix.get("tests", []) if t.get("test_id") == test_id).get("evidence_class")
            for test_id in linked_tests
        ),
        "production_or_safety_release_authorized": False,
        "claims": ["Evidence importer attaches provenance metadata only.", "It never sets test_status to PASS and never changes evidence_class.", "Manifest/schema conformance and a resource-rate report do not establish physical performance, WCET, deadlines or safety."],
    }
