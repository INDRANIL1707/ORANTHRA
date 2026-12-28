"""Build schema-validated lifecycle traces from synthetic presentation batches.

The resulting records are sidecar training/evaluation evidence. They are not
passed into model inputs. Evaluator-only synthetic truth may label the outcome
record, but it never becomes a model feature.
"""
from __future__ import annotations

import hashlib
import math
from typing import Any

from oranthra.rt_jepa_wsm.presentation_events import PresentationLifecycleLedger


_MODALITIES = ("VISUAL", "AUDIO", "HAPTIC", "CONVENTIONAL", "NONE")
_ANCHORS = ("WORLD_LOCKED", "HEAD_LOCKED", "EYE_RELATIVE", "SCREEN_FIXED", "NOT_APPLICABLE")
_REGIONS = ("FOVEAL", "PERIPHERAL", "FULL_FIELD", "SYSTEM_OVERLAY", "NOT_APPLICABLE")
_DETAILS = ("LOW", "NORMAL", "HIGH", "NOT_APPLICABLE")
_FOCUS = ("FIXED_FOCUS", "MULTI_PLANE", "VARIFOCAL", "HOLOGRAPHIC", "NOT_APPLICABLE")
_ADMISSION = ("ADMITTED", "REJECTED", "DEFERRED", "NOT_CHECKED")
_OUTPUT = (
    "NOT_PRESENTED", "COMMITTED", "SCANNED_OUT", "MEASURED",
    "UNKNOWN", "NONVISUAL_OUTPUT_REPORTED",
)


def _one_hot_index(values, choices: tuple[str, ...], name: str) -> str:
    if len(values) != len(choices):
        raise ValueError(f"{name} has invalid width")
    index = int(values.argmax().item())
    if float(values[index].item()) < 0.5:
        raise ValueError(f"{name} is not a valid one-hot encoding")
    if int((values > 0.5).sum().item()) != 1:
        raise ValueError(f"{name} must be one-hot")
    return choices[index]


def _event(
    *,
    event_id: str,
    episode_id: str,
    trace_id: str,
    plan_id: str,
    kind: str,
    effect_state: str,
    component: str,
    time_ns: int,
    sequence: int,
    parents: list[str],
    privacy_class: str = "PUBLIC",
    **fields: Any,
) -> dict[str, Any]:
    producer_id = f"synthetic:{component.lower()}"
    return {
        "schema_version": "oranthra.presentation.event.v1",
        "event_id": event_id,
        "episode_id": episode_id,
        "trace_id": trace_id,
        "plan_id": plan_id,
        "event_kind": kind,
        "producer": {
            "producer_id": producer_id,
            "component": component,
            "software_revision": "synthetic-presentation-events-v1",
            "device_id": "synthetic-presentation-bench",
        },
        "producer_sequence": sequence,
        "event_time": {
            "time_ns": int(time_ns),
            "clock_id": f"synthetic-clock:{component}",
            "clock_epoch": "synthetic-epoch-v1",
            "uncertainty_ns": 100,
            "semantics": {
                "PRESENTATION_PROPOSED": "DECISION_TIME",
                "PRESENTATION_ADMITTED": "DECISION_TIME",
                "PRESENTATION_REJECTED": "DECISION_TIME",
                "COMPOSITOR_COMMITTED": "COMMIT_TIME",
                "SCANOUT_RECEIPT": "SCANOUT_TIME",
                "NONVISUAL_OUTPUT_RECEIPT": "OUTPUT_TIME",
                "SUBSEQUENT_RESPONSE": "CAPTURE_TIME",
                "OUTCOME_ASSESSMENT": "ASSESSMENT_TIME",
            }[kind],
            "clock_mapping_ref": f"clock-map:{component}:synthetic-v1",
        },
        "ingest_time": {
            "time_ns": int(time_ns + 5000),
            "clock_id": "synthetic-runtime-clock",
            "clock_epoch": "synthetic-runtime-epoch-v1",
            "uncertainty_ns": 100,
        },
        "causal_parent_ids": list(parents),
        "effect_state": effect_state,
        "evidence_class": "SIMULATED",
        "privacy_class": privacy_class,
        **fields,
    }


