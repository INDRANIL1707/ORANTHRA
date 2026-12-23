#!/usr/bin/env python3
"""Run pinned ORB-SLAM3 and VINS-Fusion stereo pipelines on one KITTI sequence.

Python 3.8-compatible runner for the ROS Noetic container. It records raw
trajectories and provenance; metric evaluation happens separately in Python
>=3.10 so the same ORANTHRA SDK evaluator is used on the notebook/host.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def run_logged(name: str, command: Sequence[str], *, cwd: Path, log_path: Path,
               env: Dict[str, str], timeout: int) -> Dict[str, Any]:
    started = utc_now()
    start = time.monotonic()
    with log_path.open("w", encoding="utf-8", errors="replace") as log:
        log.write("started_utc=" + started + "\n")
        log.write("cwd=" + str(cwd) + "\n")
        log.write("command_json=" + json.dumps(list(command)) + "\n\n")
        log.flush()
        try:
            result = subprocess.run(
                list(command), cwd=str(cwd), env=env,
                stdout=log, stderr=subprocess.STDOUT, timeout=timeout, check=False,
            )
            code = result.returncode
        except subprocess.TimeoutExpired:
            code = 124
            log.write("\nORANTHRA_TIMEOUT: command exceeded {} seconds\n".format(timeout))
        except Exception as exc:
            code = 125
            log.write("\nORANTHRA_EXECUTION_ERROR: {!r}\n".format(exc))
    return {
        "name": name,
        "command": list(command),
        "cwd": str(cwd),
        "log": str(log_path),
        "started_utc": started,
        "ended_utc": utc_now(),
        "duration_seconds": round(time.monotonic() - start, 3),
        "exit_code": code,
        "status": "PASS" if code == 0 else "FAIL",
    }


def ensure_ros_master(env: Dict[str, str], out: Path) -> Optional[subprocess.Popen]:
    """Start a local roscore if one is not already listening inside the container."""
    uri = env.get("ROS_MASTER_URI", "http://127.0.0.1:11311")
    env["ROS_MASTER_URI"] = uri
    env.setdefault("ROS_IP", "127.0.0.1")
    match = re.match(r"^https?://([^:/]+)(?::([0-9]+))?", uri)
    if not match:
        raise ValueError("unsupported ROS_MASTER_URI: " + uri)
    host, port = match.group(1), int(match.group(2) or 80)
    try:
        with socket.create_connection((host, port), timeout=0.7):
            return None
    except OSError:
        pass
    log_path = out / "roscore.log"
    handle = log_path.open("w", encoding="utf-8")
    proc = subprocess.Popen(
        ["bash", "-lc", "source /opt/ros/noetic/setup.bash && exec roscore"],
        stdout=handle, stderr=subprocess.STDOUT, env=env,
    )
    for _ in range(60):
        if proc.poll() is not None:
            handle.close()
            raise RuntimeError("roscore exited before opening the local master port; see " + str(log_path))
        try:
            with socket.create_connection((host, port), timeout=0.5):
                return proc
        except OSError:
            time.sleep(0.5)
    proc.terminate()
    handle.close()
    raise RuntimeError("timed out waiting for local roscore; see " + str(log_path))


def numeric_rows(path: Path, expected_fields: int) -> List[List[float]]:
    rows: List[List[float]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = [float(field) for field in line.split()]
        except ValueError as exc:
            raise ValueError("{}:{} contains a non-numeric field".format(path, line_no)) from exc
        if len(row) != expected_fields:
            raise ValueError("{}:{} expected {} fields, got {}".format(path, line_no, expected_fields, len(row)))
        if any(not (value == value and abs(value) != float("inf")) for value in row):
            raise ValueError("{}:{} contains non-finite values".format(path, line_no))
        rows.append(row)
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kitti-root", type=Path, default=Path("/data/kitti"))
    parser.add_argument("--sequence", default="00")
    parser.add_argument("--output", type=Path, default=Path("/results/native_kitti"))
    parser.add_argument("--engine", choices=("both", "orb", "vins"), default="both")
    parser.add_argument("--timeout-seconds", type=int, default=21600)
    args = parser.parse_args()

    kitti_root = args.kitti_root.resolve()
    seq_path = kitti_root / "sequences" / args.sequence
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "input").mkdir(exist_ok=True)
    (out / "logs").mkdir(exist_ok=True)
    manifest_path = Path("/opt/oranthra-native/native_build_manifest.json")
    if not manifest_path.exists():
        raise FileNotFoundError("native build manifest missing; build image with build_native_engines.sh first")
    build_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    shutil.copy2(manifest_path, out / "native_build_manifest.json")
    dataset_report = out / "dataset_integrity.json"
    validator = Path("/opt/oranthra/scripts/verify_kitti_dataset.py")
    validation = run_logged(
        "dataset_integrity",
        [sys.executable, str(validator), "--kitti-root", str(kitti_root),
         "--sequence", args.sequence, "--output", str(dataset_report)],
        cwd=out, log_path=out / "logs" / "dataset_integrity.log",
        env=os.environ.copy(), timeout=600,
    )
    if validation["exit_code"] != 0:
        (out / "native_run_manifest.json").write_text(json.dumps({
            "schema_version":"1.0","status":"FAIL_DATASET_VALIDATION",
            "created_utc":utc_now(),"dataset_validation":validation
        }, indent=2, sort_keys=True) + "\n")
        return 2
    integrity = json.loads(dataset_report.read_text(encoding="utf-8"))
    if integrity["status"] != "PASS":
        return 2

    times = seq_path / "times.txt"
    poses = kitti_root / "poses" / (args.sequence + ".txt")
    shutil.copy2(times, out / "input" / "times.txt")
    shutil.copy2(poses, out / "input" / "groundtruth_poses.txt")
    shutil.copy2(dataset_report, out / "input" / "dataset_integrity.json")

    native_root = Path(os.environ.get("ORANTHRA_NATIVE_ROOT", "/opt/oranthra-native"))
    orb_root = native_root / "src" / "ORB_SLAM3"
    vins_root = native_root / "src" / "VINS-Fusion"
    catkin_ws = Path(os.environ.get("CATKIN_WS", "/opt/catkin_ws"))
    orb_binary = Path(build_manifest["build"]["orb_binary"])
    vins_binary = Path(build_manifest["build"]["vins_binary"])
    env = os.environ.copy()
    env.setdefault("ROS_MASTER_URI", "http://127.0.0.1:11311")
    env.setdefault("ROS_IP", "127.0.0.1")
    results: Dict[str, Any] = {}
    roscore_proc: Optional[subprocess.Popen] = None
    config_temp: Optional[Path] = None
    started_utc = utc_now()
    overall = "PASS"
    try:
        if args.engine in ("both", "vins"):
            roscore_proc = ensure_ros_master(env, out)

        if args.engine in ("both", "orb"):
            orb_dir = out / "orb"
            orb_dir.mkdir(exist_ok=True)
            settings = orb_root / "Examples" / "Stereo" / "KITTI00-02.yaml"
            vocabulary = orb_root / "Vocabulary" / "ORBvoc.txt"
            if not orb_binary.is_file() or not settings.is_file() or not vocabulary.is_file():
                raise FileNotFoundError("ORB executable/settings/vocabulary missing; check native_build_manifest.json")
            run = run_logged(
                "orb_slam3_stereo_kitti",
                [str(orb_binary), str(vocabulary), str(settings), str(seq_path)],
                cwd=orb_dir, log_path=out / "logs" / "orb_slam3.log",
                env=env, timeout=args.timeout_seconds,
            )
            trajectory = orb_dir / "CameraTrajectory.txt"
            run["trajectory_path"] = str(trajectory.relative_to(out))
            run["settings_path"] = str(settings)
            run["settings_sha256"] = sha256_file(settings)
            shutil.copy2(settings, out / "input" / "orb_kitti_settings.yaml")
            if run["exit_code"] == 0 and trajectory.is_file():
                rows = numeric_rows(trajectory, 8)  # TUM: timestamp seconds + xyz + qxyzw.
                row_count = len(rows)
                timestamps_ns = [int(round(row[0] * 1_000_000_000)) for row in rows]
                input_times_ns = [int(round(float(line) * 1_000_000_000)) for line in times.read_text().splitlines() if line.strip()]
                tolerance_ns = 5_000_000  # KITTI timestamps are seconds; TUM export uses 6 decimal places.
                if any(a >= b for a, b in zip(timestamps_ns, timestamps_ns[1:])):
                    run["status"] = "FAIL_NONMONOTONIC_TIMESTAMPS"
                else:
                    # Order-preserving one-to-one timestamp association; never reuse a KITTI frame.
                    errors = []
                    input_index = 0
                    for stamp in timestamps_ns:
                        while input_index < len(input_times_ns) and input_times_ns[input_index] < stamp - tolerance_ns:
                            input_index += 1
                        candidates = [idx for idx in (input_index, input_index + 1)
                                      if idx < len(input_times_ns) and abs(input_times_ns[idx] - stamp) <= tolerance_ns]
                        if not candidates:
                            errors.append(None)
                            continue
                        matched_index = min(candidates, key=lambda idx: (abs(input_times_ns[idx] - stamp), input_times_ns[idx]))
                        errors.append(abs(input_times_ns[matched_index] - stamp))
                        input_index = matched_index + 1
                    matched_errors = [error for error in errors if error is not None]
                    run["timestamp_tolerance_ns"] = tolerance_ns
                    run["matched_timestamp_count"] = len(matched_errors)
                    run["unmatched_tum_timestamp_count"] = len(errors) - len(matched_errors)
                    run["max_timestamp_error_ns"] = max(matched_errors) if matched_errors else None
                    run["tracking_coverage"] = row_count / float(integrity["frame_count"])
                    run["trajectory_format"] = "tum_timestamp_seconds_xyz_qxyzw"
                    run["status"] = "PASS" if row_count >= 3 and not run["unmatched_tum_timestamp_count"] else "FAIL_TIMESTAMP_MATCH"
                run["trajectory_rows"] = row_count
                run["trajectory_sha256"] = sha256_file(trajectory)
            else:
                run["status"] = "FAIL_NO_TRAJECTORY" if run["exit_code"] == 0 else "FAIL"
            results["orb_slam3"] = run
            if run["status"] != "PASS": overall = "FAIL"

        if args.engine in ("both", "vins"):
            vins_out = out / "vins"
            vins_out.mkdir(exist_ok=True)
            settings = vins_root / "config" / "kitti_odom" / "kitti_config00-02.yaml"
            if not vins_binary.is_file() or not settings.is_file():
                raise FileNotFoundError("VINS binary/config missing; check native_build_manifest.json")
            original = settings.read_text(encoding="utf-8")
            shutil.copy2(settings, out / "input" / "vins_kitti_settings_base.yaml")
            run_base_settings_sha256 = sha256_file(settings)
            if not re.search(r"(?m)^\s*output_path\s*:", original):
                raise ValueError("VINS config has no output_path field; do not silently write output elsewhere")
            config_temp = settings.parent / ("oranthra_kitti_validation_" + str(os.getpid()) + ".yaml")
            replacement = "output_path: " + str(vins_out) + "/"
            configured = re.sub(r"(?m)^\s*output_path\s*:.*$", replacement, original, count=1)
            config_temp.write_text(configured, encoding="utf-8")
            shutil.copy2(config_temp, out / "input" / "vins_kitti_settings_effective.yaml")
            effective_settings_sha256 = sha256_file(config_temp)
            run = run_logged(
                "vins_fusion_stereo_kitti",
                [str(vins_binary), str(config_temp), str(seq_path)],
                cwd=catkin_ws, log_path=out / "logs" / "vins_fusion.log",
                env=env, timeout=args.timeout_seconds,
            )
            trajectory = vins_out / "vio.txt"
            run["trajectory_path"] = str(trajectory.relative_to(out))
            run["settings_path"] = str(settings)
            run["settings_sha256"] = effective_settings_sha256
            run["settings_base_sha256"] = run_base_settings_sha256
            run["settings_effective_path"] = "input/vins_kitti_settings_effective.yaml"
            if run["exit_code"] == 0 and trajectory.is_file():
                row_count = len(numeric_rows(trajectory, 12))
                run["trajectory_rows"] = row_count
                run["trajectory_sha256"] = sha256_file(trajectory)
                run["trajectory_format"] = "kitti_3x4_per_frame_with_times_txt_indices"
                run["tracking_coverage"] = row_count / float(integrity["frame_count"])
                run["status"] = "PASS" if row_count == integrity["frame_count"] else "FAIL_ROW_COUNT"
            else:
                run["status"] = "FAIL_NO_TRAJECTORY" if run["exit_code"] == 0 else "FAIL"
            results["vins_fusion"] = run
            if run["status"] != "PASS": overall = "FAIL"
    except Exception as exc:
        overall = "FAIL_EXCEPTION"
        results["runner_exception"] = repr(exc)
    finally:
        if config_temp is not None:
            try: config_temp.unlink()
            except FileNotFoundError: pass
        if roscore_proc is not None and roscore_proc.poll() is None:
            roscore_proc.terminate()
            try: roscore_proc.wait(timeout=10)
            except subprocess.TimeoutExpired: roscore_proc.kill()
    report = {
        "schema_version":"1.0",
        "status":overall,
        "created_utc":started_utc,
        "ended_utc":utc_now(),
        "evidence_class":"native application execution on user-provided KITTI Odometry data",
        "host":{"platform":platform.platform(),"python":sys.version.split()[0]},
        "source_revisions":build_manifest.get("source_revisions", {}),
        "native_build_manifest_sha256":sha256_file(manifest_path),
        "dataset_integrity":integrity,
        "dataset_sequence":args.sequence,
        "dataset_root":str(kitti_root),
        "pose_count_expected":integrity["frame_count"],
        "pose_count_policy":"ORB-SLAM3 uses timestamped TUM export and each timestamp must map to KITTI times.txt within 5ms; VINS-Fusion emits one untimestamped 3x4 matrix per input frame and must match times.txt row count exactly.",
        "engine_results":results,
        "limitations":[
            "Native process execution is not a guarantee of accuracy.",
            "Metric evaluation is a separate host/notebook step using the SDK evaluator.",
            "No ATE/RPE result is included here.",
            "Dataset image bytes are counted but not individually SHA-256 hashed; listing, timestamps and ground-truth hashes are recorded."
        ]
    }
    (out / "native_run_manifest.json").write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({"status":overall,"output":str(out),"engine_results":results},indent=2,sort_keys=True))
    return 0 if overall == "PASS" else 3


if __name__=="__main__":
    raise SystemExit(main())
