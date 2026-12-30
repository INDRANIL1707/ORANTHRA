"""Optional Isaac Lab trace seam. Importable without Isaac Lab; engine API integration is task-specific."""
from __future__ import annotations
import json, time
from pathlib import Path
class IsaacLabTraceAdapter:
    def __init__(self, output_path, run_id, source_id="isaaclab", device_id="world"):
        self.path=Path(output_path); self.path.parent.mkdir(parents=True,exist_ok=True)
        self.run_id=run_id; self.source_id=source_id; self.device_id=device_id; self.sequence=0
        self.host_start_ns=time.monotonic_ns()
    def record_step(self, sim_time_s:float, payload:dict, time_uncertainty_ns:int=0):
        if sim_time_s < 0: raise ValueError("sim_time_s must be non-negative")
        self.sequence += 1
        row={"schema_version":"oranthra.observation.v0.2","run_id":self.run_id,"source_id":self.source_id,
             "device_id":self.device_id,"sequence":self.sequence,"clock_domain":"isaac_sim_seconds",
             "event_time_ns":round(sim_time_s*1_000_000_000),"arrival_time_ns":time.monotonic_ns()-self.host_start_ns,
             "time_uncertainty_ns":time_uncertainty_ns,"calibration_version":"simulation-config",
             "quality":1.0,"status":"simulated","payload":payload}
        with self.path.open("a",encoding="utf-8") as f: f.write(json.dumps(row,sort_keys=True,separators=(",",":"))+"\n")
        return row
# Call record_step from an exact-version task's documented post-physics-step hook.
# The adapter does not instantiate a stage/task or assert deterministic behavior by itself.
