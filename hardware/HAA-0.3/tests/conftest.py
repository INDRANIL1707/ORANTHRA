"""Shared test import path for HAA-0.3 local reference models."""
from pathlib import Path
import sys

MODEL_DIR = Path(__file__).parents[1] / "models"
if str(MODEL_DIR) not in sys.path:
    sys.path.insert(0, str(MODEL_DIR))
