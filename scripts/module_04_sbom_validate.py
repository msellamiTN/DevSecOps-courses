"""Importable shim for the Module 04 SBOM validation utility."""
from pathlib import Path
import importlib.util

_impl_path = Path(__file__).parent / "module-04" / "sbom_validate.py"
_spec = importlib.util.spec_from_file_location("module04_sbom_validate_impl", _impl_path)
if _spec is None or _spec.loader is None:
    raise ImportError(f"Cannot load SBOM validator from {_impl_path}")
_impl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_impl)

validate_cyclonedx = _impl.validate_cyclonedx
validate_spdx = _impl.validate_spdx
validate_hashes = _impl.validate_hashes
main = _impl.main

if __name__ == "__main__":
    raise SystemExit(main())
