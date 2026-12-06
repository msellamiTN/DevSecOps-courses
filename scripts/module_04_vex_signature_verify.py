"""Importable shim for the Module 04 VEX signature verifier."""
from pathlib import Path
import runpy

_namespace = runpy.run_path(str(Path(__file__).resolve().parent / "module-04" / "vex_signature_verify.py"))
verify_approval = _namespace["verify_approval"]
verify_cosign = _namespace["verify_cosign"]
validate_payload = _namespace["validate_payload"]
