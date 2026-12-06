"""Import shim for PostgreSQL promotion gateway."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

_name = "module_04_postgres_gateway_impl"
_path = Path(__file__).parent / "module-04" / "postgres_gateway.py"
_spec = spec_from_file_location(_name, _path)
if _spec is None or _spec.loader is None:
    raise ImportError("MODULE_04_POSTGRES_GATEWAY_SOURCE_NOT_FOUND")
_module = module_from_spec(_spec)
sys.modules[_name] = _module
_spec.loader.exec_module(_module)
PostgresPromotionGateway = _module.PostgresPromotionGateway
