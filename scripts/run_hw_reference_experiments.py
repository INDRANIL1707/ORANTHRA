"""T0 link budget and T1 synthetic queue sensitivity; no physical timing is measured."""
from __future__ import annotations
import csv, random, math
from pathlib import Path
from hardware.models.bandwidth import canonical_demo_budgets, required_capacity
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"artifacts"/"reference_experiments"; OUT.mkdir(parents=True,exist_ok=True)
def write_link():
    rows=[]
    for b in canonical_demo_budgets():
        r=b.to_record(); r["required_at_70pct_Mbps"]=required_capacity(b.estimated_wire_bps,.7)/1e6; rows.append(r)
    with (OUT/"link_budget.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    return rows
def one_queue(rate,mean_ms,capacity,n=20000,seed=42):
    rng=random.Random(seed+rate*17+round(mean_ms*1000)*3+capacity)
    now=0.0; queue=[]; lat=[]; drops=0; hi=0
    # single FIFO service stage: jitter/service distributions are synthetic.
    for i in range(n):
        now += rng.expovariate(rate)*1000.0
        service=max(.01,rng.lognormvariate(math.log(mean_ms),.25))
        if len(queue)>=capacity:
            drops+=1
        else: queue.append((now,service))
        hi=max(hi,len(queue))
        if queue:
            arrive,svc=queue.pop(0); finish=max(arrive,now)+svc
            lat.append(finish-arrive); now=max(now,finish)
    lat.sort()
    def q(p):return lat[min(len(lat)-1,int((len(lat)-1)*p))] if lat else float("nan")
    return {"arrival_rate_hz":rate,"mean_service_ms":mean_ms,"queue_capacity_events":capacity,"events":n,"drops":drops,"queue_high_water":hi,"p50_latency_ms":q(.5),"p95_latency_ms":q(.95),"p99_latency_ms":q(.99),"evidence_tier":"T1 synthetic"}
def main():
    links=write_link()
    qrows=[one_queue(r,s,c,seed=20261220) for r in (500,800,1000,1200,1500) for s in (.4,.7,.9) for c in (8,32,128)]
    with (OUT/"queue_sensitivity.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=qrows[0].keys());w.writeheader();w.writerows(qrows)
    with (OUT/"RUN_SUMMARY.md").open("w") as f:
        f.write("# Reference experiment summary\n\nT0 ideal bandwidth arithmetic and T1 synthetic single-server queue sweep. Not physical hardware data.\n\n")
        f.write("## Link budget\n\n| Scenario | Payload Mbps | Capacity at 70% Mbps |\n|---|---:|---:|\n")
        for r in links:f.write(f"| {r['name']} | {r['payload_Mbps']:.3f} | {r['required_at_70pct_Mbps']:.3f} |\n")
        f.write("\n## Model limits\n\nSynthetic one-server queue, seeded assumptions; omits OS scheduling, PHY, DMA, GPU batching, analog sensor behavior and display scanout.\n")
    print(f"Wrote {len(links)} link rows and {len(qrows)} synthetic queue scenarios under {OUT}")
if __name__=="__main__":main()
