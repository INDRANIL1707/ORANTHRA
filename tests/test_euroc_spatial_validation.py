from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

ROOT=Path(__file__).parents[1]
SCRIPTS=ROOT/"scripts"/"spatial_validation"


def load_script(name: str):
    path=SCRIPTS/name
    spec=importlib.util.spec_from_file_location(name.replace(".py",""),path)
    assert spec is not None and spec.loader is not None
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module


def write_sequence(root: Path, *, stereo_skew_ns: int=0) -> Path:
    mav=root/"mav0"
    cam0=mav/"cam0"
    cam1=mav/"cam1"
    imu=mav/"imu0"
    gt=mav/"state_groundtruth_estimate0"
    for path in (cam0/"data",cam1/"data",imu,gt): path.mkdir(parents=True,exist_ok=True)
    cam0_rows=[]
    cam1_rows=[]
    for index,stamp in enumerate((1_000_000_000,1_050_000_000,1_100_000_000)):
        name=str(stamp)+".png"
        cam0_rows.append(f"{stamp},{name}")
        cam1_rows.append(f"{stamp+stereo_skew_ns},{name}")
        (cam0/"data"/name).write_bytes(b"fake-image-for-input-integrity-only")
        (cam1/"data"/name).write_bytes(b"fake-image-for-input-integrity-only")
    (cam0/"data.csv").write_text("#timestamp [ns],filename\n"+"\n".join(cam0_rows)+"\n")
    (cam1/"data.csv").write_text("#timestamp [ns],filename\n"+"\n".join(cam1_rows)+"\n")
    imu_rows=[]
    for stamp in range(1_000_000_000,1_105_000_000,5_000_000):
        imu_rows.append(f"{stamp},0,0,0,0,0,9.81")
    (imu/"data.csv").write_text("#timestamp [ns],w_x,w_y,w_z,a_x,a_y,a_z\n"+"\n".join(imu_rows)+"\n")
    gt_rows=[]
    for stamp in (1_000_000_000,1_050_000_000,1_100_000_000):
        gt_rows.append(f"{stamp},0,0,0,1,0,0,0,0,0,0,0,0,0,0,0,0")
    (gt/"data.csv").write_text("#timestamp [ns],p_x,p_y,p_z,q_w,q_x,q_y,q_z,vx,vy,vz,bg1,bg2,bg3,ba1,ba2,ba3\n"+"\n".join(gt_rows)+"\n")
    return root


def test_euroc_dataset_validator_accepts_complete_fixture(tmp_path: Path) -> None:
    root=write_sequence(tmp_path/"MH_01_easy")
    output=tmp_path/"report.json"
    proc=subprocess.run([sys.executable,str(SCRIPTS/"verify_euroc_dataset.py"),
                         "--sequence-root",str(root),"--output",str(output)],
                        capture_output=True,text=True,check=False)
    assert proc.returncode==0,proc.stdout+proc.stderr
    report=json.loads(output.read_text())
    assert report["status"]=="PASS"
    assert report["camera_frame_count"]==3
    assert report["ground_truth_pose_count"]==3
    assert len(report["ground_truth_csv_sha256"])==64


def test_euroc_dataset_validator_rejects_stereo_timestamp_skew(tmp_path: Path) -> None:
    root=write_sequence(tmp_path/"MH_01_easy",stereo_skew_ns=10_000_000)
    output=tmp_path/"report.json"
    proc=subprocess.run([sys.executable,str(SCRIPTS/"verify_euroc_dataset.py"),
                         "--sequence-root",str(root),"--output",str(output)],
                        capture_output=True,text=True,check=False)
    assert proc.returncode!=0
    report=json.loads(output.read_text())
    assert report["status"]=="FAIL"
    assert any("stereo timestamp skew" in error for error in report["errors"])


def test_euroc_ground_truth_preserves_nanosecond_precision(tmp_path: Path) -> None:
    module=load_script("evaluate_native_euroc.py")
    path=tmp_path/"groundtruth.csv"
    base=1_403_636_579_763_555_584
    path.write_text(
        "#timestamp [ns],px,py,pz,qw,qx,qy,qz\n"+
        f"{base},0,0,0,1,0,0,0\n"+
        f"{base+5_000_000},1,0,0,1,0,0,0\n"+
        f"{base+10_000_000},1,1,0,1,0,0,0\n"
    )
    trajectory=module.make_ground_truth(path,"euroc-test")
    assert [sample.timestamp_ns for sample in trajectory.samples]==[base,base+5_000_000,base+10_000_000]
    assert trajectory.samples[0].orientation_xyzw==pytest.approx((0,0,0,1))


def test_orb_euroc_seconds_are_converted_to_nanoseconds(tmp_path: Path) -> None:
    module=load_script("evaluate_native_euroc.py")
    path=tmp_path/"orb_seconds.txt"
    path.write_text(
        "1403636579.763555584 0 0 0 0 0 0 1\n"+
        "1403636579.813555584 1 0 0 0 0 0 1\n"+
        "1403636579.863555584 1 1 0 0 0 0 1\n"
    )
    estimate=module.make_estimate(path,trajectory_id="orb",provider_id="orb_slam3",
                                  frame_id="body",dataset_id="euroc-test",
                                  configuration_sha256="a"*64,timestamp_unit="seconds")
    assert [sample.timestamp_ns for sample in estimate.samples]==[
        1_403_636_579_763_555_584,
        1_403_636_579_813_555_584,
        1_403_636_579_863_555_584,
    ]


def test_euroc_timestamped_estimate_parsing_preserves_ns_and_quaternion(tmp_path: Path) -> None:
    module=load_script("evaluate_native_euroc.py")
    path=tmp_path/"orb.txt"
    base=1_403_636_579_763_555_584
    path.write_text(
        f"{base} 0 0 0 0 0 0 1\n"+
        f"{base+50_000_000} 1 0 0 0 0 0 1\n"+
        f"{base+100_000_000} 1 1 0 0 0 0 1\n"
    )
    estimate=module.make_estimate(path,trajectory_id="orb",provider_id="orb_slam3",
                                  frame_id="body",dataset_id="euroc-test",
                                  configuration_sha256="a"*64)
    assert [sample.timestamp_ns for sample in estimate.samples]==[base,base+50_000_000,base+100_000_000]
    assert estimate.samples[-1].position_m==pytest.approx((1,1,0))


def test_euroc_rosbag_and_runner_scripts_parse_without_ros_imports() -> None:
    import ast
    for filename in ("euroc_to_rosbag.py","run_native_euroc.py","record_vins_odometry.py",
                     "evaluate_native_euroc.py","verify_euroc_dataset.py"):
        ast.parse((SCRIPTS/filename).read_text(encoding="utf-8"),filename=filename)
    manifest=json.loads((ROOT/"toolchains/spatial_validation_manifest.v1.json").read_text())
    assert manifest["euroc_vio_profile"]["timestamp_tolerance_ns"]==5_000_000
    assert "orb_euroc_binary" in (SCRIPTS/"run_native_euroc.py").read_text()
