# Compatibility import shim for test discovery and direct execution.
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).with_name("module-03") / "finding_gate.py"), run_name="__main__")
