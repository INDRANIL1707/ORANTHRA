#!/usr/bin/env python3
"""Strict KITTI Odometry sequence validator; never starts a SLAM engine."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import sys
from typing import Any


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kitti-root", type=Path, required=True, help="KITTI odometry root containing sequences/ and poses/")
    parser.add_argument("--sequence", default="00")
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    args = parser.parse_args()

    root = args.kitti_root.resolve()
    seq = root / "sequences" / args.sequence
    times_path = seq / "times.txt"
    gt_path = root / "poses" / f"{args.sequence}.txt"
    errors: list[str] = []
    if not root.is_dir(): errors.append(f"KITTI root not found: {root}")
    for required in (seq / "image_0", seq / "image_1", times_path, gt_path):
        if not required.exists(): errors.append(f"required path missing: {required}")
    if errors:
        report = {"schema_version":"1.0","status":"FAIL","root":str(root),"sequence":args.sequence,"errors":errors}
        rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
        if args.output: args.output.parent.mkdir(parents=True, exist_ok=True); args.output.write_text(rendered)
        print(rendered, end="")
        return 2

    times: list[float] = []
    for line_no, line in enumerate(times_path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip(): continue
        try:
            value = float(line.strip())
            if not math.isfinite(value) or value < 0: raise ValueError("timestamp must be finite and non-negative")
            if times and value <= times[-1]: raise ValueError("timestamps must be strictly increasing")
            times.append(value)
        except ValueError as exc:
            errors.append(f"{times_path}:{line_no}: {exc}")
    gt_lines = [line for line in gt_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    for line_no, line in enumerate(gt_lines, 1):
        fields=line.split()
        if len(fields)!=12:
            errors.append(f"{gt_path}:{line_no}: expected 12 pose fields, got {len(fields)}")
            break
        try:
            values=[float(x) for x in fields]
            if not all(math.isfinite(x) for x in values): raise ValueError("non-finite pose value")
        except ValueError as exc:
            errors.append(f"{gt_path}:{line_no}: {exc}")
            break

    images: dict[str, list[Path]] = {}
    expected_names = [f"{index:06d}.png" for index in range(len(times))]
    for camera in ("image_0", "image_1"):
        folder=seq/camera
        paths=sorted(folder.glob("*.png"))
        images[camera]=paths
        if len(paths)!=len(times):
            errors.append(f"{camera} PNG count {len(paths)} != times.txt rows {len(times)}")
        actual_names=[path.name for path in paths]
        if actual_names != expected_names:
            missing=sorted(set(expected_names)-set(actual_names))
            unexpected=sorted(set(actual_names)-set(expected_names))
            errors.append(f"{camera} frame names must be contiguous six-digit KITTI indices; missing={missing[:10]} unexpected={unexpected[:10]}")
        if not paths:
            errors.append(f"{camera} contains no PNG frames")
    if len(gt_lines)!=len(times):
        errors.append(f"ground-truth pose rows {len(gt_lines)} != times.txt rows {len(times)}")

    listing = []
    for camera in ("image_0","image_1"):
        listing.extend(f"{camera}/{p.name}:{p.stat().st_size}" for p in images[camera])
    listing_sha=hashlib.sha256(("\n".join(listing)+"\n").encode()).hexdigest()
    total_image_bytes=sum(p.stat().st_size for values in images.values() for p in values)
    report: dict[str, Any] = {
        "schema_version":"1.0",
        "status":"PASS" if not errors else "FAIL",
        "evidence_class":"dataset integrity check; not a SLAM run",
        "dataset_family":"KITTI Odometry",
        "root":str(root),
        "sequence":args.sequence,
        "sequence_path":str(seq),
        "frame_count":len(times),
        "image_0_count":len(images["image_0"]),
        "image_1_count":len(images["image_1"]),
        "ground_truth_rows":len(gt_lines),
        "times_sha256":sha256_file(times_path),
        "ground_truth_sha256":sha256_file(gt_path),
        "image_listing_sha256":listing_sha,
        "image_total_bytes":total_image_bytes,
        "image_bytes_individually_hashed":False,
        "host":{"platform":platform.platform(),"python":sys.version.split()[0]},
        "errors":errors,
    }
    rendered=json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(rendered,encoding="utf-8")
    print(rendered,end="")
    return 0 if not errors else 2


if __name__=="__main__":
    raise SystemExit(main())
