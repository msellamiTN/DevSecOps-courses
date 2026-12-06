"""Import shim for PostgreSQL-fenced deployment effect receiver."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

_name = "module_04_postgres_effect_receiver_impl"
_path = Path(__file__).parent / "module-04" / "postgres_effect_receiver.py"
_spec = spec_from_file_location(_name, _path)
if _spec is None or _spec.loader is None:
    raise ImportError("MODULE_04_POSTGRES_EFFECT_RECEIVER_SOURCE_NOT_FOUND")
_module = module_from_spec(_spec)
sys.modules[_name] = _module
_spec.loader.exec_module(_module)
PostgresEffectReceiver = _module.PostgresEffectReceiver
StalePromotionEffect = _module.StalePromotionEffect
