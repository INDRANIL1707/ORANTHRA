"""Standalone train/validation/test split auditor for episode-level datasets."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from synthetic_spatial import EpisodeSplit, audit_disjoint_splits


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("manifest",type=Path)
    args=parser.parse_args()
    data=json.loads(args.manifest.read_text(encoding="utf-8"))
    splits=tuple(
        EpisodeSplit(name,tuple(value["episode_ids"]),tuple(value["world_config_ids"]))
        for name,value in data["splits"].items()
    )
    audit_disjoint_splits(splits)
    print(json.dumps({"status":"PASS","splits":[x.split_name for x in splits]},indent=2))


if __name__=="__main__":
    main()
