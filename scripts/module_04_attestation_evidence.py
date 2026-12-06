"""Importable shim for Module 04 attestation evidence parser."""
from pathlib import Path
import importlib.util

_impl_path = Path(__file__).parent / "module-04" / "attestation_evidence.py"
_spec = importlib.util.spec_from_file_location("module04_attestation_evidence_impl", _impl_path)
if _spec is None or _spec.loader is None:
    raise ImportError(f"Cannot load attestation evidence parser from {_impl_path}")
_impl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_impl)

extract = _impl.extract
main = _impl.main

if __name__ == "__main__":
    raise SystemExit(main())
