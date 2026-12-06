"""Importable shim for the Module 04 durable fencing store."""
from pathlib import Path
import runpy

_namespace = runpy.run_path(
    str(Path(__file__).resolve().parent / "module-04" / "fencing_store.py")
)
FencingStore = _namespace["FencingStore"]
