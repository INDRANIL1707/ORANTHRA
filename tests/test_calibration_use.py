from __future__ import annotations

import pytest

from oranthra.calibration_graph import (
    CalibrationGraph,
    CalibrationLevel,
    CalibrationRecord,
    CalibrationStatus,
    EvidenceClass,
)
from oranthra.calibration_use import (
    CalibrationUseRejection,
    CalibrationUseRequirement,
    CalibrationUseStatus,
    evaluate_calibration_use,
)


def rec(record_id, level, *, parents=(), evidence=EvidenceClass.MEASURED_BENCH, trigger="changed"):
    return CalibrationRecord(
        record_id=record_id,
        level=level,
        kind=record_id,
        parent_ids=tuple(parents),
        fingerprints=((record_id, f"{record_id}-v1"),),
        invalidation_triggers=(trigger,),
        created_at_ns=0,
        valid_from_ns=0,
        valid_until_ns=None,
        evidence_class=evidence,
        source_sha256=("a" * 64,),
        units=(),
    )


def spatial_graph(root_evidence=EvidenceClass.MEASURED_BENCH):
    root = rec("reference", CalibrationLevel.C0_REFERENCE, evidence=root_evidence)
    camera = rec("camera-transfer", CalibrationLevel.C1_CHANNEL_TRANSFER, parents=("reference",))
    spatial = rec("spatial-transform", CalibrationLevel.C2_TIME_GEOMETRY, parents=("camera-transfer",))
    model = rec("gaze-probability", CalibrationLevel.C3_MODEL_UNCERTAINTY, parents=("spatial-transform",))
    return CalibrationGraph((model, spatial, camera, root))


def assessment(graph, triggers=()):
    return graph.assess(
        current_fingerprints={
            "reference": "reference-v1",
            "camera-transfer": "camera-transfer-v1",
            "spatial-transform": "spatial-transform-v1",
            "gaze-probability": "gaze-probability-v1",
        },
        changed_triggers=triggers,
        now_ns=100,
    )


def requirement(target="spatial-transform", levels=None, evidence=None):
    return CalibrationUseRequirement(
        consumer_id="SIE.world-overlay",
        target_record_id=target,
        required_levels=frozenset(levels or {
            CalibrationLevel.C0_REFERENCE,
            CalibrationLevel.C1_CHANNEL_TRANSFER,
            CalibrationLevel.C2_TIME_GEOMETRY,
        }),
        allowed_evidence_classes=frozenset(evidence or {EvidenceClass.MEASURED_BENCH}),
    )


def test_spatial_consumer_accepts_complete_measured_c0_c1_c2_lineage():
    graph = spatial_graph()
    decision = evaluate_calibration_use(graph, assessment(graph), requirement())
    assert decision.status is CalibrationUseStatus.ACCEPTED
    assert decision.missing_required_levels == ()
    assert decision.disallowed_evidence_records == ()
    assert decision.authorizes_execution is False


def test_model_consumer_can_require_c3_without_implicitly_requiring_c4():
    graph = spatial_graph()
    req = requirement(
        target="gaze-probability",
        levels={
            CalibrationLevel.C0_REFERENCE,
            CalibrationLevel.C1_CHANNEL_TRANSFER,
            CalibrationLevel.C2_TIME_GEOMETRY,
            CalibrationLevel.C3_MODEL_UNCERTAINTY,
        },
    )
    decision = evaluate_calibration_use(graph, assessment(graph), req)
    assert decision.accepted
    assert CalibrationLevel.C4_USER_TASK_ADAPTATION not in req.required_levels


def test_missing_lower_level_lineage_rejects_higher_calibration():
    root = rec("reference", CalibrationLevel.C0_REFERENCE)
    spatial = rec("spatial-transform", CalibrationLevel.C2_TIME_GEOMETRY, parents=("reference",))
    graph = CalibrationGraph((root, spatial))
    report = graph.assess(
        current_fingerprints={"reference": "reference-v1", "spatial-transform": "spatial-transform-v1"},
        now_ns=100,
    )
    decision = evaluate_calibration_use(graph, report, requirement())
    assert decision.status is CalibrationUseStatus.REJECTED
    assert CalibrationLevel.C1_CHANNEL_TRANSFER in decision.missing_required_levels
    assert CalibrationUseRejection.REQUIRED_LEVEL_MISSING in decision.rejection_codes


def test_stale_ancestor_rejects_use_even_when_target_is_explicitly_selected():
    graph = spatial_graph()
    report = assessment(graph, triggers=("changed",))
    decision = evaluate_calibration_use(graph, report, requirement())
    assert decision.status is CalibrationUseStatus.REJECTED
    assert CalibrationUseRejection.TARGET_STATUS_NOT_VALID in decision.rejection_codes
    assert CalibrationUseRejection.ANCESTOR_STATUS_NOT_VALID in decision.rejection_codes


def test_synthetic_evidence_is_rejected_by_measured_only_consumer():
    graph = spatial_graph(root_evidence=EvidenceClass.SYNTHETIC_FIXTURE)
    decision = evaluate_calibration_use(graph, assessment(graph), requirement())
    assert decision.status is CalibrationUseStatus.REJECTED
    assert CalibrationUseRejection.EVIDENCE_CLASS_NOT_ALLOWED in decision.rejection_codes
    assert "reference" in decision.disallowed_evidence_records


def test_missing_target_record_is_rejected():
    graph = spatial_graph()
    decision = evaluate_calibration_use(
        graph, assessment(graph), requirement(target="missing-record")
    )
    assert decision.status is CalibrationUseStatus.REJECTED
    assert decision.rejection_codes == (CalibrationUseRejection.TARGET_RECORD_MISSING,)


def test_policy_must_name_nonempty_consumer_requirements():
    with pytest.raises(ValueError):
        CalibrationUseRequirement(
            "SIE", "spatial-transform", frozenset(), frozenset({EvidenceClass.MEASURED_BENCH})
        )
    with pytest.raises(ValueError):
        CalibrationUseRequirement(
            "SIE", "spatial-transform",
            frozenset({CalibrationLevel.C2_TIME_GEOMETRY}), frozenset()
        )
