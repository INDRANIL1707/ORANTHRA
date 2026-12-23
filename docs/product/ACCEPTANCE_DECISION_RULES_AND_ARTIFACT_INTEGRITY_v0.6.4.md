The local content-addressed verifier hashes literal file bytes under a declared root, checks size and rejects path traversal/symlink escapes. It does not fetch remote URLs or prove scientific truth.

The acceptance decision helper requires approved requirement and owner, test status PASS, measured evidence, verified raw artifacts and a primary artifact with matching evidence class. Instrument/calibration/uncertainty/method/rule provenance and independent review are required; user studies require governance/consent evidence.

For a measured value x with declared uncertainty U, an upper-limit rule passes only if x+U <= H and fails only if x-U > H; overlap is indeterminate. Lower and interval rules are similarly guard-banded. The helper does not compute uncertainty, authenticate reviewers, mutate the v0.6.3 matrix or authorize release.

Reproduce with: python -m pytest -q tests/test_content_addressed_artifacts.py tests/test_acceptance_decision.py and python experiments/v0.6/run_evidence_integrity.py. The fixture is synthetic, the artifact bytes verify, and the decision stays OPEN_UNAPPROVED_REQUIREMENT.
