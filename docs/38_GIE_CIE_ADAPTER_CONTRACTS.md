# GIE/CIE adapter contracts — v0.13.0

## Purpose
This increment supplies concrete software contracts for gesture interaction (GIE) and conventional input (CIE). It stops at normalized observations. Downstream IIPE may synthesize a hypothesis; CFR remains responsible for commitment, capability, policy and explicit authorization.

## Shared event model
Raw events carry event, stream and device IDs, a sequence, timestamp and clock domain, typed kind, optional coordinates/deltas and confidence. The model intentionally has no free-form raw-text field. Keyboard input uses normalized key-code identifiers rather than typed text.

## Time calibration
ClockCalibration applies a calibrated constant offset from the source clock to a host-monotonic nanosecond estimate and carries uncertainty plus a validity range. Adapters reject mismatched domains, excessive clock uncertainty and timestamps outside calibration validity. The ingress bus uses a caller-provided watermark: event time t with uncertainty u is eligible only when t+u <= W. Events arriving behind the committed frontier are rejected explicitly.

## Coordinates
CoordinateTransform validates the homogeneous matrix, orthonormal rotation and determinant +1 before mapping points/vectors. Gesture coordinates can be transformed into a named target frame. Pointer/touch coordinates remain in an explicitly named screen:* frame unless a separate mapping is provided. Coordinate calibration version and positional uncertainty travel with the observation.

## Backpressure and replay
InteractionIngress bounds total pending events, per-stream events, active streams and recent replay history. It tracks duplicate IDs/sequences, sequence gaps and out-of-order sequence arrival. Stream closure requires a drained queue and releases stream/cursor/replay metadata. Pressure and late events are explicit statuses; they are never turned into commands.

## Latency discipline
Ingress performs no model inference, rendering or OS action. This module does not claim sub-millisecond end-to-end response. A native adapter must measure device capture -> normalization -> bus enqueue -> IIPE candidate -> CFR gate -> host dispatch separately.

## Tests
tests/test_interaction.py covers clock validity, coordinate transform validation, gesture normalization, key-code privacy, screen frames, duplicate and sequence diagnostics, watermark eligibility, late-event rejection, bounded queues/streams/replay and stream closure.


## Clock mapping scope
This reference calibration applies a constant offset and a validity interval; it does not estimate clock drift or affine scale. A production device adapter must update calibration or introduce an explicit drift term when the source clock rate differs materially from host monotonic time.