def build_presentation_lifecycle_records(batch) -> tuple[dict[str, Any], ...]:
    """Decode typed synthetic effects and validate their causal event lifecycle."""
    if batch.executed_actions.ndim != 3 or batch.executed_actions.shape[-1] != 62:
        raise ValueError("synthetic batch must carry [B,T,62] executed-effect vectors")
    if batch.evaluator_truth.shape[0] != batch.executed_actions.shape[0]:
        raise ValueError("evaluator truth batch dimension mismatch")
    episodes, transitions, _ = batch.executed_actions.shape
    if len(batch.episode_ids) != episodes or len(batch.optical_config_ids) != episodes:
        raise ValueError("episode/configuration identity count mismatch")

    ledger = PresentationLifecycleLedger()
    records: list[dict[str, Any]] = []
    producer_sequences: dict[str, int] = {}

    def append(record: dict[str, Any]) -> None:
        component = record["producer"]["component"]
        producer_sequences[component] = producer_sequences.get(component, 0) + 1
        record["producer_sequence"] = producer_sequences[component]
        ledger.append(record)
        records.append(record)

    for episode in range(episodes):
        episode_id = batch.episode_ids[episode]
        trace_id = f"synthetic-trace:{episode_id}"
        optical_digest = hashlib.sha256(
            batch.optical_config_ids[episode].encode("utf-8")
        ).hexdigest()

        for tick in range(transitions):
            values = batch.executed_actions[episode, tick].detach().cpu()
            candidate = values[:32]
            modality = _one_hot_index(candidate[0:5], _MODALITIES, "candidate modality")
            anchor = _one_hot_index(candidate[5:10], _ANCHORS, "anchor mode")
            region = _one_hot_index(candidate[10:15], _REGIONS, "presentation region")
            detail = _one_hot_index(candidate[15:19], _DETAILS, "detail class")
            focus = _one_hot_index(candidate[19:24], _FOCUS, "focus class")
            priority = int(round(float(candidate[24].item()) * 10.0))
            target_valid = bool(candidate[31].item() > 0.5)
            target_u = float(candidate[28].item()) if target_valid else None
            target_v = float(candidate[29].item()) if target_valid else None
            target_depth = (
                math.expm1(float(candidate[30].item()) * math.log1p(100.0))
                if target_valid else None
            )

            admission_state = _one_hot_index(values[32:36], _ADMISSION, "admission state")
            output_state = _one_hot_index(values[36:42], _OUTPUT, "output state")
            plan_id = f"synthetic-plan:{episode}:{tick}"
            event_prefix = f"{episode_id}:{tick}"
            event_base_time = ((episode * transitions) + tick) * 1_000_000_000

            semantic_action = {
                "modality": modality,
                "content_ref": f"synthetic-content:{episode}:{tick}",
                "anchor_mode": anchor,
                "target_frame_id": "world" if anchor == "WORLD_LOCKED" else "not_applicable",
                "region": region,
                "detail_class": detail,
                "focus_class": focus,
                "priority": priority,
                "expires_at_ns": event_base_time + 500_000_000,
                "explicit_fallback_refs": (
                    ["synthetic-fallback:audio", "synthetic-fallback:head-locked"]
                    if modality == "VISUAL" else []
                ),
            }
            proposal_id = f"event:{event_prefix}:proposal"
            append(_event(
                event_id=proposal_id,
                episode_id=episode_id,
                trace_id=trace_id,
                plan_id=plan_id,
                kind="PRESENTATION_PROPOSED",
                effect_state="PROPOSED",
                component="INTERACTION_COMPILER",
                time_ns=event_base_time + 10_000,
                sequence=0,
                parents=[],
                semantic_action=semantic_action,
            ))

            terminal_parent = proposal_id
            physical_output_parent: str | None = None

            if admission_state == "ADMITTED":
                admission_id = f"event:{event_prefix}:admission"
                visual = modality == "VISUAL"
                admission_component = "ODE_ADMISSION" if visual else "INTERACTION_OUTPUT_PROVIDER"
                admission_fields: dict[str, Any] = {
                    "admission": {
                        "decision": "ADMITTED",
                        "reason_codes": [],
                        "fallback_action_ref": None,
                        "optical_state_report_ref": (
                            f"synthetic-optical-state:{episode}:{tick}" if visual else None
                        ),
                    }
                }
                if visual:
                    admission_fields["optical_configuration_sha256"] = optical_digest
                    admission_fields["calibration_refs"] = [
                        f"synthetic-cal:ode:{episode}",
                        f"synthetic-cal:pose:{episode}",
                    ]
                else:
                    admission_fields["provider_configuration_sha256"] = hashlib.sha256(
                        f"synthetic-provider:{modality}:v1".encode("utf-8")
                    ).hexdigest()
                    admission_fields["provider_calibration_refs"] = [
                        f"synthetic-cal:provider:{modality.lower()}:{episode}"
                    ]
                append(_event(
                    event_id=admission_id,
                    episode_id=episode_id,
                    trace_id=trace_id,
                    plan_id=plan_id,
                    kind="PRESENTATION_ADMITTED",
                    effect_state="ADMITTED",
                    component=admission_component,
                    time_ns=event_base_time + 20_000,
                    sequence=0,
                    parents=[proposal_id],
                    **admission_fields,
                ))
                terminal_parent = admission_id

                if output_state == "SCANNED_OUT" and visual:
                    commit_id = f"event:{event_prefix}:compositor-commit"
                    frame_id = f"synthetic-frame:{episode}:{tick}"
                    append(_event(
                        event_id=commit_id,
                        episode_id=episode_id,
                        trace_id=trace_id,
                        plan_id=plan_id,
                        kind="COMPOSITOR_COMMITTED",
                        effect_state="COMMITTED",
                        component="COMPOSITOR",
                        time_ns=event_base_time + 30_000,
                        sequence=0,
                        parents=[admission_id],
                        optical_configuration_sha256=optical_digest,
                        calibration_refs=[
                            f"synthetic-cal:ode:{episode}",
                            f"synthetic-cal:pose:{episode}",
                        ],
                        physical_effect={"compositor_frame_id": frame_id},
                    ))
                    scanout_id = f"event:{event_prefix}:scanout"
                    append(_event(
                        event_id=scanout_id,
                        episode_id=episode_id,
                        trace_id=trace_id,
                        plan_id=plan_id,
                        kind="SCANOUT_RECEIPT",
                        effect_state="SCANNED_OUT",
                        component="DISPLAY_CONTROLLER",
                        time_ns=event_base_time + 40_000,
                        sequence=0,
                        parents=[commit_id],
                        physical_effect={
                            "compositor_frame_id": frame_id,
                            "scanout_sequence": tick,
                            "provider_receipt_ref": f"synthetic-display-receipt:{episode}:{tick}",
                            "output_status": "REPORTED",
                            "measurement_refs": [],
                        },
                    ))
                    physical_output_parent = scanout_id
                    terminal_parent = scanout_id

                elif output_state == "NONVISUAL_OUTPUT_REPORTED" and modality in {"AUDIO", "HAPTIC", "CONVENTIONAL"}:
                    nonvisual_id = f"event:{event_prefix}:nonvisual-output"
                    append(_event(
                        event_id=nonvisual_id,
                        episode_id=episode_id,
                        trace_id=trace_id,
                        plan_id=plan_id,
                        kind="NONVISUAL_OUTPUT_RECEIPT",
                        effect_state="OUTPUT_REPORTED",
                        component="INTERACTION_OUTPUT_PROVIDER",
                        time_ns=event_base_time + 40_000,
                        sequence=0,
                        parents=[admission_id],
                        physical_effect={
                            "modality": modality,
                            "provider_receipt_ref": f"synthetic-nonvisual-receipt:{episode}:{tick}",
                            "output_status": "REPORTED",
                        },
                    ))
                    physical_output_parent = nonvisual_id
                    terminal_parent = nonvisual_id
                elif output_state != "NOT_PRESENTED":
                    raise ValueError(
                        f"admitted synthetic action has unsupported output state {output_state}"
                    )

            elif admission_state in {"REJECTED", "DEFERRED"}:
                rejected_id = f"event:{event_prefix}:rejected"
                decision = "REJECTED" if admission_state == "REJECTED" else "DEFERRED"
                append(_event(
                    event_id=rejected_id,
                    episode_id=episode_id,
                    trace_id=trace_id,
                    plan_id=plan_id,
                    kind="PRESENTATION_REJECTED",
                    effect_state="DENIED" if decision == "REJECTED" else "DEFERRED",
                    component="ODE_ADMISSION" if modality == "VISUAL" else "INTERACTION_OUTPUT_PROVIDER",
                    time_ns=event_base_time + 20_000,
                    sequence=0,
                    parents=[proposal_id],
                    admission={
                        "decision": decision,
                        "reason_codes": ["SYNTHETIC_PROVIDER_UNAVAILABLE"],
                        "fallback_action_ref": None,
                        "optical_state_report_ref": None,
                    },
                ))
                terminal_parent = rejected_id
            elif admission_state != "NOT_CHECKED":
                raise ValueError(f"unknown synthetic admission state {admission_state}")

            response_id = f"event:{event_prefix}:response"
            append(_event(
                event_id=response_id,
                episode_id=episode_id,
                trace_id=trace_id,
                plan_id=plan_id,
                kind="SUBSEQUENT_RESPONSE",
                effect_state="RESPONSE_OBSERVED",
                component="OIS",
                time_ns=event_base_time + 60_000,
                sequence=0,
                parents=[physical_output_parent or terminal_parent or proposal_id],
                response_refs=[
                    f"synthetic-response:gaze:{episode}:{tick}",
                    f"synthetic-response:task:{episode}:{tick}",
                ],
            ))

            progress = float(batch.evaluator_truth[episode, tick + 1, 4].item())
            outcome_status = "SUCCESS" if progress >= 0.8 else (
                "PARTIAL" if progress > 0.0 else "FAILED"
            )
            outcome_id = f"event:{event_prefix}:outcome"
            append(_event(
                event_id=outcome_id,
                episode_id=episode_id,
                trace_id=trace_id,
                plan_id=plan_id,
                kind="OUTCOME_ASSESSMENT",
                effect_state="OUTCOME_ASSESSED",
                component="TASK_OUTCOME_ASSESSOR",
                time_ns=event_base_time + 70_000,
                sequence=0,
                parents=[response_id],
                task_outcome={
                    "status": outcome_status,
                    "criterion_ref": "synthetic-task-progress-v1",
                    "evidence_refs": [f"synthetic-evaluator-truth:{episode}:{tick + 1}"],
                    "assessor_revision": "synthetic-assessor-v1",
                },
            ))

    return tuple(records)


__all__ = ["build_presentation_lifecycle_records"]
