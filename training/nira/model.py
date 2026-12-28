"""Training-workbench import path for the canonical ORANTHRA NIRA model."""
from oranthra.nira.model import (
    NIRAConfig,
    NIRAOutput,
    NIRAWindowModel,
    compute_nira_loss,
)

__all__ = ["NIRAConfig", "NIRAOutput", "NIRAWindowModel", "compute_nira_loss"]
