"""Typed NIRA-to-IIPE evidence bridge.

This bridge publishes NIRA output only as neural_evidence. It never converts
neural predictions into command, target, activation, consent or authorization.
A versioned adapter projection must provide the common IIPE feature vector;
this module deliberately does not pad, truncate or silently project embeddings.
"""
from __future__ import annotations

import hashlib
import math
from typing import Sequence

from oranthra.nira.runtime import NIRAWindowAssessment

from .streaming import IIPEInputEvent


class NIRAIIPEFeatureAdapter:
    """Wrap a reviewed NIRA embedding projector as a typed IIPE evidence source.

    projected_features must be produced by the registered projection identified
    by feature_schema_id. The projector may be an identity map only when the
    NIRA embedding dimension exactly equals the IIPE feature dimension.
    """

    def __init__(
        self,
        *,
        source_label: str,
        event_type_label: str,
        feature_schema_id: str,
        feature_dim: int,
    ) -> None:
        for name, value in (
            ("source_label", source_label),
            ("event_type_label", event_type_label),
            ("feature_schema_id", feature_schema_id),
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be non-empty")
        if isinstance(feature_dim, bool) or not isinstance(feature_dim, int) or feature_dim < 1:
            raise ValueError("feature_dim must be a positive integer")
        self.source_label = source_label
        self.event_type_label = event_type_label
        self.feature_schema_id = feature_schema_id
        self.feature_dim = feature_dim

    def adapt(
        self,
        assessment: NIRAWindowAssessment,
        *,
        projected_features: Sequence[float],
        feature_mask: Sequence[bool],
    ) -> IIPEInputEvent:
        if not isinstance(assessment, NIRAWindowAssessment):
            raise ValueError("assessment must be NIRAWindowAssessment")
        if (
            assessment.calibration_status != "uncalibrated"
            or assessment.decision_status != "shadow_only"
            or assessment.authority != "none"
        ):
            raise ValueError("NIRA input must remain an uncalibrated, non-authoritative shadow assessment")
        if assessment.interaction_evidence_eligible is not True:
            raise ValueError(
                "NIRA model is not approved as IIPE interaction evidence; "
                "its task dataset may lack no-control or abstention supervision"
            )
        if not assessment.observed_class_ids:
            raise ValueError("NIRA assessment must declare observed class support")
        if assessment.modality not in {"eeg", "semg"}:
            raise ValueError("NIRA assessment modality must be eeg or semg")
        values = tuple(projected_features)
        mask = tuple(feature_mask)
        if len(values) != self.feature_dim or len(mask) != self.feature_dim:
            raise ValueError("projected feature and mask dimensions must equal configured feature_dim")
        if any(not isinstance(flag, bool) for flag in mask):
            raise ValueError("feature_mask must contain booleans")
        if not any(mask):
            raise ValueError("at least one projected feature dimension must be valid")
        numeric_values: list[float] = []
        for index, value in enumerate(values):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"projected feature {index} must be numeric")
            numeric = float(value)
            if not math.isfinite(numeric):
                raise ValueError(f"projected feature {index} must be finite")
            numeric_values.append(numeric if mask[index] else 0.0)
        quality = tuple(assessment.quality_features)
        quality_names = tuple(assessment.quality_feature_names)
        if (
            len(quality_names) != 5
            or any(not isinstance(name, str) or not name.strip() for name in quality_names)
            or len(set(quality_names)) != len(quality_names)
        ):
            raise ValueError("NIRA assessment must provide five unique ordered quality-feature names")
        if len(quality) != len(quality_names) or len(quality) != 5 or any(
            isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(float(value)) or float(value) < 0
            for value in quality
        ):
            raise ValueError("NIRA assessment must carry five finite non-negative quality features")
        if not isinstance(assessment.provenance_ref, str) or not assessment.provenance_ref.strip():
            raise ValueError("NIRA assessment must retain a direct provenance reference")
        if len(assessment.evidence_refs) < 4 or not all(
            isinstance(reference, str) and reference.strip()
            for reference in assessment.evidence_refs
        ):
            raise ValueError("NIRA assessment must retain window, provenance, calibration and clock references")
        if assessment.expires_at_ns <= (
            assessment.event_time_ns + assessment.timestamp_uncertainty_ns
        ):
            raise ValueError("NIRA evidence expiry does not cover its event-time interval")

        quality_schema_digest = hashlib.sha256(
            "\\x1f".join(quality_names).encode("utf-8")
        ).hexdigest()[:16]
        quality_schema_id = (
            f"oranthra.nira.{assessment.modality}.quality.{quality_schema_digest}"
        )
        return IIPEInputEvent(
            event_id=assessment.window_id,
            session_id=assessment.session_id,
            candidate_id=assessment.candidate_id,
            stream_id=assessment.stream_id,
            sequence=assessment.sequence,
            source_id=self.source_label,
            event_type=self.event_type_label,
            evidence_role="neural_evidence",
            event_time_ns=assessment.event_time_ns,
            source_clock_domain=assessment.source_clock_domain,
            source_clock_epoch=assessment.source_clock_epoch,
            clock_mapping_ref=assessment.clock_mapping_ref,
            timestamp_uncertainty_ns=assessment.timestamp_uncertainty_ns,
            feature_schema_id=self.feature_schema_id,
            features=tuple(numeric_values),
            feature_mask=mask,
            quality=tuple(float(value) for value in quality),
            quality_state=assessment.quality_state,
            calibration_ref=assessment.calibration_ref,
            provenance_ref=assessment.provenance_ref,
            expires_at_ns=assessment.expires_at_ns,
            quality_schema_id=quality_schema_id,
            quality_feature_names=quality_names[:4],
        )


__all__ = ["NIRAIIPEFeatureAdapter"]
