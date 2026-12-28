"""Portable resolver for the AnariCharge operator workspace."""
from pathlib import Path
import os


WORKSPACE_ENV = "ANARI_WEBSITE_WORKSPACE"


def resolve_workspace(environ=None):
    """Resolve the workspace from an absolute override or this Ops checkout.

    The default is derived from this helper's location, never a developer-specific
    home directory. Operators with a separate mono-workspace can set
    ANARI_WEBSITE_WORKSPACE to its absolute path.
    """
    environ = os.environ if environ is None else environ
    configured = (environ.get(WORKSPACE_ENV) or "").strip()
    if configured:
        candidate = Path(configured).expanduser()
        if not candidate.is_absolute():
            raise ValueError(
                f"{WORKSPACE_ENV} must be an absolute path; received {configured!r}"
            )
        return candidate.resolve(strict=False)
    return Path(__file__).resolve().parents[1]
