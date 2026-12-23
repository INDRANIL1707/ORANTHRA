from __future__ import annotations
import hashlib
import pytest
from hardware.models.content_addressed_artifacts import verify_artifact_manifest

def mf(path,payload,aid="ART-ONE",size=None):
 row={"artifact_id":aid,"relative_path":path,"sha256":hashlib.sha256(payload).hexdigest(),"media_type":"application/octet-stream","evidence_class":"SYNTHETIC"}
 if size is not None:row["size_bytes"]=size
 return {"schema_version":"0.6.4","manifest_id":"OR-ART-TEST","root_ref":".","artifacts":[row]}
def test_literal_bytes_verify_but_not_truth(tmp_path):
 b=b"fixture bytes\x00";(tmp_path/"data.bin").write_bytes(b);r=verify_artifact_manifest(tmp_path,mf("data.bin",b,size=len(b)))
 assert r["status"]=="ALL_VERIFIED" and r["scientific_or_safety_validity_established"] is False
def test_tamper_detected(tmp_path):
 p=tmp_path/"f";p.write_bytes(b"orig");m=mf("f",b"orig");p.write_bytes(b"tamper")
 assert verify_artifact_manifest(tmp_path,m)["results"][0]["status"]=="HASH_MISMATCH"
def test_missing_file(tmp_path):assert verify_artifact_manifest(tmp_path,mf("missing",b"x"))["results"][0]["status"]=="MISSING"
@pytest.mark.parametrize("rel",["../escape","/etc/passwd","a/../../escape"])
def test_traversal_rejected(tmp_path,rel):assert verify_artifact_manifest(tmp_path,mf(rel,b"x"))["results"][0]["status"]=="PATH_REJECTED"
def test_symlink_escape(tmp_path):
 outside=tmp_path.parent/"o-fixture";outside.write_text("outside");link=tmp_path/"link"
 try:link.symlink_to(outside)
 except (OSError,NotImplementedError):pytest.skip("symlink unsupported")
 assert verify_artifact_manifest(tmp_path,mf("link",b"outside"))["results"][0]["status"]=="PATH_REJECTED"
def test_size_mismatch(tmp_path):
 (tmp_path/"x").write_bytes(b"abc")
 assert verify_artifact_manifest(tmp_path,mf("x",b"abc",size=4))["results"][0]["status"]=="SIZE_MISMATCH"
def test_duplicate_ids(tmp_path):
 m=mf("x",b"x");m["artifacts"].append(dict(m["artifacts"][0]))
 with pytest.raises(ValueError,match="duplicate artifact_id"):verify_artifact_manifest(tmp_path,m)
def test_version_and_bad_hash(tmp_path):
 m=mf("x",b"x");m["schema_version"]="0.6.3"
 with pytest.raises(ValueError,match="schema_version"):verify_artifact_manifest(tmp_path,m)
 m=mf("x",b"x");m["artifacts"][0]["sha256"]="bad"
 assert verify_artifact_manifest(tmp_path,m)["results"][0]["status"]=="EXPECTED_HASH_INVALID"
