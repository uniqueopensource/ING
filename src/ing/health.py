"""Local runtime checks; no network, directory scans or modification."""
from __future__ import annotations

import importlib.util
import os
import platform
from pathlib import Path
import sys

def health(root: str | Path | None = None) -> dict:
    selected = Path(root) if root is not None else Path.cwd()
    try:
        exists = selected.is_dir()
        readable = exists and os.access(selected, os.R_OK)
    except (OSError, ValueError):
        exists = readable = False
    return {
        "runtime": platform.python_version(),
        "platform": platform.system(),
        "architecture": platform.machine(),
        "python_supported": sys.version_info >= (3, 10),
        "desktop_module_available": importlib.util.find_spec("tkinter") is not None,
        "workspace_is_directory": exists,
        "workspace_readable": readable,
        "note": "Local checks only. Desktop display and storage capabilities require host testing."
    }
