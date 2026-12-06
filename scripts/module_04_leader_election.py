"""Import shim for the hyphenated Module 04 source directory."""
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

_name = "module_04_leader_election_impl"
_path = Path(__file__).parent / "module-04" / "leader_election.py"
_spec = spec_from_file_location(_name, _path)
if _spec is None or _spec.loader is None:
    raise ImportError("MODULE_04_LEADER_ELECTION_SOURCE_NOT_FOUND")
_module = module_from_spec(_spec)
sys.modules[_name] = _module
_spec.loader.exec_module(_module)

KubernetesLeaseCoordinator = _module.KubernetesLeaseCoordinator
LeaseLeadership = _module.LeaseLeadership
