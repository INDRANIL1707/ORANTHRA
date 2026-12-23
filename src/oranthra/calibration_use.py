"""Consumer-specific calibration lineage and evidence gate.

This is an evidence-use decision only. It does not authorize actions, verify physical
truth, or replace the engine's own safety/authority policy.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Mapping

from oranthra.calibration_graph import (
    CalibrationAssessmentReport,
    CalibrationGraph,
    CalibrationLevel,
    CalibrationStatus,
    EvidenceClass,
)


class CalibrationUseStatus(str, Enum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class CalibrationUseRejection(str, Enum):
    TARGET_RECORD_MISSING = "target_record_missing"
    TARGET_STATUS_NOT_VALID = "target_status_not_valid"
    ANCESTOR_STATUS_NOT_VALID = "ancestor_status_not_valid"
    REQUIRED_LEVEL_MISSING = "required_level_missing"
    EVIDENCE_CLASS_NOT_ALLOWED = "evidence_class_not_allowed"


@dataclass(frozen=True)
class CalibrationUseRequirement:
    consumer_id: str
    target_record_id: str
    required_levels: frozenset[CalibrationLevel]
    allowed_evidence_by_level: tuple[tuple[CalibrationLevel, frozenset[EvidenceClass]], ...]

    def __post_init__(self) -> None:
        for name in ("consumer_id", "target_record_id"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.required_levels, frozenset) or not self.required_levels:
            raise ValueError("required_levels must be a non-empty frozenset")
        if any(not isinstance(level, CalibrationLevel) for level in self.required_levels):
            raise ValueError("required_levels contains an unknown calibration level")
        if not isinstance(self.allowed_evidence_by_level, tuple) or not self.allowed_evidence_by_level:
            raise ValueError("allowed_evidence_by_level must be a non-empty immutable tuple")
        seen_levels: set[CalibrationLevel] = set()
        for item in self.allowed_evidence_by_level:
            if not isinstance(item, tuple) or len(item) != 2:
                raise ValueError("evidence policy entries must be (level, allowed-classes) tuples")
            level, classes = item
            if not isinstance(level, CalibrationLevel):
                raise ValueError("evidence policy contains an unknown calibration level")
            if level in seen_levels:
                raise ValueError("evidence policy contains a duplicate calibration level")
            if not isinstance(classes, frozenset) or not classes:
                raise ValueError("each evidence policy level needs a non-empty allowed class set")
            if any(not isinstance(evidence, EvidenceClass) for evidence in classes):
                raise ValueError("evidence policy contains an unknown evidence class")
            seen_levels.add(level)
        if not self.required_levels.issubset(seen_levels):
            raise ValueError("every required calibration level needs an evidence policy")

    @classmethod
    def from_mapping(cls, value: Mapping[str, object]) -> "CalibrationUseRequirement":
        required = {
            "consumer_id", "target_record_id", "required_levels", "allowed_evidence_by_level"
        }
        if not isinstance(value, Mapping) or set(value) != required:
            raise ValueError("calibration-use requirement has missing or unsupported fields")
        required_levels = value["required_levels"]
        evidence_map = value["allowed_evidence_by_level"]
        if not isinstance(required_levels, list) or not isinstance(evidence_map, Mapping):
            raise ValueError("required_levels must be an array and evidence policy must be an object")
        policies = []
        for level_name, classes in evidence_map.items():
            if not isinstance(level_name, str) or not isinstance(classes, list):
                raise ValueError("evidence policy values must be arrays keyed by CAL level")
            policies.append((
                CalibrationLevel(level_name),
                frozenset(EvidenceClass(item) for item in classes),
            ))
        return cls(
            consumer_id=value["consumer_id"],
            target_record_id=value["target_record_id"],
            required_levels=frozenset(CalibrationLevel(item) for item in required_levels),
            allowed_evidence_by_level=tuple(sorted(policies, key=lambda item: item[0].value)),
        )

    def to_mapping(self) -> dict[str, object]:
        return {
            "consumer_id": self.consumer_id,
            "target_record_id": self.target_record_id,
            "required_levels": sorted(level.value for level in self.required_levels),
            "allowed_evidence_by_level": {
                level.value: sorted(item.value for item in classes)
                for level, classes in sorted(self.allowed_evidence_by_level, key=lambda item: item[0].value)
            },
        }


@dataclass(frozen=True)
class CalibrationUseDecision:
    consumer_id: str
    target_record_id: str
    status: CalibrationUseStatus
    rejection_codes: tuple[CalibrationUseRejection, ...]
    lineage_record_ids: tuple[str, ...]
    missing_required_levels: tuple[CalibrationLevel, ...]
    disallowed_evidence_records: tuple[str, ...]

    @property
    def accepted(self) -> bool:
        return self.status is CalibrationUseStatus.ACCEPTED

    @property
    def authorizes_execution(self) -> bool:
        """A calibration lineage decision is never an action-authority token."""
        return False


def _lineage_ids(graph: CalibrationGraph, target_record_id: str) -> tuple[str, ...]:
    record_map = {record.record_id: record for record in graph.records}
    if target_record_id not in record_map:
        return ()
    visited: set[str] = set()

    def visit(record_id: str) -> None:
        if record_id in visited:
            return
        visited.add(record_id)
        for parent_id in record_map[record_id].parent_ids:
            visit(parent_id)

    visit(target_record_id)
    return tuple(record.record_id for record in graph.records if record.record_id in visited)


def evaluate_calibration_use(
    graph: CalibrationGraph,
    assessment: CalibrationAssessmentReport,
    requirement: CalibrationUseRequirement,
) -> CalibrationUseDecision:
    """Require a valid target, valid ancestry, required CAL levels and evidence classes."""
    if not isinstance(graph, CalibrationGraph):
        raise TypeError("graph must be a CalibrationGraph")
    if assessment.graph_sha256 != graph.graph_sha256:
        raise ValueError("assessment belongs to a different calibration graph")
    if not isinstance(requirement, CalibrationUseRequirement):
        raise TypeError("requirement must be a CalibrationUseRequirement")

    record_map = {record.record_id: record for record in graph.records}
    if requirement.target_record_id not in record_map:
        return CalibrationUseDecision(
            requirement.consumer_id,
            requirement.target_record_id,
            CalibrationUseStatus.REJECTED,
            (CalibrationUseRejection.TARGET_RECORD_MISSING,),
            (),
            tuple(sorted(requirement.required_levels, key=lambda level: level.value)),
            (),
        )

    lineage = _lineage_ids(graph, requirement.target_record_id)
    statuses = {entry.record_id: entry.status for entry in assessment.entries}
    lineage_statuses = {
        record_id: statuses.get(record_id, CalibrationStatus.UNVERIFIED)
        for record_id in lineage
    }
    target_status = lineage_statuses[requirement.target_record_id]

    present_levels = {record_map[record_id].level for record_id in lineage}
    missing_levels = tuple(sorted(
        requirement.required_levels - present_levels,
        key=lambda level: level.value,
    ))
    evidence_policy = dict(requirement.allowed_evidence_by_level)
    disallowed = tuple(
        record_id for record_id in lineage
        if record_map[record_id].level not in evidence_policy
        or record_map[record_id].evidence_class not in evidence_policy.get(record_map[record_id].level, frozenset())
    )

    reasons: list[CalibrationUseRejection] = []
    if target_status is not CalibrationStatus.VALID:
        reasons.append(CalibrationUseRejection.TARGET_STATUS_NOT_VALID)
    if any(status is not CalibrationStatus.VALID for status in lineage_statuses.values()):
        reasons.append(CalibrationUseRejection.ANCESTOR_STATUS_NOT_VALID)
    if missing_levels:
        reasons.append(CalibrationUseRejection.REQUIRED_LEVEL_MISSING)
    if disallowed:
        reasons.append(CalibrationUseRejection.EVIDENCE_CLASS_NOT_ALLOWED)

    return CalibrationUseDecision(
        consumer_id=requirement.consumer_id,
        target_record_id=requirement.target_record_id,
        status=CalibrationUseStatus.REJECTED if reasons else CalibrationUseStatus.ACCEPTED,
        rejection_codes=tuple(reasons),
        lineage_record_ids=lineage,
        missing_required_levels=missing_levels,
        disallowed_evidence_records=disallowed,
    )
