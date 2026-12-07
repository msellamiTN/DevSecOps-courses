"""Importable alias — Python cannot import from hyphenated `scripts/module-00/`.

Canonical implementation lives in `../module-00/threat_model_gate.py` (the path
labs invoke on the command line). This shim loads it by file path so tests can
`from scripts.module_00.threat_model_gate import validate_model` without keeping
a second copy that could drift.
"""

import importlib.util
from pathlib import Path

_impl = Path(__file__).resolve().parent.parent / "module-00" / "threat_model_gate.py"
_spec = importlib.util.spec_from_file_location("threat_model_gate", _impl)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

validate_model = _mod.validate_model
main = _mod.main
