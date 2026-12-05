"""Importable shim for Module 04 release evidence policy."""
from pathlib import Path
import importlib.util

_impl_path = Path(__file__).parent / "module-04" / "release_policy.py"
_spec = importlib.util.spec_from_file_location("module04_release_policy_impl", _impl_path)
if _spec is None or _spec.loader is None:
    raise ImportError(f"Cannot load release policy from {_impl_path}")
_impl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_impl)

evaluate = _impl.evaluate
main = _impl.main

if __name__ == "__main__":
    raise SystemExit(main())
