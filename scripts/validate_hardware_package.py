"""Lightweight syntax/schema/notebook-structure validator."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
errors=[]
for folder in (ROOT/"hardware"/"schemas",ROOT/"sim"/"contracts"):
    if folder.exists():
        for p in folder.glob("*.json"):
            try:json.loads(p.read_text(encoding="utf-8"))
            except Exception as e:errors.append(f"{p}: {e}")
for folder in (ROOT/"hardware",ROOT/"sim"):
    if folder.exists():
        for p in folder.rglob("*.py"):
            try:compile(p.read_text(encoding="utf-8"),str(p),"exec")
            except Exception as e:errors.append(f"{p}: {e}")
for p in (ROOT/"notebooks"/"hardware").glob("*.ipynb"):
    try:
        j=json.loads(p.read_text(encoding="utf-8"))
        if j.get("nbformat")!=4 or not isinstance(j.get("cells"),list):raise ValueError("invalid notebook")
    except Exception as e:errors.append(f"{p}: {e}")
if errors:
    print("\n".join(errors));raise SystemExit(1)
print("hardware schemas, Python syntax and notebook structures passed")
