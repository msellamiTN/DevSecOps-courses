"""Importable shim for the Module 04 Kubernetes API adapter."""
from pathlib import Path
import runpy

_namespace = runpy.run_path(
    str(Path(__file__).resolve().parent / "module-04" / "kubernetes_adapter.py")
)
KubernetesPromotionClient = _namespace["KubernetesPromotionClient"]
