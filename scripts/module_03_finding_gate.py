# Importable module for the Module 03 finding gate.
from pathlib import Path
import importlib.util

_path = Path(__file__).parent / "module-03" / "finding_gate.py"
_spec = importlib.util.spec_from_file_location("module03_finding_gate_impl", _path)
if _spec is None or _spec.loader is None:
    raise ImportError(f"Cannot load finding gate implementation from {_path}")
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
normalize = _module.normalize
evaluate = _module.evaluate
main = _module.main

if __name__ == "__main__":
    raise SystemExit(main())
