# flet_core.py
"""
Compatibility shim for older code that imports from `flet_core`.

Newer Flet versions expose controls via `flet` package directly.
This file lets old imports like `from flet_core import ListView` keep working.
"""

from flet import *  # noqa: F401,F403
