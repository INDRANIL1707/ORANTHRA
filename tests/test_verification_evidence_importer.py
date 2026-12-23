from __future__ import annotations
import copy, json
from pathlib import Path
import pytest
from hardware.models.verification_evidence_importer import canonical_sha256, import_p0_evidence_links
ROOT=Path(__file__).resolve().parents[1]
MATRIX=json.loads((ROOT/"experiments/v0.6/verification_matrix_baseline.v0.6.3.json").read_text())
MANIFEST=json.loads((ROOT/"experiments/v0.6/verification_import_fixture.p0.v0.6.3.json").read_text())
COMMIT="639d30027616ccab0173e2a6178dd9f0b0ab5166ce65b276e964ca68f0aaa520"

def test_canonical_hash_stable_under_key_order():
    assert canonical_sha256({"a":1,"b":{"z":2,"y":3}})==canonical_sha256({"b":{"y":3,"z":2},"a":1})
    assert len(canonical_sha256({"fixture":True}))==64

def test_fixture_links_hashes_without_promotion():
    original=copy.deepcopy(MATRIX)
    result=import_p0_evidence_links(MATRIX,MANIFEST,source_commit=COMMIT,admission_report={"screen_status":"CONDITIONAL_RATE_FEASIBLE_ASSUMPTIONS","evidence_complete":False})
    linked=result["result_matrix"]
    assert result["manifest_run_status"]=="PLANNED" and result["production_or_safety_release_authorized"] is False
    assert result["all_tests_preserved"] is True and MATRIX==original
    for before,after in zip(original["tests"],linked["tests"]):
        assert after["test_status"]==before["test_status"] and after["evidence_class"]==before["evidence_class"]
    optical=next(t for t in linked["tests"] if t["test_id"]=="OR-TST-OPTICAL-PUPIL-MAP")
    assert optical["configuration_sha256"]==result["configuration_sha256_canonical_json"]
    assert result["manifest_sha256_canonical_json"] in optical["raw_artifact_sha256"]
    assert any(x["test_id"]=="OR-TST-RESOURCE-ADMISSION" and x["closure_effect"]=="NONE" for x in result["links"])

def test_complete_manifest_metadata_still_does_not_set_pass():
    manifest=copy.deepcopy(MANIFEST); manifest["run_status"]="CLOSED"; manifest["evidence_class"]="MEASURED_BENCH"; manifest["review_state"]="INDEPENDENTLY_REVIEWED"
    manifest["timebase"]["clock_mappings"]=[{"clock_id":"CLOCK-1","epoch":"EPOCH-1","mapping_id":"MAP-1","validity_ref":"VALIDITY-1","uncertainty_ref":"UNCERTAINTY-CLOCK-1"}]
    for inst in manifest["instruments"]:
        inst.update({"calibration_state":"VALID_DOCUMENTED","calibration_certificate_ref":"CERT-1","reference_chain_ref":"REF-CHAIN-1","stated_uncertainty_ref":"UNCERTAINTY-INSTRUMENT-1","precheck_state":"PASS","postcheck_state":"PASS"})
    for i,p in enumerate(manifest["measurement_procedures"]):
        p["result_state"]="VALID"; p["raw_data_refs"]=[{"artifact_id":f"raw-{i}","uri":f"artifact://raw-{i}","sha256":f"{i+2:064x}","media_type":"application/octet-stream"}]
    instrument_links={p["procedure_id"]:[manifest["instruments"][0]["instrument_id"]] for p in manifest["measurement_procedures"]}
    result=import_p0_evidence_links(MATRIX,manifest,source_commit=COMMIT,procedure_instrument_links=instrument_links)
    assert all(x["provenance_status"]=="METADATA_COMPLETE_FOR_REVIEW" for x in result["links"] if "provenance_status" in x)
    assert result["all_tests_preserved"] and all(t["test_status"]=="PLANNED" for t in result["result_matrix"]["tests"])
    assert all(t["evidence_class"]=="TEST_DESIGN_ONLY" for t in result["result_matrix"]["tests"])

def test_wrong_schema_version_rejected():
    m=copy.deepcopy(MANIFEST); m["schema_version"]="0.1"
    with pytest.raises(ValueError,match="schema_version"): import_p0_evidence_links(MATRIX,m,source_commit=COMMIT)

def test_wrong_profile_rejected():
    m=copy.deepcopy(MANIFEST); m["profile_id"]="P2_BINOCULAR_SPATIAL"
    with pytest.raises(ValueError,match="P0_BENCH_REFERENCE"): import_p0_evidence_links(MATRIX,m,source_commit=COMMIT)

@pytest.mark.parametrize("bad",["","xyz","g"*64,"0"*39])
def test_invalid_source_commit_rejected(bad):
    with pytest.raises(ValueError,match="source_commit"): import_p0_evidence_links(MATRIX,MANIFEST,source_commit=bad)

def test_bad_artifact_hash_rejected():
    m=copy.deepcopy(MANIFEST); m["artifacts"][0]["sha256"]="nope"
    with pytest.raises(ValueError,match="SHA-256"): import_p0_evidence_links(MATRIX,m,source_commit=COMMIT)

def test_missing_procedure_reported():
    r=import_p0_evidence_links(MATRIX,MANIFEST,source_commit=COMMIT,procedure_links={"OR-TST-CAPTURE-TO-PHOTON":["P0-M-DOES-NOT-EXIST"]})
    row=next(x for x in r["links"] if x["test_id"]=="OR-TST-CAPTURE-TO-PHOTON")
    assert row["missing_procedure_ids"]==["P0-M-DOES-NOT-EXIST"] and row["provenance_status"]=="PROVENANCE_INCOMPLETE"

def test_admission_report_hash_does_not_imply_pass():
    report={"screen_status":"RATE_FEASIBLE_UNDER_DECLARED_EVIDENCE","claims":["rate only"]}
    r=import_p0_evidence_links(MATRIX,MANIFEST,source_commit=COMMIT,admission_report=report)
    t=next(t for t in r["result_matrix"]["tests"] if t["test_id"]=="OR-TST-RESOURCE-ADMISSION")
    assert canonical_sha256(report) in t["raw_artifact_sha256"] and t["test_status"]=="PLANNED" and t["evidence_class"]=="TEST_DESIGN_ONLY"

def test_duplicate_test_ids_rejected():
    m=copy.deepcopy(MATRIX); m["tests"].append(copy.deepcopy(m["tests"][0]))
    with pytest.raises(ValueError,match="duplicate test IDs"): import_p0_evidence_links(m,MANIFEST,source_commit=COMMIT)

def test_empty_procedure_mapping_visible():
    r=import_p0_evidence_links(MATRIX,MANIFEST,source_commit=COMMIT,procedure_links={"OR-TST-CAPTURE-TO-PHOTON":[]})
    row=next(x for x in r["links"] if x["test_id"]=="OR-TST-CAPTURE-TO-PHOTON")
    assert row["provenance_status"]=="PROVENANCE_INCOMPLETE" and any("no P0 procedure mapping" in z for z in row["issues"])

def test_run_level_instruments_not_assigned_without_mapping():
    r=import_p0_evidence_links(MATRIX,MANIFEST,source_commit=COMMIT)
    t=next(t for t in r["result_matrix"]["tests"] if t["test_id"]=="OR-TST-OPTICAL-PUPIL-MAP")
    assert t["instrument_refs"]==[] and r["manifest_artifact_sha256"]==[MANIFEST["artifacts"][0]["sha256"]]
