"""Persisted default settings for Passagen (stdlib only, JSON).

The config file stores *generator options only* — never generated
secrets. It lives under the XDG config directory (``$HOME/.config``) and
can be overridden with ``PASSAGEN_CONFIG`` or ``--config``.
"""

from __future__ import annotations

import json
import os

ENV_VAR = "PASSAGEN_CONFIG"
FILENAME = "config.json"


def config_path(explicit: str | None = None) -> str:
    """Resolve the config file location (never created by this function)."""
    if explicit:
        return os.path.abspath(explicit)
    env = os.environ.get(ENV_VAR)
    if env:
        return os.path.abspath(env)
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config"
    )
    return os.path.join(base, "passagen", FILENAME)


def load_config(path: str | None = None) -> dict:
    """Load saved settings. Missing or corrupt files yield an empty dict."""
    try:
        with open(config_path(path), encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_config(settings: dict, path: str | None = None) -> str:
    """Atomically write *settings* to the config file with 0600 perms.

    Only JSON-serialisable scalar values are kept. Returns the path written.
    """
    clean = {
        k: v
        for k, v in settings.items()
        if isinstance(v, (str, int, float, bool)) or v is None
    }
    target = config_path(path)
    parent = os.path.dirname(target)
    os.makedirs(parent, exist_ok=True)
    tmp = target + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(clean, fh, indent=2, sort_keys=True)
        fh.write("\n")
    # Tighten permissions *before* the atomic rename so the file is never
    # briefly readable at the process umask.
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, target)
    return target