"""Opt-in clipboard integration for Passagen (stdlib only, graceful).

Security notes:
- Clipboard use is always opt-in via an explicit flag; nothing is copied
  unless the user asks for it.
- The secret is handed to the clipboard tool through stdin only — never as
  a command-line argument (which would be visible in the process list) and
  never written to any file.
- If no clipboard tool is available (or the call fails), set_clipboard
  returns False and the caller can inform the user; generation still works.
- Known limitation: on Termux, ``termux-clipboard-set`` can exit 0 with no
  output when the Termux:API companion app is missing or the clipboard
  permission is not granted (its broadcast path cannot detect a missing
  receiver), so a copy may be reported as successful without happening.
  ``wl-copy``/``xclip``/``xsel`` instead fail loudly (nonzero exit) when no
  Wayland/X11 session is running, which is detected here.
"""

from __future__ import annotations

import shutil
import subprocess

# Preferred order: Termux first, then the common X11/Wayland/macOS tools.
TOOL_CHAIN: tuple[tuple[str, ...], ...] = (
    ("termux-clipboard-set",),                # Termux (termux-api package)
    ("wl-copy",),                             # Wayland (wl-clipboard)
    ("xclip", "-selection", "clipboard"),     # X11
    ("xsel", "--clipboard", "--input"),       # X11
    ("pbcopy",),                              # macOS
)


def available_tool() -> list[str] | None:
    """Return the first clipboard command found on PATH (resolved path), or None."""
    for cmd in TOOL_CHAIN:
        path = shutil.which(cmd[0])
        if path:
            return [path, *cmd[1:]]
    return None


def set_clipboard(text: str) -> bool:
    """Copy *text* to the system clipboard. Returns True on success.

    Never raises: missing tools, permission errors and timeouts all
    degrade to False so callers can report gracefully.
    """
    cmd = available_tool()
    if cmd is None or not text:
        return False
    try:
        subprocess.run(
            cmd,
            input=text.encode("utf-8"),
            check=True,
            timeout=10,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except (OSError, subprocess.SubprocessError):
        return False