"""Importable shim for the Module 04 VEX approval registry."""
from pathlib import Path
import runpy

_namespace = runpy.run_path(str(Path(__file__).resolve().parent / "module-04" / "vex_approval_registry.py"))
ApprovalRegistry = _namespace["ApprovalRegistry"]
create_audit_checkpoint = _namespace["create_audit_checkpoint"]
verify_audit_checkpoint = _namespace["verify_audit_checkpoint"]
