#!/usr/bin/env python3
"""Convert an extracted EuRoC MAV sequence to a timestamp-faithful ROS1 bag.

Run only inside the pinned ROS container. Camera images and IMU measurements
are read from the original CSV/files and written with original nanosecond stamps.
This is a format conversion, not a VIO run or an accuracy result.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import heapq
import json
import math
from pathlib import Path
import platform
import sys
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, Iterator, List, Tuple


def sha256_file(path: Path) -> str:
    digest=hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024),b""):
            digest.update(block)
    return digest.hexdigest()


def rows(path: Path, min_fields: int) -> List[List[str]]:
    result=[]
    with path.open("r",encoding="utf-8",newline="") as stream:
        for line_no,row in enumerate(csv.reader(stream),1):
            if not row or not any(item.strip() for item in row): continue
            if row[0].lstrip().startswith("#"): continue
            if len(row)<min_fields: raise ValueError("{}:{} expected at least {} fields".format(path,line_no,min_fields))
            result.append([item.strip() for item in row])
    if not result: raise ValueError("no data rows in {}".format(path))
    stamps=[]
    for line_no,row in enumerate(result,1):
        try: stamp=int(row[0])
        except ValueError as exc: raise ValueError("{} data row {} timestamp is not integer nanoseconds".format(path,line_no)) from exc
        if stamps and stamp<=stamps[-1]: raise ValueError("{} timestamps must be strictly increasing".format(path))
        if stamp<0: raise ValueError("{} has a negative timestamp".format(path))
        stamps.append(stamp)
    return result


def resolve_image(folder: Path,name: str) -> Path:
    exact=folder/name
    if exact.is_file(): return exact
    if not Path(name).suffix:
        candidate=folder/(name+".png")
        if candidate.is_file(): return candidate
    return exact


def stamp_from_ns(rospy: Any, value: int) -> Any:
    seconds,nanoseconds=divmod(value,1_000_000_000)
    return rospy.Time(seconds,nanoseconds)


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sequence-root",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--manifest-output",type=Path,required=True)
    parser.add_argument("--stereo-tolerance-ns",type=int,default=3_000_000)
    args=parser.parse_args()

    try:
        import cv2
        import rosbag
        import rospy
        from cv_bridge import CvBridge
        from sensor_msgs.msg import Image, Imu
    except Exception as exc:
        raise RuntimeError("must run inside the ORANTHRA ROS Noetic container with cv_bridge and sensor_msgs: {!r}".format(exc))

    seq=args.sequence_root.resolve()
    mav=seq/"mav0"
    cam0_csv=mav/"cam0"/"data.csv"
    cam1_csv=mav/"cam1"/"data.csv"
    imu_csv=mav/"imu0"/"data.csv"
    cam0_folder=mav/"cam0"/"data"
    cam1_folder=mav/"cam1"/"data"
    for path in (cam0_csv,cam1_csv,imu_csv,cam0_folder,cam1_folder):
        if not path.exists(): raise FileNotFoundError("missing EuRoC input: "+str(path))
    cam0=rows(cam0_csv,2)
    cam1=rows(cam1_csv,2)
    imu=rows(imu_csv,7)
    cam0_times=[int(row[0]) for row in cam0]
    cam1_times=[int(row[0]) for row in cam1]
    imu_times=[int(row[0]) for row in imu]
    if len(cam0)!=len(cam1): raise ValueError("stereo camera row counts differ")
    max_skew=max((min(abs(stamp-other) for other in cam1_times) for stamp in cam0_times),default=0)
    if max_skew>args.stereo_tolerance_ns:
        raise ValueError("stereo timestamp skew {}ns exceeds {}ns".format(max_skew,args.stereo_tolerance_ns))

    bridge=CvBridge()
    def image_events(camera_name: str, entries: List[List[str]], folder: Path, topic: str, order: int) -> Iterator[Tuple[int,int,str,Any]]:
        for entry in entries:
            timestamp=int(entry[0])
            path=resolve_image(folder,entry[1])
            if not path.is_file(): raise FileNotFoundError("image named in data.csv is missing: "+str(path))
            image=cv2.imread(str(path),cv2.IMREAD_GRAYSCALE)
            if image is None: raise ValueError("OpenCV could not decode image: "+str(path))
            message=bridge.cv2_to_imgmsg(image,encoding="mono8")
            message.header.stamp=stamp_from_ns(rospy,timestamp)
            message.header.frame_id=camera_name
            yield timestamp,order,topic,message

    def imu_events() -> Iterator[Tuple[int,int,str,Any]]:
        for entry in imu:
            timestamp=int(entry[0])
            try: values=[float(value) for value in entry[1:7]]
            except ValueError as exc: raise ValueError("IMU row contains non-numeric reading") from exc
            if not all(math.isfinite(value) for value in values): raise ValueError("IMU reading is non-finite")
            message=Imu()
            message.header.stamp=stamp_from_ns(rospy,timestamp)
            message.header.frame_id="imu0"
            message.orientation_covariance[0]=-1.0
            message.angular_velocity.x,message.angular_velocity.y,message.angular_velocity.z=values[0:3]
            message.linear_acceleration.x,message.linear_acceleration.y,message.linear_acceleration.z=values[3:6]
            yield timestamp,2,"/imu0",message

    output=args.output.resolve()
    output.parent.mkdir(parents=True,exist_ok=True)
    streams=(
        image_events("cam0",cam0,cam0_folder,"/cam0/image_raw",0),
        image_events("cam1",cam1,cam1_folder,"/cam1/image_raw",1),
        imu_events(),
    )
    written={"cam0":0,"cam1":0,"imu":0}
    with rosbag.Bag(str(output),"w") as bag:
        for timestamp,order,topic,message in heapq.merge(*streams,key=lambda item:(item[0],item[1])):
            bag.write(topic,message,t=stamp_from_ns(rospy,timestamp))
            written["cam0" if topic=="/cam0/image_raw" else "cam1" if topic=="/cam1/image_raw" else "imu"]+=1

    image_listing=[]
    for label,entries,folder in (("cam0",cam0,cam0_folder),("cam1",cam1,cam1_folder)):
        for entry in entries:
            path=resolve_image(folder,entry[1])
            image_listing.append("{}:{}:{}".format(label,path.name,path.stat().st_size))
    image_listing_sha=hashlib.sha256(("\n".join(image_listing)+"\n").encode("utf-8")).hexdigest()
    manifest={
        "schema_version":"1.0",
        "status":"PASS" if written=={"cam0":len(cam0),"cam1":len(cam1),"imu":len(imu)} else "FAIL",
        "evidence_class":"EuRoC raw-to-ROS-bag conversion; not a VIO run",
        "created_utc":datetime.now(timezone.utc).isoformat(),
        "sequence_root":str(seq),
        "sequence_name":seq.name,
        "source_revisions":{"vins_fusion":"be55a937a57436548ddfb1bd324bc1e9a9e828e0","orb_slam3":"4452a3c4ab75b1cde34e5505a36ec3f9edcdc4c4"},
        "topics":{"cam0":"/cam0/image_raw","cam1":"/cam1/image_raw","imu":"/imu0"},
        "source_csv_sha256":{"cam0":sha256_file(cam0_csv),"cam1":sha256_file(cam1_csv),"imu":sha256_file(imu_csv)},
        "image_listing_sha256":image_listing_sha,
        "image_content_individually_hashed":False,
        "source_frame_counts":{"cam0":len(cam0),"cam1":len(cam1),"imu":len(imu)},
        "messages_written":written,
        "stereo_tolerance_ns":args.stereo_tolerance_ns,
        "max_stereo_timestamp_skew_ns":max_skew,
        "bag_path":str(output),
        "bag_sha256":sha256_file(output),
        "bag_size_bytes":output.stat().st_size,
        "notes":["Original EuRoC timestamps are preserved as ROS message and bag times.","Images are serialized as mono8; IMU covariance is unspecified.","This conversion does not prove VINS subscriptions, runtime or trajectory accuracy."]
    }
    args.manifest_output.parent.mkdir(parents=True,exist_ok=True)
    args.manifest_output.write_text(json.dumps(manifest,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
    print(json.dumps({"status":manifest["status"],"bag_path":str(output),"bag_sha256":manifest["bag_sha256"],"messages":written},indent=2))
    return 0 if manifest["status"]=="PASS" else 2


if __name__=="__main__":
    raise SystemExit(main())
