#!/usr/bin/env python3
"""Validate an extracted EuRoC MAV sequence without running a VIO estimator."""
from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import json
import math
from pathlib import Path
import platform
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def numeric_csv_rows(path: Path, min_fields: int) -> List[List[str]]:
    rows: List[List[str]] = []
    with path.open("r", encoding="utf-8", newline="") as stream:
        for line_no, row in enumerate(csv.reader(stream), 1):
            if not row or not any(value.strip() for value in row):
                continue
            if row[0].lstrip().startswith("#"):
                continue
            if len(row) < min_fields:
                raise ValueError("{}:{} expected at least {} fields; got {}".format(path, line_no, min_fields, len(row)))
            rows.append([value.strip() for value in row])
    if not rows:
        raise ValueError("no data rows found in {}".format(path))
    return rows


def timestamps(rows: List[List[str]], path: Path) -> List[int]:
    result=[]
    for line_no, row in enumerate(rows,1):
        try: stamp=int(row[0])
        except ValueError as exc: raise ValueError("{} data row {} has a non-integer timestamp".format(path,line_no)) from exc
        if stamp < 0: raise ValueError("{} data row {} has negative timestamp".format(path,line_no))
        if result and stamp <= result[-1]: raise ValueError("{} timestamps must be strictly increasing".format(path))
        result.append(stamp)
    return result


