"""Reproducible RT-JEPA–WSM synthetic spatial benchmark trainer.

This trains only the synthetic feature-level reference model. It is not NIRA
training, V-JEPA training, a human study, or evidence of physical sensor quality.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import time

import torch
from torch.optim import AdamW

from oranthra.rt_jepa_wsm.model import RTJEPAWSM, RTJEPAWSMConfig
from oranthra.rt_jepa_wsm.diagnostics import latent_geometry_report
from synthetic_spatial import (
    EpisodeSplit, audit_disjoint_splits, make_synthetic_spatial_batch,
)


def _git_commit() -> str:
    try:
        return subprocess.check_output(["git","rev-parse","HEAD"],text=True,stderr=subprocess.DEVNULL).strip()
    except Exception:
        return os.environ.get("GIT_COMMIT","unknown")


def _hash(path: Path) -> str:
    digest=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1<<20),b""):
            digest.update(block)
    return digest.hexdigest()


def _loss(model, batch, *, train: bool, optimizer=None):
    inputs=batch.agent_inputs()
    result=model.training_loss(**inputs)
    if train:
        if optimizer is None:
            raise ValueError("optimizer required in training mode")
        optimizer.zero_grad(set_to_none=True)
        result.total_loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(),max_norm=1.0)
        optimizer.step()
        model.update_target_encoders()
    return {
        "total_loss":float(result.total_loss.detach().cpu()),
        "latent_loss":float(result.latent_loss.detach().cpu()),
        "joint_nll":float(result.joint_nll.detach().cpu()),
        "scale_nll":float(result.scale_nll.detach().cpu()),
        "prediction_count":int(result.prediction_count),
        "valid_target_count":int(result.valid_target_count),
    }


def _representation_report(model, batch) -> dict[str, object]:
    with torch.no_grad():
        fused, observed = model.fuse_modalities(
            batch.modalities,
            batch.valid_masks,
            batch.quality_features,
            batch.time_features,
            target=False,
        )
        return latent_geometry_report(fused, observed)


def run(args) -> dict[str,object]:
    if args.epochs<1 or args.episodes<8 or args.horizon<args.max_horizons or args.max_horizons<1:
        raise ValueError("epochs>=1, episodes>=8 and horizon>=max_horizons>=1 are required")
    random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)
    device=torch.device("cuda" if args.device=="auto" and torch.cuda.is_available()
                        else "cpu" if args.device=="auto" else args.device)
    if device.type=="cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but unavailable")
    train_episodes=args.episodes
    valid_episodes=max(8,args.episodes//4)
    test_episodes=max(8,args.episodes//4)
    train_data=make_synthetic_spatial_batch(
        episodes=train_episodes,horizon=args.horizon,seed=args.seed+101,
        max_horizons=args.max_horizons,regime_change=False,
    )
    valid_data=make_synthetic_spatial_batch(
        episodes=valid_episodes,horizon=args.horizon,seed=args.seed+202,
        max_horizons=args.max_horizons,regime_change=False,
    )
    test_data=make_synthetic_spatial_batch(
        episodes=test_episodes,horizon=args.horizon,seed=args.seed+303,
        max_horizons=args.max_horizons,mass_range=(1.7,2.3),
        damping_range=(0.60,0.74),regime_change=True,
    )
    splits=(
        EpisodeSplit("train",train_data.episode_ids,train_data.world_config_ids),
        EpisodeSplit("validation",valid_data.episode_ids,valid_data.world_config_ids),
        EpisodeSplit("test",test_data.episode_ids,test_data.world_config_ids),
    )
    audit_disjoint_splits(splits)
    train_data,valid_data,test_data=(x.to(device) for x in (train_data,valid_data,test_data))
    dims={"vision":4,"gaze":2,"imu":2,"gesture":2,"optical":2}
    config=RTJEPAWSMConfig(
        modality_dims=dims,action_dim=2,quality_dim=4,time_feature_dim=2,
        latent_dim=args.latent_dim,memory_dim=args.memory_dim,width=args.width,
        max_horizons=args.max_horizons,observation_classes=4,
        successor_state_classes=4,ema_tau=0.02,
    )
    model=RTJEPAWSM(config).to(device)
    optimizer=AdamW(
        [p for p in model.parameters() if p.requires_grad],
        lr=args.learning_rate,weight_decay=1e-4,
    )
    best_valid=float("inf")
    best_state=None
    history=[]
    for epoch in range(args.epochs):
        model.train()
        train_metrics=_loss(model,train_data,train=True,optimizer=optimizer)
        model.eval()
        with torch.no_grad():
            valid_metrics=_loss(model,valid_data,train=False)
        row={
            "epoch":epoch+1,
            "train":train_metrics,
            "validation":valid_metrics,
            "train_representation_geometry":_representation_report(model,train_data),
            "validation_representation_geometry":_representation_report(model,valid_data),
        }
        history.append(row)
        if valid_metrics["total_loss"]<best_valid:
            best_valid=valid_metrics["total_loss"]
            best_state={k:v.detach().cpu().clone() for k,v in model.state_dict().items()}
    if best_state is None:
        raise RuntimeError("training produced no checkpoint")
    model.load_state_dict(best_state)
    model.eval()
    with torch.no_grad():
        test_metrics=_loss(model,test_data,train=False)
        test_representation_geometry=_representation_report(model,test_data)

    output=Path(args.output_dir)
    output.mkdir(parents=True,exist_ok=True)
    weights_path=output/"rt_jepa_wsm_synthetic_reference.pt"
    torch.save({
        "state_dict":model.state_dict(),
        "model_contract":model.model_contract,
        "config":config.__dict__,
        "evidence_class":"SYNTHETIC_MODEL_ONLY",
    },weights_path)
    run_manifest={
        "run_id":f"rt-jepa-wsm-{int(time.time())}-{args.seed}",
        "model_id":"oranthra.rt_jepa_wsm.multimodal_reference",
        "model_version":"0.1.0",
        "source_commit":_git_commit(),
        "evidence_class":"SYNTHETIC_MODEL_ONLY",
        "claim_boundary":"synthetic feature-level benchmark only; not BCI, V-JEPA, human or hardware validation",
        "device":str(device),
        "python_version":platform.python_version(),
        "torch_version":torch.__version__,
        "seed":args.seed,
        "config":model.model_contract,
        "dataset":train_data.metadata,
        "split_counts":{
            "train":len(train_data.episode_ids),
            "validation":len(valid_data.episode_ids),
            "test":len(test_data.episode_ids),
        },
        "split_episode_ids":{
            "train":list(train_data.episode_ids),
            "validation":list(valid_data.episode_ids),
            "test":list(test_data.episode_ids),
        },
        "split_audit":"PASS",
        "history":history,
        "test_metrics":test_metrics,
        "test_representation_geometry":test_representation_geometry,
        "weights_file":weights_path.name,
        "weights_sha256":_hash(weights_path),
        "raw_participant_data_included":False,
        "created_unix_time":time.time(),
    }
    manifest_path=output/"run_manifest.json"
    manifest_path.write_text(json.dumps(run_manifest,indent=2,sort_keys=True),encoding="utf-8")
    return {
        "output_dir":str(output),
        "weights_sha256":run_manifest["weights_sha256"],
        "best_validation_total_loss":best_valid,
        "test_metrics":test_metrics,
        "test_representation_geometry":test_representation_geometry,
        "manifest":str(manifest_path),
        "device":str(device),
    }


def main() -> None:
    parser=argparse.ArgumentParser()
    parser.add_argument("--epochs",type=int,default=12)
    parser.add_argument("--episodes",type=int,default=128)
    parser.add_argument("--horizon",type=int,default=16)
    parser.add_argument("--max-horizons",type=int,default=4)
    parser.add_argument("--latent-dim",type=int,default=48)
    parser.add_argument("--memory-dim",type=int,default=64)
    parser.add_argument("--width",type=int,default=96)
    parser.add_argument("--learning-rate",type=float,default=2e-3)
    parser.add_argument("--seed",type=int,default=101)
    parser.add_argument("--device",choices=("auto","cpu","cuda"),default="auto")
    parser.add_argument("--output-dir",default="artifacts/rt_jepa_wsm")
    args=parser.parse_args()
    print(json.dumps(run(args),indent=2,sort_keys=True))


if __name__=="__main__":
    main()
