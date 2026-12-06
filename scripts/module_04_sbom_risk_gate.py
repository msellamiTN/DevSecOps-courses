"""Importable shim for the Module 04 SBOM risk gate."""
from pathlib import Path
import runpy

_namespace = runpy.run_path(str(Path(__file__).resolve().parent / "module-04" / "sbom_risk_gate.py"))
evaluate = _namespace["evaluate"]
apply_vex_decisions = _namespace["apply_vex_decisions"]
apply_authenticated_vex_decision = _namespace["apply_authenticated_vex_decision"]
