"""Deterministic, bounded scenario design for OIS/world-model robustness."""
from __future__ import annotations
from dataclasses import asdict,dataclass
import hashlib,json

@dataclass(frozen=True)
class Scenario:
    scenario_id:str
    modality:str
    perturbation:str
    magnitude:float
    unit:str
    domain:str
    seed:int
    evidence_class:str="SYNTHETIC_TEST_SPECIFICATION"

def build_manifest(seed:int=1707)->list[dict]:
    cases=[
      ("eye_camera","illumination_scale",.25,"fraction","image"),
      ("eye_camera","partial_occlusion",.20,"fraction_of_roi","image"),
      ("eye_camera","frame_dropout",.05,"fraction","temporal"),
      ("gaze","calibration_translation",.5,"mm","geometry"),
      ("gaze","calibration_rotation",.5,"deg","geometry"),
      ("imu","timestamp_jitter",500.0,"us","timing"),
      ("imu","sample_dropout",.02,"fraction","temporal"),
      ("rgb_camera","exposure_shift",2.0,"ms","timing"),
      ("rgb_camera","motion_blur",3.0,"pixels","image"),
      ("sensorium","clock_offset",1.0,"ms","timing"),
      ("sensorium","out_of_order_events",3.0,"events","ordering"),
      ("world_model","scene_texture_shift",.15,"normalized","domain_shift")]
    return [asdict(Scenario(f"OIS-RB-{i:03d}",m,p,v,u,d,seed+i))
            for i,(m,p,v,u,d) in enumerate(cases,start=1)]

def canonical_hash(rows:list[dict])->str:
    payload=json.dumps(rows,sort_keys=True,separators=(",",":"),allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()

if __name__=="__main__":
    rows=build_manifest()
    print(json.dumps({"scenario_count":len(rows),"sha256":canonical_hash(rows),"scenarios":rows},indent=2))
