"""Importable shim for the Module 04 Kubernetes promotion reconciler."""
from pathlib import Path
import runpy

_namespace = runpy.run_path(
    str(Path(__file__).resolve().parent / "module-04" / "promotion_controller.py")
)
PromotionReconciler = _namespace["PromotionReconciler"]
ResourceVersionConflict = _namespace["ResourceVersionConflict"]
canonical_request = _namespace["canonical_request"]
request_sha256 = _namespace["request_sha256"]
validate_request = _namespace["validate_request"]
