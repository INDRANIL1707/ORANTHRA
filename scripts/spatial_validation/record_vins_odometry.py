#!/usr/bin/env python3
"""Record VINS-Fusion Odometry messages as timestamped xyz/qxyzw rows."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import platform
import sys
import threading
from datetime import datetime, timezone
from typing import Any


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topic",default="/vins_estimator/odometry")
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--status-output",type=Path,required=True)
    args=parser.parse_args()
    try:
        import rospy
        from nav_msgs.msg import Odometry
    except Exception as exc:
        raise RuntimeError("run inside ROS Noetic with rospy and nav_msgs: {!r}".format(exc))

    output=args.output.resolve()
    output.parent.mkdir(parents=True,exist_ok=True)
    status_path=args.status_output.resolve()
    status_path.parent.mkdir(parents=True,exist_ok=True)
    lock=threading.Lock()
    state={"count":0,"out_of_order_or_duplicate":0,"invalid":0,"first_timestamp_ns":None,"last_timestamp_ns":None,"header_frame_id":None,"child_frame_id":None}
    stream=output.open("w",encoding="utf-8")
    def callback(message: Any) -> None:
        timestamp_ns=int(message.header.stamp.secs)*1_000_000_000+int(message.header.stamp.nsecs)
        position=message.pose.pose.position
        orientation=message.pose.pose.orientation
        values=(position.x,position.y,position.z,orientation.x,orientation.y,orientation.z,orientation.w)
        import math
        if not all(math.isfinite(float(value)) for value in values):
            with lock: state["invalid"]+=1
            return
        norm=math.sqrt(sum(float(value)**2 for value in values[3:7]))
        if abs(norm-1.0)>1e-3:
            with lock: state["invalid"]+=1
            return
        with lock:
            if state["last_timestamp_ns"] is not None and timestamp_ns<=state["last_timestamp_ns"]:
                state["out_of_order_or_duplicate"]+=1
                return
            stream.write("{} {:.9f} {:.9f} {:.9f} {:.9f} {:.9f} {:.9f} {:.9f}\n".format(
                timestamp_ns,position.x,position.y,position.z,
                orientation.x,orientation.y,orientation.z,orientation.w))
            state["count"]+=1
            state["header_frame_id"]=message.header.frame_id
            state["child_frame_id"]=message.child_frame_id
            if state["first_timestamp_ns"] is None: state["first_timestamp_ns"]=timestamp_ns
            state["last_timestamp_ns"]=timestamp_ns
            if state["count"] % 100 == 0: stream.flush()

    def shutdown() -> None:
        with lock:
            stream.flush()
            stream.close()
            status={
                "schema_version":"1.0",
                "status":"PASS" if state["count"]>=3 and state["invalid"]==0 and state["out_of_order_or_duplicate"]==0 else "FAIL",
                "evidence_class":"raw VINS-Fusion odometry capture",
                "created_utc":datetime.now(timezone.utc).isoformat(),
                "host":{"platform":platform.platform(),"python":sys.version.split()[0]},
                "topic":args.topic,
                "pose_count":state["count"],
                "invalid_pose_count":state["invalid"],
                "out_of_order_or_duplicate_timestamp_count":state["out_of_order_or_duplicate"],
                "first_timestamp_ns":state["first_timestamp_ns"],
                "last_timestamp_ns":state["last_timestamp_ns"],
                "header_frame_id":state["header_frame_id"],
                "child_frame_id":state["child_frame_id"],
                "trajectory_path":str(output),
                "trajectory_sha256":hashlib.sha256(output.read_bytes()).hexdigest() if output.is_file() else None,
            }
            status_path.write_text(json.dumps(status,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
            print(json.dumps(status,indent=2,sort_keys=True))

    rospy.init_node("oranthra_vins_trajectory_recorder",anonymous=True,disable_signals=False)
    subscriber=rospy.Subscriber(args.topic,Odometry,callback,queue_size=1000,tcp_nodelay=True)
    rospy.on_shutdown(shutdown)
    rospy.loginfo("ORANTHRA recording VINS odometry from %s to %s",args.topic,str(output))
    try:
        rospy.spin()
    finally:
        if not stream.closed: shutdown()
    final_status=json.loads(status_path.read_text(encoding="utf-8")) if status_path.is_file() else {"status":"MISSING"}
    return 0 if final_status.get("status")=="PASS" else 2


if __name__=="__main__":
    raise SystemExit(main())