def image_path(image_dir: Path, name: str) -> Path:
    path=image_dir/name
    if path.is_file(): return path
    if not Path(name).suffix:
        candidate=image_dir/(name+".png")
        if candidate.is_file(): return candidate
    return path


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sequence-root",type=Path,required=True,help="Extracted EuRoC sequence root such as MH_01_easy")
    parser.add_argument("--output",type=Path,default=Path("artifacts/spatial_validation/euroc_integrity.json"))
    parser.add_argument("--stereo-tolerance-ns",type=int,default=3_000_000)
    args=parser.parse_args()

    seq=args.sequence_root.resolve()
    mav=seq/"mav0"
    required={
        "cam0_csv":mav/"cam0"/"data.csv",
        "cam1_csv":mav/"cam1"/"data.csv",
        "imu_csv":mav/"imu0"/"data.csv",
        "ground_truth_csv":mav/"state_groundtruth_estimate0"/"data.csv",
        "cam0_dir":mav/"cam0"/"data",
        "cam1_dir":mav/"cam1"/"data",
    }
    errors=[]
    for name,path in required.items():
        if not path.exists(): errors.append("missing {}: {}".format(name,path))
    if errors:
        report={"schema_version":"1.0","status":"FAIL","evidence_class":"EuRoC dataset integrity check, no VIO run",
                "sequence_root":str(seq),"errors":errors}
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
        print(json.dumps(report,indent=2,sort_keys=True))
        return 2

    try:
        cam0_rows=numeric_csv_rows(required["cam0_csv"],2)
        cam1_rows=numeric_csv_rows(required["cam1_csv"],2)
        imu_rows=numeric_csv_rows(required["imu_csv"],7)
        gt_rows=numeric_csv_rows(required["ground_truth_csv"],8)
        cam0_ts=timestamps(cam0_rows,required["cam0_csv"])
        cam1_ts=timestamps(cam1_rows,required["cam1_csv"])
        imu_ts=timestamps(imu_rows,required["imu_csv"])
        gt_ts=timestamps(gt_rows,required["ground_truth_csv"])
        for path, rows, label in ((required["imu_csv"],imu_rows,"IMU"),(required["ground_truth_csv"],gt_rows,"ground truth")):
            for row_no,row in enumerate(rows,1):
                try: values=[float(x) for x in row[1:]]
                except ValueError as exc: raise ValueError("{} row {} contains non-numeric values".format(label,row_no)) from exc
                if not all(math.isfinite(x) for x in values):
                    raise ValueError("{} row {} contains non-finite values".format(label,row_no))
        for camera, rows, folder in (
            ("cam0",cam0_rows,required["cam0_dir"]),
            ("cam1",cam1_rows,required["cam1_dir"]),
        ):
            listed=[]
            missing=[]
            for row in rows:
                path=image_path(folder,row[1])
                if not path.is_file(): missing.append(row[1])
                else: listed.append(path.name)
            actual=sorted(path.name for path in folder.glob("*.png"))
            if missing: errors.append("{} data.csv references missing images: {}".format(camera,missing[:10]))
            if len(actual)!=len(rows): errors.append("{} image count {} != data.csv rows {}".format(camera,len(actual),len(rows)))
            if sorted(listed)!=actual: errors.append("{} data.csv image list and PNG directory differ".format(camera))
            expected_names=sorted(row[1] if Path(row[1]).suffix else row[1]+".png" for row in rows)
            if expected_names!=actual: errors.append("{} image names do not correspond exactly to data.csv".format(camera))

        if len(cam0_ts)!=len(cam1_ts): errors.append("stereo camera frame counts differ")
        min_skew=max_skew=0
        if cam0_ts and cam1_ts:
            skews=[]
            for stamp in cam0_ts:
                index=bisect.bisect_left(cam1_ts,stamp)
                candidates=cam1_ts[max(0,index-1):min(len(cam1_ts),index+1)]
                skews.append(min(abs(stamp-other) for other in candidates))
            min_skew=min(skews)
            max_skew=max(skews)
            if max_skew>args.stereo_tolerance_ns:
                errors.append("maximum stereo timestamp skew {} ns exceeds tolerance {} ns".format(max_skew,args.stereo_tolerance_ns))
        if len(imu_ts)<len(cam0_ts): errors.append("IMU sample count is unexpectedly below camera frame count")
        if len(gt_ts)<3: errors.append("ground truth needs at least 3 pose rows")

        file_list=[]
        for label,rows,folder in (("cam0",cam0_rows,required["cam0_dir"]),("cam1",cam1_rows,required["cam1_dir"])):
            for row in rows:
                path=image_path(folder,row[1])
                if path.is_file(): file_list.append("{}:{}:{}".format(label,path.name,path.stat().st_size))
        image_listing_sha=hashlib.sha256(("\n".join(file_list)+"\n").encode("utf-8")).hexdigest()
        report={
            "schema_version":"1.0",
            "status":"PASS" if not errors else "FAIL",
            "evidence_class":"EuRoC dataset integrity check; this is not a VIO run",
            "sequence_root":str(seq),
            "sequence_name":seq.name,
            "camera_frame_count":len(cam0_ts),
            "cam0_frame_count":len(cam0_ts),
            "cam1_frame_count":len(cam1_ts),
            "imu_sample_count":len(imu_ts),
            "ground_truth_pose_count":len(gt_ts),
            "cam0_timestamps_sha256":sha256_file(required["cam0_csv"]),
            "cam1_timestamps_sha256":sha256_file(required["cam1_csv"]),
            "imu_csv_sha256":sha256_file(required["imu_csv"]),
            "ground_truth_csv_sha256":sha256_file(required["ground_truth_csv"]),
            "image_listing_sha256":image_listing_sha,
            "image_bytes_total":sum(path.stat().st_size for folder in (required["cam0_dir"],required["cam1_dir"]) for path in folder.glob("*.png")),
            "image_bytes_individually_hashed":False,
            "stereo_tolerance_ns":args.stereo_tolerance_ns,
            "max_stereo_timestamp_skew_ns":max_skew,
            "errors":errors,
            "host":{"platform":platform.platform(),"python":sys.version.split()[0]}
        }
    except Exception as exc:
        report={"schema_version":"1.0","status":"FAIL","evidence_class":"EuRoC dataset integrity check, no VIO run",
                "sequence_root":str(seq),"errors":[repr(exc)]}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2,sort_keys=True))
    return 0 if report["status"]=="PASS" else 2


if __name__=="__main__":
    raise SystemExit(main())
