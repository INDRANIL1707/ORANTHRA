# SIE/OIS software foundation v0.14.0

## Scope
This reference increment adds covariance-aware 3D transforms, point covariance propagation, timestamp-valid extrinsics and gaze-ray fusion. It does not implement camera capture, IMU drivers, VIO/SLAM, pupil detection or a hardware calibration rig.

## Spatial convention
All world positions are in metres. Rotations map source-frame column vectors into target frame. `RigidTransform.pose_covariance_6x6` is ordered [translation in metres, small-angle rotation in radians] and expressed in the target frame. First-order point covariance propagation is:
`C_world = R C_source R^T + J C_pose J^T`, with `J = [I, -skew(R p)]`.
Inputs require finite, symmetric positive-semidefinite covariance; rotation must be orthonormal with determinant +1. Calibration validity intervals are checked against event time.

## OIS gaze contract
Gaze observations contain a ray origin, unit direction, origin covariance, angular uncertainty, quality, a sensor calibration version and event time already mapped to host-monotonic with explicit uncertainty. Transforming into world rotates the direction, transforms origin/covariance, and combines scalar angular uncertainty with the mean pose-orientation variance.

## Fusion semantics
The reference fuser requires at least two world-frame observations. It first checks temporal intervals against a configurable skew window, then rejects angular disagreement beyond a configured gate. Compatible rays are combined by quality / angular-variance weights; origins are fused via covariance-weighted information matrices. Output retains source IDs, fused time/uncertainty and uncertainty estimates. Conflict, insufficient support and temporal mismatch are explicit outputs, not silent fallback.

## Validation
Run `python -m compileall -q src tests` and `PYTHONPATH=src python -m pytest -q tests/test_spatial.py`. Tests cover rigid-transform validation, covariance positivity/propagation, calibration expiry, frame rejection, clock-domain explicitness, gaze-ray transformation and both successful and failed fusion.

## Limits / next work
No real camera/IMU sensor or eye tracker is connected. This does not qualify as SLAM, calibrated gaze estimation or end-to-end response measurement. Next add calibrated camera/IMU extrinsic records, time-offset estimation with drift/error bounds, dropped-frame and relocalization tests, then evaluate on recorded or synthetic trajectories with labeled uncertainty and held-out sequences.


## Output-contract validation
World-frame gaze observations validate IDs, event-time uncertainty, normalized direction, finite positive angular uncertainty, quality range and positive-semidefinite origin covariance before fusion. The fuser therefore accepts the same bounded numeric domain whether an observation came from the in-process transformer or a serialized adapter boundary.


## Reproducible notebook and synthetic trace
`notebooks/06_sie_ois_spatial_smoke.ipynb` loads `datasets/synthetic_sie_ois_gaze.csv`, demonstrates covariance-aware point mapping, fuses the temporally compatible gaze group and separately demonstrates direction-conflict and temporal-mismatch outcomes. The fixture is artificial and does not contain eye-tracker or participant measurements. CI executes the notebook code cells as part of the conformance test.
