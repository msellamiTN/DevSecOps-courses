"""Importable shim for the Module 04 promotion runtime."""
from pathlib import Path
import runpy

_namespace = runpy.run_path(
    str(Path(__file__).resolve().parent / "module-04" / "promotion_runtime.py")
)
PromotionControllerRuntime = _namespace["PromotionControllerRuntime"]
LeadershipLost = _namespace["LeadershipLost"]
