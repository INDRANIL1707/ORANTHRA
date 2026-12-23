from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).parents[1]
SCRIPTS = ROOT / "scripts" / "spatial_validation"


def load_script(name: str):
    path = SCRIPTS / name
    spec = importlib.util.spec_from_file_location(name.replace(".py", ""), path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_fake_kitti(root: Path, *, mismatch: bool = False) -> Path:
    seq = root / "sequences" / "00"
    (seq / "image_0").mkdir(parents=True)
    (seq / "image_1").mkdir(parents=True)
    (root / "poses").mkdir(parents=True)
    timestamps = ["0.0", "0.1", "0.2"]
    (seq / "times.txt").write_text("\n".join(timestamps[:-1] if mismatch else timestamps) + "\n")
    identity = "1 0 0 0 0 1 0 0 0 0 1 0"
    (root / "poses" / "00.txt").write_text("\n".join([identity] * 3) + "\n")
    for folder in ("image_0", "image_1"):
        for index in range(3):
            (seq / folder / f"{index:06}.png").write_bytes(b"fake-png-fixture-not-a-real-image")
    return root


def test_kitti_dataset_validator_passes_strict_fixture(tmp_path: Path) -> None:
    root = write_fake_kitti(tmp_path / "kitti")
    report_path = tmp_path / "report.json"
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / "verify_kitti_dataset.py"),
         "--kitti-root", str(root), "--sequence", "00", "--output", str(report_path)],
        capture_output=True, text=True, check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    report = json.loads(report_path.read_text())
    assert report["status"] == "PASS"
    assert report["frame_count"] == 3
    assert report["image_0_count"] == report["image_1_count"] == 3
    assert len(report["times_sha256"]) == len(report["ground_truth_sha256"]) == 64


def test_kitti_dataset_validator_fails_on_timestamp_pose_count_mismatch(tmp_path: Path) -> None:
    root = write_fake_kitti(tmp_path / "kitti", mismatch=True)
    report_path = tmp_path / "report.json"
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / "verify_kitti_dataset.py"),
         "--kitti-root", str(root), "--sequence", "00", "--output", str(report_path)],
        capture_output=True, text=True, check=False,
    )
    assert proc.returncode != 0
    report = json.loads(report_path.read_text())
    assert report["status"] == "FAIL"
    assert any("ground-truth pose rows" in message for message in report["errors"])


def test_kitti_dataset_validator_rejects_noncontiguous_frames_even_when_counts_match(tmp_path: Path) -> None:
    root = write_fake_kitti(tmp_path / "kitti")
    image = root / "sequences" / "00" / "image_0" / "000001.png"
    image.rename(image.with_name("000009.png"))
    report_path = tmp_path / "report.json"
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / "verify_kitti_dataset.py"),
         "--kitti-root", str(root), "--sequence", "00", "--output", str(report_path)],
        capture_output=True, text=True, check=False,
    )
    assert proc.returncode != 0
    report = json.loads(report_path.read_text())
    assert report["status"] == "FAIL"
    assert any("contiguous six-digit KITTI indices" in message for message in report["errors"])


def test_native_evaluator_rotation_and_translation_parser() -> None:
    module = load_script("evaluate_native_kitti.py")
    pose = [1, 0, 0, 1.5, 0, 1, 0, -2.0, 0, 0, 1, 3.25]
    position, quaternion = module.kitti_matrix_pose(pose)
    assert position == pytest.approx((1.5, -2.0, 3.25))
    assert quaternion == pytest.approx((0.0, 0.0, 0.0, 1.0))
    # 90-degree yaw: x,y,z,w must remain a valid unit quaternion.
    rotation = [0, -1, 0, 1, 1, 0, 0, 2, 0, 0, 1, 0]
    _, q = module.kitti_matrix_pose(rotation)
    assert sum(value * value for value in q) == pytest.approx(1.0)
    assert abs(q[2]) == pytest.approx(2 ** -0.5)
    assert abs(q[3]) == pytest.approx(2 ** -0.5)


