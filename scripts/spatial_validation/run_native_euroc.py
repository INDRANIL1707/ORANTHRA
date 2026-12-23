#!/usr/bin/env python3
"""Run ORB-SLAM3 and VINS-Fusion stereo-inertial pipelines on extracted EuRoC MAV data.

This is a native experiment runner for the pinned ROS container. It builds no
software itself; use build_native_engines.sh first. Outputs retain timestamps,
raw trajectories, config hashes, log files and explicit engine statuses.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, Optional, Sequence

from run_native_kitti import ensure_ros_master, run_logged, sha256_file


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def numeric_rows(path: Path, expected_fields: int) -> list[list[float]]:
    rows=[]
    for line_no,line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
        if not line.strip(): continue
        try: values=[float(value) for value in line.split()]
        except ValueError as exc: raise ValueError("{}:{} contains non-numeric pose field".format(path,line_no)) from exc
        if len(values)!=expected_fields:
            raise ValueError("{}:{} expected {} fields, got {}".format(path,line_no,expected_fields,len(values)))
        if not all(value==value and abs(value)!=float("inf") for value in values):
            raise ValueError("{}:{} contains a non-finite pose field".format(path,line_no))
        rows.append(values)
    return rows


def timestamped_pose_rows(path: Path, *, timestamp_unit: str) -> list[list[float]]:
    """Read TUM-like pose rows and normalize timestamps to integer nanoseconds.

    ORB-SLAM3 EuRoC exports timestamps in seconds (its example divides dataset
    nanoseconds by 1e9 before calling TrackStereo/TrackMonocular). The VINS
    recorder writes timestamp_ns as an integer. Keep both paths explicit.
    """
    if timestamp_unit not in ("seconds", "nanoseconds"):
        raise ValueError("timestamp_unit must be 'seconds' or 'nanoseconds'")
    parsed=[]
    for line_no,line in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
        if not line.strip(): continue
        fields=line.split()
        if len(fields)!=8: raise ValueError("{}:{} expected 8 timestamped pose fields".format(path,line_no))
        try:
            raw_stamp=Decimal(fields[0])
            if not raw_stamp.is_finite() or raw_stamp < 0:
                raise ValueError("timestamp must be finite and non-negative")
            stamp=(int((raw_stamp*Decimal("1000000000")).quantize(Decimal("1"),rounding=ROUND_HALF_UP))
                   if timestamp_unit=="seconds"
                   else int(raw_stamp.quantize(Decimal("1"),rounding=ROUND_HALF_UP)))
            values=[float(value) for value in fields[1:8]]
        except Exception as exc: raise ValueError("{}:{} contains invalid pose data".format(path,line_no)) from exc
        if not all(value==value and abs(value)!=float("inf") for value in values):
            raise ValueError("{}:{} contains non-finite pose data".format(path,line_no))
        parsed.append([stamp]+values)
    for index in range(1,len(parsed)):
        if parsed[index][0]<=parsed[index-1][0]:
            raise ValueError("{} timestamps must be strictly increasing".format(path))
    return parsed


def pose_timestamp_match(rows: Sequence[Sequence[float]], camera_times_ns: Sequence[int], tolerance_ns: int) -> Dict[str, Any]:
    errors=[]
    i=0
    previous=-1
    for row in rows:
        timestamp=int(round(row[0]))
        if timestamp<=previous:
            raise ValueError("pose timestamps must be strictly increasing")
        previous=timestamp
        while i<len(camera_times_ns) and camera_times_ns[i] < timestamp-tolerance_ns:
            i+=1
        candidates=[idx for idx in (i,i+1) if idx<len(camera_times_ns) and abs(camera_times_ns[idx]-timestamp)<=tolerance_ns]
        if not candidates:
            errors.append(None)
            continue
        best=min(candidates,key=lambda idx:(abs(camera_times_ns[idx]-timestamp),camera_times_ns[idx]))
        errors.append(abs(camera_times_ns[best]-timestamp))
        i=best+1
    found=[error for error in errors if error is not None]
    return {
        "timestamp_tolerance_ns":tolerance_ns,
        "matched_pose_count":len(found),
        "unmatched_pose_count":len(errors)-len(found),
        "max_timestamp_error_ns":max(found) if found else None,
        "status":"PASS" if len(rows)>=3 and len(found)==len(rows) else "FAIL_TIMESTAMP_MATCH",
    }


def wait_for_topic(topic: str, node_fragment: str, env: Dict[str,str], log_dir: Path, timeout_s: int=90) -> bool:
    log=log_dir/("topic-"+topic.strip("/").replace("/","_")+".log")
    started=time.monotonic()
    last=""
    while time.monotonic()-started<timeout_s:
        command="source /opt/ros/noetic/setup.bash && rostopic info "+shlex.quote(topic)
        try:
            p=subprocess.run(["bash","-lc",command],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=8,check=False)
            last=p.stdout
            if p.returncode==0 and node_fragment in p.stdout and "Subscribers:" in p.stdout:
                log.write_text(p.stdout,encoding="utf-8")
                return True
        except Exception as exc:
            last=repr(exc)
        time.sleep(1)
    log.write_text(last,encoding="utf-8")
    return False


def terminate_process(proc: Optional[subprocess.Popen], *, interrupt: bool=True) -> int:
    if proc is None: return 0
    if proc.poll() is not None: return int(proc.returncode or 0)
    try:
        proc.send_signal(signal.SIGINT if interrupt else signal.SIGTERM)
        return int(proc.wait(timeout=25))
    except subprocess.TimeoutExpired:
        proc.kill()
        return int(proc.wait(timeout=10))
    except Exception:
        try: proc.kill()
        except Exception: pass
        return 125


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sequence-root",type=Path,required=True,help="Extracted EuRoC sequence root such as MH_01_easy")
    parser.add_argument("--orb-timestamps",type=Path,required=True,help="Pinned ORB-SLAM3 EuRoC timestamp file, e.g. EuRoC_TimeStamps/MH01.txt")
    parser.add_argument("--output",type=Path,default=Path("/results/native_euroc"))
    parser.add_argument("--engines",choices=("both","orb","vins"),default="both")
    parser.add_argument("--playback-rate",type=float,default=0.5,help="ROS bag playback rate; timestamps remain original EuRoC values")
    parser.add_argument("--timestamp-tolerance-ns",type=int,default=5_000_000)
    parser.add_argument("--drain-seconds",type=float,default=5.0)
    parser.add_argument("--timeout-seconds",type=int,default=21600)
    args=parser.parse_args()

    if args.playback_rate<=0: raise ValueError("playback-rate must be positive")
    seq=args.sequence_root.resolve()
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    for name in ("logs","input","orb","vins"): (out/name).mkdir(exist_ok=True)
    started=utc_now()
    build_manifest_path=Path("/opt/oranthra-native/native_build_manifest.json")
    if not build_manifest_path.is_file(): raise FileNotFoundError("native build manifest missing; build native engines first")
    build_manifest=json.loads(build_manifest_path.read_text(encoding="utf-8"))
    shutil_copy=__import__("shutil").copy2
    shutil_copy(build_manifest_path,out/"native_build_manifest.json")

    dataset_report=out/"euroc_integrity.json"
    validate=run_logged(
        "euroc_dataset_integrity",
        [sys.executable,"/opt/oranthra/scripts/verify_euroc_dataset.py",
         "--sequence-root",str(seq),"--output",str(dataset_report)],
        cwd=out,log_path=out/"logs"/"euroc_dataset_integrity.log",env=os.environ.copy(),timeout=900)
    if validate["exit_code"]!=0:
        report={"schema_version":"1.0","status":"FAIL_DATASET_VALIDATION","created_utc":started,"validation":validate}
        (out/"euroc_run_manifest.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n",encoding="utf-8")
        return 2
    integrity=json.loads(dataset_report.read_text(encoding="utf-8"))
    if integrity.get("status")!="PASS": return 2

    cam0_csv=seq/"mav0"/"cam0"/"data.csv"
    ground_truth_csv=seq/"mav0"/"state_groundtruth_estimate0"/"data.csv"
    shutil_copy(ground_truth_csv,out/"input"/"groundtruth.csv")
    shutil_copy(cam0_csv,out/"input"/"cam0_data.csv")
    camera_times=[]
    import csv
    with cam0_csv.open("r",encoding="utf-8",newline="") as stream:
        for row in csv.reader(stream):
            if not row or not row[0].strip() or row[0].lstrip().startswith("#"): continue
            camera_times.append(int(row[0]))
    copied_times=out/"input"/"cam0_timestamps_ns.txt"
    copied_times.write_text("\n".join(str(t) for t in camera_times)+"\n",encoding="utf-8")
    dataset_id="EuRoC-{}-{}".format(seq.name,integrity["ground_truth_csv_sha256"][:16])

    native_root=Path(os.environ.get("ORANTHRA_NATIVE_ROOT","/opt/oranthra-native"))
    orb_root=native_root/"src"/"ORB_SLAM3"
    vins_root=native_root/"src"/"VINS-Fusion"
    catkin_ws=Path(os.environ.get("CATKIN_WS","/opt/catkin_ws"))
    env=os.environ.copy()
    env.setdefault("ROS_MASTER_URI","http://127.0.0.1:11311")
    env.setdefault("ROS_IP","127.0.0.1")
    results: Dict[str,Any]={}
    overall="PASS"
    roscore_proc=None
    vins_proc=None
    recorder_proc=None
    config_temp=None
    try:
        if args.engines in ("both","orb"):
            binary=Path(build_manifest["build"]["orb_euroc_binary"])
            vocab=orb_root/"Vocabulary"/"ORBvoc.txt"
            settings=orb_root/"Examples"/"Stereo-Inertial"/"EuRoC.yaml"
            stamp_path=args.orb_timestamps.resolve()
            if not binary.is_file() or not vocab.is_file() or not settings.is_file() or not stamp_path.is_file():
                raise FileNotFoundError("ORB stereo-inertial binary, vocabulary, settings or timestamp file missing")
            orb_out=out/"orb"
            prefix="oranthra_euroc"
            run=run_logged(
                "orb_slam3_stereo_inertial_euroc",
                [str(binary),str(vocab),str(settings),str(seq),str(stamp_path),prefix],
                cwd=orb_out,log_path=out/"logs"/"orb_slam3_stereo_inertial.log",
                env=env,timeout=args.timeout_seconds)
            trajectory=orb_out/("f_"+prefix+".txt")
            run["trajectory_path"]=str(trajectory.relative_to(out))
            run["settings_path"]=str(settings)
            run["settings_sha256"]=sha256_file(settings)
            run["timestamp_file_path"]=str(stamp_path)
            run["timestamp_file_sha256"]=sha256_file(stamp_path)
            if run["exit_code"]==0 and trajectory.is_file():
                rows=timestamped_pose_rows(trajectory,timestamp_unit="seconds")
                timestamps_match=pose_timestamp_match(rows,camera_times,args.timestamp_tolerance_ns)
                run.update(timestamps_match)
                run["trajectory_rows"]=len(rows)
                run["trajectory_sha256"]=sha256_file(trajectory)
                run["trajectory_format"]="euroc_timestamp_ns_xyz_qxyzw"
                run["tracking_coverage"]=len(rows)/float(len(camera_times))
                run["status"]="PASS" if timestamps_match["status"]=="PASS" else timestamps_match["status"]
            else:
                run["status"]="FAIL_NO_TRAJECTORY" if run["exit_code"]==0 else "FAIL"
            results["orb_slam3"]=run
            if run["status"]!="PASS": overall="FAIL"

        if args.engines in ("both","vins"):
            roscore_proc=ensure_ros_master(env,out)
            bag=out/"input"/(seq.name+".bag")
            conversion_manifest=out/"input"/"rosbag_conversion_manifest.json"
            conversion=run_logged(
                "euroc_to_rosbag",
                [sys.executable,"/opt/oranthra/scripts/euroc_to_rosbag.py",
                 "--sequence-root",str(seq),"--output",str(bag),"--manifest-output",str(conversion_manifest)],
                cwd=out,log_path=out/"logs"/"euroc_to_rosbag.log",env=env,timeout=args.timeout_seconds)
            if conversion["exit_code"]!=0 or not bag.is_file():
                results["vins_fusion"]={"status":"FAIL_BAG_CONVERSION","conversion":conversion}
                overall="FAIL"
            else:
                conversion_result=json.loads(conversion_manifest.read_text(encoding="utf-8"))
                if conversion_result.get("status")!="PASS":
                    results["vins_fusion"]={"status":"FAIL_BAG_CONVERSION","conversion_manifest":conversion_result}
                    overall="FAIL"
                else:
                    vins_out=out/"vins"
                    settings=vins_root/"config"/"euroc"/"euroc_stereo_imu_config.yaml"
                    if not settings.is_file() or not Path(build_manifest["build"]["vins_binary"]).is_file() or not Path(build_manifest["build"]["vins_node_binary"]).is_file():
                        raise FileNotFoundError("VINS-Fusion KITTI binary, ROS vins_node or EuRoC config missing")
                    original=settings.read_text(encoding="utf-8")
                    if not re.search(r"(?m)^\s*output_path\s*:",original):
                        raise ValueError("VINS EuRoC config has no output_path field")
                    config_temp=settings.parent/("oranthra_euroc_validation_"+str(os.getpid())+".yaml")
                    effective=re.sub(r"(?m)^\s*output_path\s*:.*$","output_path: "+str(vins_out)+"/",original,count=1)
                    config_temp.write_text(effective,encoding="utf-8")
                    shutil_copy(config_temp,out/"input"/"vins_euroc_settings_effective.yaml")
                    config_sha=sha256_file(config_temp)
                    recorder=out/"vins"/"trajectory_tum_ns.txt"
                    recorder_status=out/"vins"/"recorder_status.json"
                    node_log=(out/"logs"/"vins_node.log").open("w",encoding="utf-8")
                    recorder_log=(out/"logs"/"vins_odometry_recorder.log").open("w",encoding="utf-8")
                    vins_node_binary=Path(build_manifest["build"]["vins_node_binary"])
                    vins_command="source /opt/ros/noetic/setup.bash && source "+shlex.quote(str(catkin_ws/"devel"/"setup.bash"))+" && exec "+shlex.quote(str(vins_node_binary))+" "+shlex.quote(str(config_temp))
                    record_command="source /opt/ros/noetic/setup.bash && exec python3 /opt/oranthra/scripts/record_vins_odometry.py --topic /vins_estimator/odometry --output "+shlex.quote(str(recorder))+" --status-output "+shlex.quote(str(recorder_status))
                    vins_proc=subprocess.Popen(["bash","-lc",vins_command],cwd=str(catkin_ws),env=env,stdout=node_log,stderr=subprocess.STDOUT)
                    time.sleep(3)
                    recorder_proc=subprocess.Popen(["bash","-lc",record_command],cwd=str(catkin_ws),env=env,stdout=recorder_log,stderr=subprocess.STDOUT)
                    time.sleep(3)
                    if vins_proc.poll() is not None or recorder_proc.poll() is not None:
                        raise RuntimeError("VINS node or trajectory recorder exited before bag playback; see logs")
                    if not wait_for_topic("/cam0/image_raw","vins_estimator",env,out/"logs",timeout_s=90):
                        raise RuntimeError("VINS did not subscribe to /cam0/image_raw")
                    if not wait_for_topic("/vins_estimator/odometry","oranthra_vins_trajectory_recorder",env,out/"logs",timeout_s=90):
                        raise RuntimeError("trajectory recorder did not subscribe to VINS odometry")
                    play=run_logged(
                        "rosbag_play_euroc",
                        ["bash","-lc","source /opt/ros/noetic/setup.bash && exec rosbag play --rate "+str(args.playback_rate)+" "+shlex.quote(str(bag))],
                        cwd=out,log_path=out/"logs"/"rosbag_play_euroc.log",env=env,timeout=args.timeout_seconds)
                    time.sleep(args.drain_seconds)
                    recorder_rc=terminate_process(recorder_proc,interrupt=True)
                    recorder_proc=None
                    vins_rc=terminate_process(vins_proc,interrupt=True)
                    vins_proc=None
                    node_log.close()
                    recorder_log.close()
                    if config_temp.exists(): config_temp.unlink()
                    if not recorder_status.is_file() or not recorder.is_file():
                        results["vins_fusion"]={"status":"FAIL_NO_ODOMETRY","bag_play":play,"recorder_exit_code":recorder_rc,"vins_exit_code":vins_rc}
                        overall="FAIL"
                    else:
                        capture=json.loads(recorder_status.read_text(encoding="utf-8"))
                        captured_rows=timestamped_pose_rows(recorder,timestamp_unit="nanoseconds")
                        stamps_match=pose_timestamp_match(captured_rows,camera_times,args.timestamp_tolerance_ns)
                        status="PASS" if play["exit_code"]==0 and recorder_rc in (0,-2) and vins_rc in (0,-2) and capture.get("status")=="PASS" and stamps_match["status"]=="PASS" else "FAIL"
                        results["vins_fusion"]={
                            "status":status,
                            "trajectory_path":str(recorder.relative_to(out)),
                            "trajectory_sha256":sha256_file(recorder),
                            "trajectory_format":"euroc_timestamp_ns_xyz_qxyzw",
                            "trajectory_rows":len(captured_rows),
                            "settings_path":str(settings),
                            "settings_sha256":config_sha,
                            "settings_effective_path":"input/vins_euroc_settings_effective.yaml",
                            "recorder_status":capture,
                            "timestamp_match":stamps_match,
                            "bag_play":play,
                            "bag_conversion_manifest":conversion_result,
                            "vins_process_exit_code":vins_rc,
                            "recorder_process_exit_code":recorder_rc,
                            "tracking_coverage":len(captured_rows)/float(len(camera_times)),
                        }
                        if status!="PASS": overall="FAIL"
    except Exception as exc:
        overall="FAIL_EXCEPTION"
        results["runner_exception"]=repr(exc)
    finally:
        terminate_process(recorder_proc,interrupt=True)
        terminate_process(vins_proc,interrupt=True)
        if roscore_proc is not None and roscore_proc.poll() is None:
            roscore_proc.terminate()
            try: roscore_proc.wait(timeout=10)
            except subprocess.TimeoutExpired: roscore_proc.kill()
        if config_temp is not None and config_temp.exists():
            try: config_temp.unlink()
            except OSError: pass
    report={
        "schema_version":"1.0",
        "status":overall,
        "created_utc":started,
        "ended_utc":utc_now(),
        "evidence_class":"native stereo-inertial EuRoC sequence execution",
        "source_revisions":build_manifest.get("source_revisions",{}),
        "native_build_manifest_sha256":sha256_file(build_manifest_path),
        "dataset_integrity":integrity,
        "dataset_id":dataset_id,
        "dataset_sequence":seq.name,
        "orb_timestamp_file":str(args.orb_timestamps.resolve()),
        "orb_timestamp_tolerance_ns":args.timestamp_tolerance_ns,
        "vins_rosbag_path":str((out/"input"/(seq.name+".bag")).relative_to(out)),
        "engines":results,
        "limitations":[
            "A native run is not itself a metric result; use evaluate_native_euroc.py only if this manifest is PASS.",
            "EuRoC metrics use the inertial/body pose convention; verify the topic's child_frame_id and source code before publishing results.",
            "This is an offline dataset experiment, not a live hardware synchronization or product safety result."
        ]
    }
    (out/"euroc_run_manifest.json").write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({"status":overall,"output":str(out/"euroc_run_manifest.json"),"engines":results},indent=2,sort_keys=True))
    return 0 if overall=="PASS" else 3


if __name__=="__main__":
    raise SystemExit(main())
