#!/usr/bin/env python3
"""Evaluate raw native KITTI trajectories with the ORANTHRA Python >=3.10 SDK.

ORB-SLAM3 exports timestamped TUM poses; each timestamp must associate with a
KITTI input time within the declared tolerance. VINS-Fusion exports one 3x4
matrix per input frame, requiring exact row-count equality before index mapping.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import platform
import sys
from typing import Any, Dict, List, Sequence, Tuple

from jsonschema import Draft202012Validator
from oranthra.spatial_sdk import ScaleStatus, TrackingState
from oranthra.trajectory_eval import AlignmentMode, PoseTrajectory, TrajectorySample, evaluate_trajectories


def sha256_file(path: Path) -> str:
    digest=hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_numeric_rows(path: Path, expected_fields: int) -> List[List[float]]:
    rows=[]
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
        if not line.strip(): continue
        try: row=[float(field) for field in line.split()]
        except ValueError as exc: raise ValueError("{}:{} contains a non-numeric value".format(path,line_no)) from exc
        if len(row)!=expected_fields: raise ValueError("{}:{} expected {} values, got {}".format(path,line_no,expected_fields,len(row)))
        if not all(math.isfinite(value) for value in row): raise ValueError("{}:{} contains non-finite values".format(path,line_no))
        rows.append(row)
    return rows


def matrix_to_quaternion(rows: Sequence[Sequence[float]]) -> Tuple[float,float,float,float]:
    """Convert a row-major 3x3 rotation matrix to a unit x,y,z,w quaternion."""
    m=[[float(rows[i][j]) for j in range(3)] for i in range(3)]
    trace=m[0][0]+m[1][1]+m[2][2]
    if trace>0.0:
        s=math.sqrt(trace+1.0)*2.0
        q=((m[2][1]-m[1][2])/s,(m[0][2]-m[2][0])/s,(m[1][0]-m[0][1])/s,0.25*s)
    elif m[0][0]>=m[1][1] and m[0][0]>=m[2][2]:
        s=math.sqrt(max(0.0,1.0+m[0][0]-m[1][1]-m[2][2]))*2.0
        q=(0.25*s,(m[0][1]+m[1][0])/s,(m[0][2]+m[2][0])/s,(m[2][1]-m[1][2])/s)
    elif m[1][1]>=m[2][2]:
        s=math.sqrt(max(0.0,1.0+m[1][1]-m[0][0]-m[2][2]))*2.0
        q=((m[0][1]+m[1][0])/s,0.25*s,(m[1][2]+m[2][1])/s,(m[0][2]-m[2][0])/s)
    else:
        s=math.sqrt(max(0.0,1.0+m[2][2]-m[0][0]-m[1][1]))*2.0
        q=((m[0][2]+m[2][0])/s,(m[1][2]+m[2][1])/s,0.25*s,(m[1][0]-m[0][1])/s)
    norm=math.sqrt(sum(value*value for value in q))
    if norm<1e-12 or not math.isfinite(norm): raise ValueError("rotation matrix did not produce a valid quaternion")
    return tuple(value/norm for value in q)  # type: ignore[return-value]


def kitti_matrix_pose(row: Sequence[float]) -> Tuple[Tuple[float,float,float],Tuple[float,float,float,float]]:
    if len(row)!=12: raise ValueError("KITTI trajectory pose rows must contain 12 numbers")
    rotation=[[row[0],row[1],row[2]],[row[4],row[5],row[6]],[row[8],row[9],row[10]]]
    position=(float(row[3]),float(row[7]),float(row[11]))
    quaternion=matrix_to_quaternion(rotation)
    return position, quaternion


def build_trajectory(
    trajectory_id: str, provider_id: str, frame_id: str,
    timestamps_seconds: Sequence[float], pose_rows: Sequence[Sequence[float]],
    dataset_id: str, configuration_sha256: str, artifact_sha256: str
) -> PoseTrajectory:
    if len(timestamps_seconds)!=len(pose_rows):
        raise ValueError("pose rows {} != timestamps {}".format(len(pose_rows),len(timestamps_seconds)))
    samples=[]
    previous=-1
    for index,(seconds,row) in enumerate(zip(timestamps_seconds,pose_rows)):
        timestamp_ns=int(round(float(seconds)*1_000_000_000))
        if timestamp_ns<=previous: raise ValueError("timestamps collapse or are not strictly increasing after nanosecond conversion")
        previous=timestamp_ns
        position,quaternion=kitti_matrix_pose(row)
        samples.append(TrajectorySample(
            timestamp_ns=timestamp_ns, position_m=position, orientation_xyzw=quaternion,
            tracking_state=TrackingState.TRACKING,timestamp_uncertainty_ns=0,
            source_ref="{}:row:{}".format(trajectory_id,index)
        ))
    return PoseTrajectory(
        trajectory_id=trajectory_id,provider_id=provider_id,frame_id=frame_id,
        scale_status=ScaleStatus.METRIC,samples=tuple(samples),
        dataset_id=dataset_id,configuration_sha256=configuration_sha256,
        artifact_sha256=artifact_sha256,clock_domain="kitti-times-seconds->ns"
    )


def build_tum_trajectory(
    trajectory_id: str, provider_id: str, frame_id: str,
    pose_rows: Sequence[Sequence[float]], dataset_id: str,
    configuration_sha256: str, artifact_sha256: str
) -> PoseTrajectory:
    """Parse timestamped TUM rows: timestamp_seconds tx ty tz qx qy qz qw."""
    samples=[]
    previous=-1
    for index,row in enumerate(pose_rows):
        if len(row)!=8: raise ValueError("TUM pose rows must contain timestamp, xyz and qxyzw")
        timestamp_ns=int(round(float(row[0])*1_000_000_000))
        if timestamp_ns<=previous: raise ValueError("TUM trajectory timestamps must be strictly increasing at nanosecond resolution")
        previous=timestamp_ns
        position=(float(row[1]),float(row[2]),float(row[3]))
        quaternion=tuple(float(v) for v in row[4:8])
        norm=math.sqrt(sum(v*v for v in quaternion))
        if abs(norm-1.0)>1e-3: raise ValueError("TUM pose quaternion is not unit length at row {}".format(index))
        samples.append(TrajectorySample(
            timestamp_ns=timestamp_ns,position_m=position,orientation_xyzw=quaternion,
            tracking_state=TrackingState.TRACKING,timestamp_uncertainty_ns=500_000,
            source_ref="{}:tum-row:{}".format(trajectory_id,index)
        ))
    return PoseTrajectory(
        trajectory_id=trajectory_id,provider_id=provider_id,frame_id=frame_id,
        scale_status=ScaleStatus.METRIC,samples=tuple(samples),dataset_id=dataset_id,
        configuration_sha256=configuration_sha256,artifact_sha256=artifact_sha256,
        clock_domain="kitti-times-seconds->ns"
    )


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-output",type=Path,required=True)
    parser.add_argument("--schema",type=Path,default=Path("schemas/trajectory_metrics_v1.schema.json"))
    parser.add_argument("--output",type=Path,help="Path to summary JSON; defaults to native-output/kitti_metrics_v1.json")
    parser.add_argument("--alignment",choices=("se3","none"),default="se3")
    parser.add_argument("--timestamp-tolerance-ns",type=int,default=5_000_000)
    parser.add_argument("--rpe-delta-samples",type=int,default=1)
    args=parser.parse_args()

    root=args.native_output.resolve()
    manifest_path=root/"native_run_manifest.json"
    if not manifest_path.is_file(): raise FileNotFoundError("native run manifest missing: "+str(manifest_path))
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status")!="PASS": raise RuntimeError("native run status is not PASS: {}".format(manifest.get("status")))
    integrity=manifest.get("dataset_integrity",{})
    if integrity.get("status")!="PASS": raise RuntimeError("dataset integrity status is not PASS")
    timestamps=[float(line) for line in (root/"input"/"times.txt").read_text(encoding="utf-8").splitlines() if line.strip()]
    ground_truth=parse_numeric_rows(root/"input"/"groundtruth_poses.txt",12)
    if len(timestamps)!=len(ground_truth): raise ValueError("ground truth rows must exactly match times.txt")
    if len(timestamps)!=manifest.get("pose_count_expected"): raise ValueError("copied timestamps do not match native run manifest")
    dataset_id="KITTI-Odometry-seq-{}-{}-{}".format(manifest["dataset_sequence"],integrity["times_sha256"][:12],integrity["ground_truth_sha256"][:12])
    reference=build_trajectory(
        "kitti-ground-truth-"+manifest["dataset_sequence"],"KITTI ground truth","kitti-ground-truth",
        timestamps,ground_truth,dataset_id,integrity["ground_truth_sha256"],integrity["ground_truth_sha256"]
    )
    alignment=AlignmentMode(args.alignment)
    runs=[]
    for engine in ("orb_slam3","vins_fusion"):
        result=manifest.get("engine_results",{}).get(engine)
        if result is None: continue
        if result.get("status")!="PASS": raise RuntimeError("{} run is not PASS: {}".format(engine,result.get("status")))
        trajectory_path=Path(result["trajectory_path"])
        if not trajectory_path.is_absolute(): trajectory_path=root/trajectory_path
        if not trajectory_path.is_file(): raise FileNotFoundError("trajectory artifact missing: "+str(trajectory_path))
        settings_sha=result.get("settings_sha256")
        if not settings_sha:
            raise ValueError("{} run manifest lacks settings_sha256; rerun using the updated native runner".format(engine))
        artifact_sha=sha256_file(trajectory_path)
        if engine=="orb_slam3":
            raw_rows=parse_numeric_rows(trajectory_path,8)
            if len(raw_rows)<3: raise ValueError("ORB-SLAM3 TUM trajectory needs at least 3 valid timestamped poses")
            estimate=build_tum_trajectory(
                engine+"-"+manifest["dataset_sequence"],engine,engine+"-world",
                raw_rows,dataset_id,settings_sha,artifact_sha
            )
        else:
            raw_rows=parse_numeric_rows(trajectory_path,12)
            if len(raw_rows)!=len(timestamps):
                raise ValueError("{} trajectory has {} rows but KITTI timestamps have {}; refusing index-based silent realignment".format(engine,len(raw_rows),len(timestamps)))
            estimate=build_trajectory(
                engine+"-"+manifest["dataset_sequence"],engine,engine+"-world",
                timestamps,raw_rows,dataset_id,settings_sha,artifact_sha
            )
        metrics=evaluate_trajectories(
            reference,estimate,alignment=alignment,
            timestamp_tolerance_ns=args.timestamp_tolerance_ns,
            rpe_delta_samples=args.rpe_delta_samples
        )
        runs.append({"engine":engine,"trajectory_file":str(trajectory_path),"trajectory_sha256":artifact_sha,"settings_sha256":settings_sha,"trajectory_rows":len(raw_rows),"tracking_coverage":result.get("tracking_coverage"),"metrics":metrics.to_dict()})

    schema=json.loads(args.schema.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    summary={
        "schema_version":"1.0",
        "status":"PASS",
        "evidence_class":"native KITTI sequence execution and computed trajectory metrics",
        "created_utc":datetime.now().astimezone().isoformat(),
        "host":{"platform":platform.platform(),"python":sys.version.split()[0]},
        "dataset":{"family":"KITTI Odometry","sequence":manifest["dataset_sequence"],"dataset_id":dataset_id,"frame_count":len(timestamps),"times_sha256":integrity["times_sha256"],"ground_truth_sha256":integrity["ground_truth_sha256"]},
        "source_revisions":manifest.get("source_revisions",{}),
        "alignment_policy":alignment.value,
        "scale_note":"Stereo metric scale is reported under SE3 alignment. No Sim3 scale normalization is used in this comparison.",
        "timestamp_matching_policy":"Explicit nearest timestamp matching, tolerance {} ns; ORB-SLAM3 uses TUM timestamps, VINS row order must equal the KITTI frame list.".format(args.timestamp_tolerance_ns),
        "runs":runs,
        "limitations":["These results are specific to the pinned source/configuration, dataset sequence, container and hardware recorded with the run.","A trajectory metric is not a guarantee of user-task utility or product safety.","Image contents are not individually hashed by default; dataset listing, times and ground-truth hashes are retained."]
    }
    for run in runs:
        Draft202012Validator(schema).validate(run["metrics"])
    target=(args.output or (root/"kitti_metrics_v1.json")).resolve()
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(summary,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({"status":"PASS","output":str(target),"engine_count":len(runs),"metrics":[{"engine":r["engine"],"ate_rmse_m":r["metrics"]["translation_ate_rmse_m"],"rpe_rmse_m":r["metrics"]["translation_rpe_rmse_m"]} for r in runs]},indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
