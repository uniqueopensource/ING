"""ING — explicit requirement dependencies and validated artifact reuse."""
__version__ = "0.1.2"
from .engine import capture, check_plan, plan, verify_snapshot
from .model import IngError, validate

__all__ = ["capture", "check_plan", "plan", "verify_snapshot", "validate", "IngError", "__version__"]
