#!/usr/bin/env python3
"""Capture non-secret environment and dataset readiness facts before experiments."""
from __future__ import annotations

import argparse
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List


def command_output(args: List[str], timeout: int = 8) -> Dict[str, Any]:
    if shutil.which(args[0]) is None:
        return {"available":False,"command":args,"output":None,"exit_code":None}
    try:
        p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=timeout,check=False)
        return {"available":True,"command":args,"output":p.stdout.strip()[-12000:],"exit_code":p.returncode}
    except Exception as exc:
        return {"available":True,"command":args,"output":repr(exc),"exit_code":None}


def package_version(name: str) -> Dict[str, Any]:
    try:
        return {"installed":True,"version":importlib.metadata.version(name)}
    except importlib.metadata.PackageNotFoundError:
        return {"installed":False,"version":None}


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root",type=Path,default=Path.cwd())
    parser.add_argument("--output",type=Path,default=Path("artifacts/spatial_validation/preflight.json"))
    parser.add_argument("--kitti-root",type=Path,default=None)
    args=parser.parse_args()
    root=args.repo_root.resolve()
    kitti=(args.kitti_root or (Path(os.environ["KITTI_ROOT"]) if os.environ.get("KITTI_ROOT") else None))
    mem={}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            key,value=line.split(":",1)
            if key in ("MemTotal","MemAvailable","SwapTotal","SwapFree"):
                fields=value.strip().split()
                mem[key+"_kB"]=int(fields[0]) if fields else None
    except Exception:
        mem={"available":False}
    disk=shutil.disk_usage(root) if root.exists() else None
    cgroup={}
    for name in ("/sys/fs/cgroup/memory.max","/sys/fs/cgroup/memory.current","/sys/fs/cgroup/cpu.max"):
        try:cgroup[name]=Path(name).read_text().strip()
        except Exception:pass
    git={}
    for key,cmd in {
        "is_work_tree":["git","-C",str(root),"rev-parse","--is-inside-work-tree"],
        "head":["git","-C",str(root),"rev-parse","HEAD"],
        "branch":["git","-C",str(root),"branch","--show-current"],
        "status":["git","-C",str(root),"status","--short"],
    }.items():
        git[key]=command_output(cmd)
    modules={}
    for module in ("numpy","pytest","jsonschema","pxr","rospy","torch","jax","scipy"):
        spec=importlib.util.find_spec(module)
        modules[module]={"available":spec is not None,"origin":getattr(spec,"origin",None) if spec else None}
    kitti_report=None
    if kitti:
        seq=kitti/"sequences"/"00"
        kitti_report={
            "root":str(kitti.resolve()),
            "root_exists":kitti.exists(),
            "sequence_00_exists":seq.exists(),
            "image_0_count":len(list((seq/"image_0").glob("*.png"))) if (seq/"image_0").exists() else 0,
            "image_1_count":len(list((seq/"image_1").glob("*.png"))) if (seq/"image_1").exists() else 0,
            "times_exists":(seq/"times.txt").is_file(),
            "poses_00_exists":(kitti/"poses"/"00.txt").is_file(),
        }
    report={
        "schema_version":"1.0",
        "created_utc":datetime.now(timezone.utc).isoformat(),
        "evidence_class":"environment inventory; not a test result",
        "repo_root":str(root),
        "host":{"platform":platform.platform(),"python":sys.version,"executable":sys.executable,"architecture":platform.machine(),"processor":platform.processor(),"cpu_count":os.cpu_count()},
        "memory":mem,
        "cgroup":cgroup,
        "disk":{"total_bytes":disk.total,"used_bytes":disk.used,"free_bytes":disk.free} if disk else None,
        "modules":modules,
        "distributions":{name:package_version(name) for name in ("numpy","pytest","jsonschema","usd-core","oranthra-sdk","build","wheel")},
        "commands":{
            "cmake":command_output(["cmake","--version"]),
            "git":command_output(["git","--version"]),
            "docker":command_output(["docker","version","--format","{{.Client.Version}} / {{.Server.Version}}"],timeout=15),
            "nvidia_smi":command_output(["nvidia-smi","--query-gpu=name,memory.total,driver_version","--format=csv,noheader"]),
            "ros_version":command_output(["bash","-lc","source /opt/ros/noetic/setup.bash >/dev/null 2>&1 && echo $ROS_DISTRO || true"]),
        },
        "git":git,
        "dataset":kitti_report,
        "secret_values_recorded":False,
        "notes":[
            "Environment inventory is not evidence of code correctness.",
            "A skipped real OpenUSD test must remain SKIPPED/BLOCKED, never PASS.",
            "Cloud/host/container image digest and native source revision must be present for a complete native-run report."
        ]
    }
    target=args.output.resolve()
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({"output":str(target),"python":report["host"]["python"].splitlines()[0],"pxr":modules["pxr"]["available"],"docker":report["commands"]["docker"]["available"],"kitti_ready":bool(kitti_report and kitti_report["sequence_00_exists"])},indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
