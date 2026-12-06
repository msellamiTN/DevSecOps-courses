"""Importable shim for the Module 04 release promotion gate."""
from pathlib import Path
import runpy

_namespace = runpy.run_path(str(Path(__file__).resolve().parent / "module-04" / "release_promotion.py"))
evaluate_promotion = _namespace["evaluate_promotion"]
