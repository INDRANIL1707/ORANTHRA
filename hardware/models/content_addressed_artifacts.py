"""Root-confined, literal-byte artifact verifier."""
from __future__ import annotations
import hashlib,re
from pathlib import Path
from collections.abc import Mapping
SHA=re.compile(r"^[a-fA-F0-9]{64}$")
VERSION="0.6.4"
def _within(p:Path,r:Path)->bool:
    try:p.relative_to(r);return True
    except ValueError:return False
def verify_artifact_manifest(root_dir,manifest):
    if not isinstance(manifest,Mapping):raise ValueError("manifest must be an object")
    if manifest.get("schema_version")!=VERSION:raise ValueError(f"schema_version must be {VERSION}")
    rows=manifest.get("artifacts")
    if not isinstance(rows,list) or not rows:raise ValueError("artifacts must be a non-empty array")
    root=Path(root_dir).resolve(strict=True);seen=set();out=[]
    for i,row in enumerate(rows):
        if not isinstance(row,Mapping):raise ValueError(f"artifacts[{i}] must be an object")
        aid,rel,expected=row.get("artifact_id"),row.get("relative_path"),row.get("sha256")
        if not isinstance(aid,str) or not aid.strip():raise ValueError(f"artifacts[{i}].artifact_id must be non-empty")
        if aid in seen:raise ValueError(f"duplicate artifact_id: {aid}")
        seen.add(aid)
        if not isinstance(rel,str) or not rel.strip():raise ValueError(f"{aid}.relative_path must be non-empty")
        relative=Path(rel)
        if relative.is_absolute() or ".." in relative.parts:
            out.append({"artifact_id":aid,"status":"PATH_REJECTED","detail":"absolute or parent-traversal path"});continue
        if not isinstance(expected,str) or not SHA.fullmatch(expected):
            out.append({"artifact_id":aid,"status":"EXPECTED_HASH_INVALID","detail":"invalid SHA-256"});continue
        candidate=(root/relative).resolve(strict=False)
        if not _within(candidate,root):
            out.append({"artifact_id":aid,"status":"PATH_REJECTED","detail":"resolved path escapes root, including symlink"});continue
        if not candidate.is_file():
            out.append({"artifact_id":aid,"status":"MISSING","detail":"not a regular file"});continue
        digest=hashlib.sha256(candidate.read_bytes()).hexdigest();size=candidate.stat().st_size;expected_size=row.get("size_bytes")
        if expected_size is not None and (isinstance(expected_size,bool) or not isinstance(expected_size,int) or expected_size<0 or expected_size!=size):
            out.append({"artifact_id":aid,"status":"SIZE_MISMATCH","actual_sha256":digest,"actual_size_bytes":size,"expected_size_bytes":expected_size});continue
        out.append({"artifact_id":aid,"status":"VERIFIED" if digest.lower()==expected.lower() else "HASH_MISMATCH","relative_path":relative.as_posix(),"expected_sha256":expected.lower(),"actual_sha256":digest,"actual_size_bytes":size})
    classes={str(x.get("artifact_id")):x.get("evidence_class") for x in rows if isinstance(x,Mapping)}
    for x in out:x["evidence_class"]=classes.get(str(x.get("artifact_id")))
    good=sum(x["status"]=="VERIFIED" for x in out)
    return {"schema_version":VERSION,"manifest_id":manifest.get("manifest_id"),"root_directory":str(root),"status":"ALL_VERIFIED" if good==len(out) else "INTEGRITY_INCOMPLETE","artifact_count":len(out),"verified_count":good,"failed_count":len(out)-good,"results":out,"scientific_or_safety_validity_established":False,"claims":["SHA-256 proves byte identity against the manifest only.","Verified files are not necessarily authentic, calibrated, scientifically valid or accepted.","Only local paths under root are inspected; remote URIs are not fetched."]}
