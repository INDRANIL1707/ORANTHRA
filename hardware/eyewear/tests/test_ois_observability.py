from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"models"))
import numpy as np
import pytest
from ois_observability import local_observability

def test_redundant_measurements_are_rank_deficient():
    r=local_observability([[1,1],[2,2]],[.1,.1])
    assert r["rank"]==1 and not r["locally_full_column_rank"] and np.isinf(r["condition_number"])

def test_independent_cue_restores_rank():
    r=local_observability([[1,1],[1,-.8]],[.1,.1])
    assert r["rank"]==2 and r["locally_full_column_rank"]
    assert np.all(np.linalg.eigvalsh(r["covariance_lower_bound"])>=0)

def test_noise_weighting_changes_information():
    a=local_observability([[1,0],[0,1]],[1,1]); b=local_observability([[1,0],[0,1]],[1,2])
    assert b["covariance_lower_bound"][1,1]>a["covariance_lower_bound"][1,1]

def test_bad_input_rejected():
    with pytest.raises(ValueError): local_observability([[1,2]],[0])
    with pytest.raises(ValueError): local_observability([[1,np.nan]],[1])
