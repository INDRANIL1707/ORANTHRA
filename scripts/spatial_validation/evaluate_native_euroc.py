#!/usr/bin/env python3
"""Evaluate timestamped stereo-inertial EuRoC poses against body-frame ground truth."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import platform
import statistics
import sys
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone
from typing import Any, Dict, List, Sequence, Tuple

from jsonschema import Draft202012Validator
from oranthra.spatial_sdk import ScaleStatus, TrackingState
from oranthra.trajectory_eval import AlignmentMode, PoseTrajectory, TrajectorySample, evaluate_trajectories


def sha256_file(path: Path) -> str:
    digest=hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda:stream.read(1024*1024),b""):
            digest.update(block)
    return digest.hexdigest()


def numeric_rows(path: Path, min_fields: int) -> List[List[float]]:
    rows=[]
    with path.open("r",encoding="utf-8",newline="") as stream:
        for line_no,raw in enumerate(stream,1):
            if not raw.strip(): continue
            if "," in raw:
                line=next(csv.reader([raw]))
            else:
                line=raw.split()
            if line and line[0].lstrip().startswith("#"): continue
            if len(line)<min_fields: raise ValueError("{}:{} expected at least {} fields, got {}".format(path,line_no,min_fields,len(line)))
            try: values=[float(value) for value in line]
            except ValueError as exc: raise ValueError("{}:{} contains a non-numeric field".format(path,line_no)) from exc
            if not all(math.isfinite(value) for value in values): raise ValueError("{}:{} contains non-finite values".format(path,line_no))
            rows.append(values)
    if not rows: raise ValueError("no pose rows found in {}".format(path))
    return rows


def normalize_quaternion(q: Sequence[float], source: str, row_index: int) -> Tuple[float,float,float,float]:
    values=tuple(float(value) for value in q)
    norm=math.sqrt(sum(value*value for value in values))
    if not math.isfinite(norm) or abs(norm-1.0)>1e-3:
        raise ValueError("{} row {} quaternion norm {} is not unit length".format(source,row_index,norm))
    return tuple(value/norm for value in values)  # type: ignore[return-value]


def parse_timestamped_rows(path: Path, *, csv_mode: bool, timestamp_unit: str = "nanoseconds") -> List[Tuple[int,List[float]]]:
    if timestamp_unit not in ("seconds","nanoseconds"):
        raise ValueError("timestamp_unit must be seconds or nanoseconds")
    def to_ns(raw: str) -> int:
        value=Decimal(raw.strip())
        if not value.is_finite() or value < 0: raise ValueError("timestamp must be finite and non-negative")
        if timestamp_unit=="seconds": value *= Decimal("1000000000")
        return int(value.quantize(Decimal("1"),rounding=ROUND_HALF_UP))
    parsed=[]
    if csv_mode:
        with path.open("r",encoding="utf-8",newline="") as stream:
            iterator=csv.reader(stream)
            raw_rows=(row for row in iterator if row and any(value.strip() for value in row) and not row[0].lstrip().startswith("#"))
            source_rows=raw_rows
            for line_index,row in enumerate(source_rows,1):
                if len(row)<8: raise ValueError("{} row {} has fewer than 8 pose fields".format(path,line_index))
                try:
                    timestamp=to_ns(row[0])
                    values=[float(value) for value in row[1:8]]
                except Exception as exc: raise ValueError("{} row {} contains invalid pose values".format(path,line_index)) from exc
                if not all(math.isfinite(value) for value in values): raise ValueError("{} row {} contains non-finite pose values".format(path,line_index))
                parsed.append((timestamp,values))
    else:
        for line_index,line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
            if not line.strip(): continue
            fields=line.split()
            if len(fields)!=8: raise ValueError("{}:{} expected 8 timestamped pose fields".format(path,line_index))
            try:
                timestamp=to_ns(fields[0])
                values=[float(value) for value in fields[1:8]]
            except Exception as exc: raise ValueError("{}:{} contains invalid pose values".format(path,line_index)) from exc
            if not all(math.isfinite(value) for value in values): raise ValueError("{}:{} contains non-finite pose values".format(path,line_index))
            parsed.append((timestamp,values))
    if not parsed: raise ValueError("no timestamped pose rows found in {}".format(path))
    for index in range(1,len(parsed)):
        if parsed[index][0] <= parsed[index-1][0]:
            raise ValueError("{} timestamps must be strictly increasing".format(path))
    return parsed


def make_ground_truth(path: Path, dataset_id: str) -> PoseTrajectory:
    rows=parse_timestamped_rows(path,csv_mode=True)
    samples=[]
    for index,(timestamp,values) in enumerate(rows):
        # EuRoC CSV quaternion ordering is q_RS_w, q_RS_x, q_RS_y, q_RS_z.
        quaternion=normalize_quaternion((values[4],values[5],values[6],values[3]),str(path),index)
        samples.append(TrajectorySample(
            timestamp_ns=timestamp,
            position_m=(values[0],values[1],values[2]),
            orientation_xyzw=quaternion,
            tracking_state=TrackingState.TRACKING,
            timestamp_uncertainty_ns=0,
            source_ref="euroc-ground-truth:row:{}".format(index),
        ))
    digest=sha256_file(path)
    return PoseTrajectory(
        trajectory_id="euroc-ground-truth",
        provider_id="EuRoC ground truth",
        frame_id="euroc-world-body",
        scale_status=ScaleStatus.METRIC,
        samples=tuple(samples),
        dataset_id=dataset_id,
        configuration_sha256=digest,
        artifact_sha256=digest,
        clock_domain="euroc-mav-ns",
    )


def make_estimate(path: Path, *, trajectory_id: str, provider_id: str,
                  frame_id: str, dataset_id: str, configuration_sha256: str,
                  timestamp_unit: str = "nanoseconds") -> PoseTrajectory:
    rows=parse_timestamped_rows(path,csv_mode=False,timestamp_unit=timestamp_unit)
    samples=[]
    for index,(timestamp,values) in enumerate(rows):
        quaternion=normalize_quaternion(values[3:7],str(path),index)
        samples.append(TrajectorySample(
            timestamp_ns=timestamp,
            position_m=(values[0],values[1],values[2]),
            orientation_xyzw=quaternion,
            tracking_state=TrackingState.TRACKING,
            timestamp_uncertainty_ns=500_000,
            source_ref="{}:row:{}".format(trajectory_id,index),
        ))
    return PoseTrajectory(
        trajectory_id=trajectory_id,
        provider_id=provider_id,
        frame_id=frame_id,
        scale_status=ScaleStatus.METRIC,
        samples=tuple(samples),
        dataset_id=dataset_id,
        configuration_sha256=configuration_sha256,
        artifact_sha256=sha256_file(path),
        clock_domain="euroc-mav-ns",
    )


def median_interval_ns(trajectory: PoseTrajectory) -> int:
    differences=[b.timestamp_ns-a.timestamp_ns for a,b in zip(trajectory.samples,trajectory.samples[1:])]
    return int(statistics.median(differences)) if differences else 0


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native-output",type=Path,required=True)
    parser.add_argument("--schema",type=Path,default=Path("schemas/trajectory_metrics_v1.schema.json"))
    parser.add_argument("--output",type=Path)
    parser.add_argument("--timestamp-tolerance-ns",type=int,default=5_000_000)
    parser.add_argument("--target-rpe-interval-ns",type=int,default=100_000_000)
    args=parser.parse_args()

    root=args.native_output.resolve()
    manifest_path=root/"euroc_run_manifest.json"
    if not manifest_path.is_file(): raise FileNotFoundError("EuRoC native run manifest missing: "+str(manifest_path))
    manifest=json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status")!="PASS": raise RuntimeError("native EuRoC run status is not PASS: {}".format(manifest.get("status")))
    ground_truth_path=root/"input"/"groundtruth.csv"
    if not ground_truth_path.is_file(): raise FileNotFoundError("copied EuRoC ground-truth CSV missing")
    gt_sha=sha256_file(ground_truth_path)
    dataset_id="EuRoC-{}-{}".format(manifest["dataset_sequence"],gt_sha[:16])
    reference=make_ground_truth(ground_truth_path,dataset_id)
    schema=json.loads(args.schema.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)

    run_specs={
        "orb_slam3":("orb/f_oranthra_euroc.txt","ORB-SLAM3 stereo-inertial","orb_slam3"),
        "vins_fusion":("vins/trajectory_tum_ns.txt","VINS-Fusion stereo-inertial","vins_fusion"),
    }
    results=[]
    for key,(relative,provider,frame_id) in run_specs.items():
        item=manifest.get("engines",{}).get(key)
        if item is None: continue
        if item.get("status")!="PASS": raise RuntimeError("{} native run status is not PASS".format(key))
        trajectory_path=root/relative
        if not trajectory_path.is_file(): raise FileNotFoundError("trajectory artifact missing: "+str(trajectory_path))
        config_sha=item.get("settings_sha256")
        if not config_sha: raise ValueError("{} settings hash missing".format(key))
        estimate=make_estimate(
            trajectory_path,trajectory_id=key+"-"+manifest["dataset_sequence"],
            provider_id=provider,frame_id=frame_id,dataset_id=dataset_id,
            configuration_sha256=config_sha,
            timestamp_unit="seconds" if key=="orb_slam3" else "nanoseconds"
        )
        interval=median_interval_ns(estimate)
        if interval<=0: raise ValueError("{} has no measurable sample interval".format(key))
        rpe_delta=max(1,int(round(args.target_rpe_interval_ns/float(interval))))
        metrics=evaluate_trajectories(
            reference,estimate,alignment=AlignmentMode.SE3,
            timestamp_tolerance_ns=args.timestamp_tolerance_ns,
            rpe_delta_samples=rpe_delta,
        )
        metric_dict=metrics.to_dict()
        Draft202012Validator(schema).validate(metric_dict)
        results.append({
            "engine":key,
            "trajectory_path":relative,
            "trajectory_sha256":sha256_file(trajectory_path),
            "settings_sha256":config_sha,
            "trajectory_pose_count":len(estimate.samples),
            "reference_ground_truth_count":len(reference.samples),
            "median_estimate_interval_ns":interval,
            "target_rpe_interval_ns":args.target_rpe_interval_ns,
            "rpe_delta_samples_used":rpe_delta,
            "approximate_rpe_interval_ns":interval*rpe_delta,
            "timestamp_match_tolerance_ns":args.timestamp_tolerance_ns,
            "coverage_relative_to_reference":metrics.matched_pose_count/float(len(reference.samples)),
            "matched_pose_count":metrics.matched_pose_count,
            "metrics":metric_dict,
            "source_frame_labels":item.get("recorder_status",{}),
        })

    if len(results)==0: raise RuntimeError("no native engine result was found")
    report={
        "schema_version":"1.0",
        "status":"PASS",
        "evidence_class":"native stereo-inertial EuRoC execution and quantitative metrics",
        "created_utc":datetime.now(timezone.utc).isoformat(),
        "host":{"platform":platform.platform(),"python":sys.version.split()[0]},
        "dataset":{"family":"EuRoC MAV","sequence":manifest["dataset_sequence"],"dataset_id":dataset_id,
                   "ground_truth_sha256":gt_sha,"ground_truth_pose_count":len(reference.samples),
                   "camera_timestamp_file_sha256":sha256_file(root/"input"/"cam0_data.csv"),
                   "camera_frame_count":manifest["dataset_integrity"]["camera_frame_count"]},
        "source_revisions":manifest.get("source_revisions",{}),
        "native_build_manifest_sha256":manifest.get("native_build_manifest_sha256"),
        "alignment_policy":"SE3 only; estimates are compared in metric scale against EuRoC body-state ground truth.",
        "scientific_interpretation_status":"REVIEW_REQUIRED",
        "frame_convention_review":{"status":"REQUIRED","reason":"The pinned VINS-Fusion publisher sets header.frame_id and child_frame_id to world while publishing estimator body-state position/orientation. Independently verify the pose and ground-truth frame conventions before accepting a comparative scientific claim."},
        "timestamp_match_tolerance_ns":args.timestamp_tolerance_ns,
        "rpe_policy":"Per-engine sample delta is selected to approximate the same target time interval; actual median interval, chosen delta count and approximate interval are reported. These intervals may still differ under lost frames.",
        "results":results,
        "limitations":[
            "The evaluation assumes ORB-SLAM3 SaveTrajectoryEuRoC in IMU mode reports body-state poses; that behaviour should be checked against the pinned source and ground-truth frame convention.",
            "VINS-Fusion's pinned upstream labels both odometry header and child frame as world; the estimator state is sourced from its body-state Ps/Rs. This nonstandard frame label is recorded and must be independently reviewed.",
            "Offline dataset performance does not prove live-device synchronization, user-task benefit or product safety.",
        ],
    }
    target=(args.output or (root/"euroc_metrics_v1.json")).resolve()
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({"status":"PASS","output":str(target),"results":[
        {"engine":result["engine"],"ate_rmse_m":result["metrics"]["translation_ate_rmse_m"],
         "rpe_rmse_m":result["metrics"]["translation_rpe_rmse_m"],
         "rotation_ate_rmse_rad":result["metrics"]["rotation_ate_rmse_rad"],
         "matched_pose_count":result["matched_pose_count"]} for result in results
    ]},indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
