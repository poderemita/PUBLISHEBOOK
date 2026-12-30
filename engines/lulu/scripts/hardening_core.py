"""Compatibility bridge to the common PUBLISHEBOOK implementation."""
from pathlib import Path as _Path
from runpy import run_path as _run
_impl = _Path(__file__).resolve().parents[3] / "shared" / _Path(__file__).name
_ns = _run(str(_impl), init_globals={"PROFILE_SCRIPT": __file__}, run_name=__name__)
globals().update({k:v for k,v in _ns.items() if not k.startswith("__")})
