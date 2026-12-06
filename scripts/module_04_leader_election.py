"""Import shim for the hyphenated Module 04 source directory."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

_path = Path(__file__).parent / "module-04" / "leader_election.py"
_spec = spec_from_file_location("module_04_leader_election_impl", _path)
_module = module_from_spec(_spec)
assert _spec and _spec.loader
_spec.loader.exec_module(_module)

KubernetesLeaseCoordinator = _module.KubernetesLeaseCoordinator
LeaseLeadership = _module.LeaseLeadership
