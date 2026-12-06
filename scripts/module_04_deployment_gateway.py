"""Importable shim for the hyphenated Module 04 deployment gateway source."""
from pathlib import Path
import runpy

_namespace = runpy.run_path(
    str(Path(__file__).resolve().parent / "module-04" / "deployment_gateway.py")
)
DeploymentGateway = _namespace["DeploymentGateway"]
