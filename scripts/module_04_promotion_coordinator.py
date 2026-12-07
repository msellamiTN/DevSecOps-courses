"""Importable shim for the Module 04 fenced promotion coordinator."""
from pathlib import Path
import runpy

_namespace = runpy.run_path(
    str(Path(__file__).resolve().parent / "module-04" / "promotion_coordinator.py")
)
PromotionCoordinator = _namespace["PromotionCoordinator"]
