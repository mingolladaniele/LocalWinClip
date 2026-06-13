"""Startup helpers for packaged installs."""

from __future__ import annotations

import os
import tkinter as tk
from tkinter import messagebox

from .settings import APP_ROOT, HOTKEY_MENU

_FIRST_RUN_MARKER = os.path.join(APP_ROOT, ".welcome_shown")


def show_startup_notice(root: tk.Misc) -> None:
    """Show a one-time dialog so users know the app is running in the tray."""
    if os.path.isfile(_FIRST_RUN_MARKER):
        return

    messagebox.showinfo(
        "LocalWinClip is running",
        (
            "LocalWinClip is now active in the background.\n\n"
            "Look for its icon in the system tray near the clock. "
            "If you do not see it, click the ^ arrow to show hidden icons.\n\n"
            f"Select text anywhere, then press {HOTKEY_MENU} to open the skill menu.\n\n"
            "Right-click the tray icon to manage custom skills or quit."
        ),
        parent=root,
    )

    os.makedirs(APP_ROOT, exist_ok=True)
    with open(_FIRST_RUN_MARKER, "w", encoding="utf-8") as handle:
        handle.write("1\n")
