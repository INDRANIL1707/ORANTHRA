# Evidence Integrity and Guard-Banded Acceptance Decisions for ORANTHRA Product Hardware

Version v0.6.4. Method proposal with a synthetic software fixture only; no physical P0 run or product acceptance is claimed.

## Abstract

The v0.6.3 verification gate links requirements, tests and evidence metadata; v0.6.4 adds local content-addressed artifact verification and guard-banded decisions. The verifier hashes literal file bytes under a declared root and rejects missing, tampered or path-escaping files. The decision helper evaluates upper/lower/interval rules over a declared measurement uncertainty interval. It requires approved requirements, executed tests, measured evidence, source/configuration hashes, verified primary artifacts, metrology records and independent review. Uncertainty overlap remains indeterminate. Neither helper changes matrix closure or authorizes product or safety release.

## Integrity versus validity

A checksum verifies byte identity against a manifest only. It does not establish that the artifact is authentic, calibrated, scientifically valid or accepted. The first implementation resolves local paths under an explicit root; remote fetching is deliberately excluded. Canonical hashes over parsed JSON are distinct from raw-file byte hashes and use a specified serialization boundary.

## Guard-banded decision

Given a measurement x with declared expanded uncertainty or bound U, use [x-U,x+U]. For an upper limit H, pass when x+U <= H, fail when x-U > H, otherwise indeterminate. For a lower limit L, pass when x-U >= L, fail when x+U < L, otherwise indeterminate. For an interval [L,H], pass only if the full uncertainty interval lies within it, fail only if wholly outside, otherwise indeterminate. The rule is conservative but not universal; the requirement owner must approve the threshold and uncertainty interpretation.

## Evidence preconditions

The helper requires an approved requirement/owner, PASS test, measured evidence, source/configuration hashes, verified raw files and a primary artifact whose evidence class matches. Instrument, calibration, uncertainty-budget, method and decision-rule references and a reviewer distinct from the author are required. User-study evidence also needs ethics/consent/data governance provenance. Missing records stay OPEN/NOT ELIGIBLE.

The returned record always states matrix closure effect NONE and production/safety authorization false. It does not validate certificates, compute uncertainty, authenticate identities, inspect raw instruments or automatically update the verification matrix.

## Synthetic fixture and next step

The small fixture is labelled SYNTHETIC. Expected runner outcome is ALL_VERIFIED for its file bytes while the acceptance decision remains OPEN_UNAPPROVED_REQUIREMENT. The next physical milestone is an owner-approved P0 task with calibrated trigger/photodetector, controlled optical/frame datums, independent source-disable and instrumented per-rail/thermal trace. Any uncertainty overlap remains indeterminate. No optical safety, medical, performance or manufacturing claim is made.