def test_orb_tum_timestamped_trajectory_parser_preserves_time_and_pose() -> None:
    module = load_script("evaluate_native_kitti.py")
    rows = [
        [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0],
        [1.1, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0],
        [1.2, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0],
    ]
    trajectory = module.build_tum_trajectory(
        "orb-test", "orb_slam3", "orb-world", rows, "dataset-id",
        "a" * 64, "b" * 64
    )
    assert [sample.timestamp_ns for sample in trajectory.samples] == [1_000_000_000, 1_100_000_000, 1_200_000_000]
    assert trajectory.samples[1].position_m == pytest.approx((1.0, 0.0, 0.0))
    assert trajectory.samples[2].orientation_xyzw == pytest.approx((0.0, 0.0, 0.0, 1.0))


def test_orb_tum_timestamped_trajectory_parser_rejects_nonmonotonic_time() -> None:
    module = load_script("evaluate_native_kitti.py")
    rows = [
        [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0],
        [1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0],
        [1.2, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0],
    ]
    with pytest.raises(ValueError, match="strictly increasing"):
        module.build_tum_trajectory("orb-test", "orb_slam3", "orb-world", rows,
                                    "dataset-id", "a" * 64, "b" * 64)


def test_native_evaluator_rejects_bad_pose_rows(tmp_path: Path) -> None:
    module = load_script("evaluate_native_kitti.py")
    path = tmp_path / "bad.txt"
    path.write_text("1 2 3\n")
    with pytest.raises(ValueError, match="expected 12 values"):
        module.parse_numeric_rows(path, 12)
    path.write_text("nan 0 0 0 0 1 0 0 0 0 1 0\n")
    with pytest.raises(ValueError, match="non-finite"):
        module.parse_numeric_rows(path, 12)


def test_validation_shell_scripts_have_valid_bash_syntax() -> None:
    for path in (
        SCRIPTS / "run_sdk_validation.sh",
        SCRIPTS / "build_native_engines.sh",
        SCRIPTS / "run_native_kitti.sh",
        SCRIPTS / "run_native_euroc.sh",
    ):
        proc = subprocess.run(["bash", "-n", str(path)], capture_output=True, text=True, check=False)
        assert proc.returncode == 0, f"{path}\n{proc.stdout}\n{proc.stderr}"


def test_toolchain_pins_are_explicit_and_datasets_are_not_downloaded_implicitly() -> None:
    manifest = json.loads((ROOT / "toolchains/spatial_validation_manifest.v1.json").read_text())
    assert manifest["source_revisions"]["orb_slam3"]["commit"] == "4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4"
    assert manifest["source_revisions"]["vins_fusion"]["commit"] == "be55a937a57436548ddfb1bd324bc1e9a9e828e0"
    assert manifest["source_revisions"]["pangolin"]["commit"] == "dd801d244db3a8e27b7fe8020cd751404aa818fd"
    assert "user-provided" in manifest["shared_kitti_benchmark"]["note"]
    dockerfile = (ROOT / "toolchains/native/Dockerfile").read_text()
    assert "ros:noetic-ros-base-focal" in dockerfile
    assert "ENTRYPOINT" not in dockerfile
    assert 'CMD ["bash", "-lc"' in dockerfile
    assert "run_native_kitti.py" in dockerfile
    workflow = (ROOT / ".github/workflows/spatial-validation-self-hosted.yml").read_text()
    assert "workflow_dispatch" in workflow
    assert "[self-hosted, linux, x64, orantha-spatial-validation]" in workflow
    assert "actions/checkout" not in workflow
    patch = (ROOT / "toolchains/native/orb_slam3_headless.patch").read_text()
    assert "System::STEREO,false" in patch
    assert "SaveTrajectoryTUM" in patch
    native_runner = (SCRIPTS / "run_native_kitti.py").read_text()
    assert "FAIL_TIMESTAMP_MATCH" in native_runner
    assert "FAIL_ROW_COUNT" in native_runner
    euroc_runner = (SCRIPTS / "run_native_euroc.py").read_text()
    assert "stereo_inertial_euroc" in euroc_runner
    assert "timestamped_pose_rows" in euroc_runner
    euroc_workflow = (ROOT / ".github/workflows/euroc-vio-self-hosted.yml").read_text()
    assert "run_native_euroc.py" in euroc_workflow
    assert "actions/checkout" not in euroc_workflow
