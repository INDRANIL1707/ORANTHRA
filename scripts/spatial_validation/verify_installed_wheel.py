#!/usr/bin/env python3
"""Install a built wheel in an isolated venv, then test the installed package."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List


def run(name: str, command: List[str], *, cwd: Path, env: Dict[str,str], log: Path, timeout: int=3600) -> Dict[str,Any]:
    started=datetime.now(timezone.utc).isoformat()
    with log.open("w",encoding="utf-8",errors="replace") as stream:
        stream.write("command="+json.dumps(command)+"\n")
        stream.write("cwd="+str(cwd)+"\n\n")
        try:
            p=subprocess.run(command,cwd=str(cwd),env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=timeout,check=False)
            code=p.returncode
        except subprocess.TimeoutExpired:
            code=124
            stream.write("\nTIMEOUT after {} seconds\n".format(timeout))
        except Exception as exc:
            code=125
            stream.write("\nEXECUTION ERROR: {!r}\n".format(exc))
    return {"name":name,"command":command,"log":str(log),"started_utc":started,
            "exit_code":code,"status":"PASS" if code==0 else "FAIL"}


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wheel",type=Path,required=True)
    parser.add_argument("--repo-root",type=Path,required=True)
    parser.add_argument("--output-dir",type=Path,required=True)
    args=parser.parse_args()
    wheel=args.wheel.resolve()
    repo=args.repo_root.resolve()
    out=args.output_dir.resolve()
    out.mkdir(parents=True,exist_ok=True)
    logs=out/"logs";logs.mkdir(exist_ok=True)
    if not wheel.is_file(): raise FileNotFoundError(wheel)
    venv=out/"venv"
    base_env=os.environ.copy()
    base_env.pop("PYTHONPATH",None)
    steps=[]
    steps.append(run("create_venv",[sys.executable,"-m","venv",str(venv)],cwd=out,env=base_env,log=logs/"create_venv.log"))
    py=venv/"bin"/"python"
    pip=venv/"bin"/"pip"
    if not py.exists():
        py=venv/"Scripts"/"python.exe"
        pip=venv/"Scripts"/"pip.exe"
    if not py.exists(): raise RuntimeError("venv Python executable not found after creation")
    steps.append(run("install_wheel_and_test_deps",[str(pip),"install",str(wheel),"pytest","jsonschema","usd-core"],cwd=out,env=base_env,log=logs/"install_wheel.log",timeout=3600))
    probe="import sys, json, importlib.resources as r, oranthra; from pxr import Usd; from jsonschema import Draft202012Validator; print('python='+sys.version.split()[0]); print('package='+str(oranthra.__file__)); print('usd_version='+str(Usd.GetVersion())); names=('spatial_scene_snapshot_v1.schema.json','localization_estimate_v1.schema.json','trajectory_metrics_v1.schema.json'); resources=[r.files('oranthra').joinpath('schemas',n) for n in names]; missing=[n for n,p in zip(names,resources) if not p.is_file()]; assert not missing, missing; [Draft202012Validator.check_schema(json.loads(p.read_text(encoding='utf-8'))) for p in resources]; print('schemas='+','.join(names))"
    steps.append(run("probe_installed_imports",[str(py),"-c",probe],cwd=out,env=base_env,log=logs/"installed_import_probe.log",timeout=60))
    tests=[str(repo/"tests"/"test_spatial_sdk.py"),str(repo/"tests"/"test_trajectory_eval.py"),str(repo/"tests"/"test_openusd_integration.py")]
    empty_config=out/"empty_pytest.ini"
    empty_config.write_text("[pytest]\n",encoding="utf-8")
    steps.append(run("test_installed_wheel",[
        str(py),"-m","pytest","-c",str(empty_config),"-q",*tests
    ],cwd=out,env=base_env,log=logs/"test_installed_wheel.log",timeout=3600))
    import hashlib
    report={"schema_version":"1.0","created_utc":datetime.now(timezone.utc).isoformat(),
            "status":"PASS" if all(s["status"]=="PASS" for s in steps) else "FAIL",
            "evidence_class":"isolated installed-wheel validation",
            "wheel":{"path":str(wheel),"sha256":hashlib.sha256(wheel.read_bytes()).hexdigest()},
            "host":{"platform":platform.platform(),"python":sys.version.split()[0]},
            "steps":steps,"source_tree_tests":False,
            "notes":["The package is imported from the isolated venv with PYTHONPATH removed.",
                     "The selected SDK tests include live OpenUSD integration; installation or import failure is FAIL, not an accepted skip."]}
    (out/"installed_wheel_validation.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({"status":report["status"],"output":str(out/"installed_wheel_validation.json"),"steps":steps},indent=2))
    return 0 if report["status"]=="PASS" else 1


if __name__=="__main__":
    raise SystemExit(main())
