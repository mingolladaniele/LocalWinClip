"""System tray icon and quit menu for LocalWinClip."""

from __future__ import annotations

import logging
import os
import sys
import threading
from typing import Callable, Optional

import pystray
from PIL import Image

from .settings import HOTKEY_MENU

_tray_icon: pystray.Icon | None = None
_tray_lock = threading.Lock()


def request_stop() -> None:
    """Stop the tray icon if it is running."""
    global _tray_icon
    with _tray_lock:
        icon = _tray_icon
    if icon is not None:
        icon.stop()


QuitCallback = Callable[[], None]
ManageSkillsCallback = Callable[[], None]


def _resolve_icon_path() -> str:
    """Return the best path to icon.ico for dev and PyInstaller builds."""
    if getattr(sys, "frozen", False):
        candidates = (
            os.path.join(sys._MEIPASS, "localwinclip", "icon.ico"),
            os.path.join(sys._MEIPASS, "icon.ico"),
        )
    else:
        candidates = (
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.ico"),
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "icon.ico"),
        )

    for path in candidates:
        normalized = os.path.normpath(path)
        if os.path.isfile(normalized):
            return normalized

    return os.path.normpath(candidates[0])


def _open_icon_image() -> Image.Image:
    icon_path = _resolve_icon_path()
    if not os.path.isfile(icon_path):
        raise FileNotFoundError(f"Tray icon not found: {icon_path}")
    return Image.open(icon_path)


def launch_tray(
    on_quit: QuitCallback,
    on_manage_skills: Optional[ManageSkillsCallback] = None,
) -> None:
    """Run the tray icon on a background thread."""

    def _tray_thread() -> None:
        global _tray_icon
        icon = None
        try:
            menu_items = [
                pystray.MenuItem("LocalWinClip (running)", None, enabled=False),
                pystray.MenuItem(f"Hotkey: {HOTKEY_MENU}", None, enabled=False),
            ]

            if on_manage_skills is not None:
                menu_items.append(
                    pystray.MenuItem("Manage custom skills...", on_manage_skills)
                )

            menu_items.append(pystray.MenuItem("Quit", lambda: _shutdown(icon, on_quit)))

            icon = pystray.Icon(
                name="LocalWinClip",
                icon=_open_icon_image(),
                title=f"LocalWinClip - Running ({HOTKEY_MENU})",
                menu=pystray.Menu(*menu_items),
            )

            with _tray_lock:
                _tray_icon = icon

            def on_ready(icon_obj: pystray.Icon) -> None:
                icon_obj.visible = True
                try:
                    icon_obj.notify(
                        "Running in the tray. Select text, then press Ctrl+Alt.",
                        "LocalWinClip",
                    )
                except Exception:
                    pass

            icon.run(setup=on_ready)
        except Exception:
            logging.exception("Failed to start system tray icon")
        finally:
            with _tray_lock:
                if icon is not None and _tray_icon is icon:
                    _tray_icon = None

    threading.Thread(target=_tray_thread, daemon=True).start()


def _shutdown(icon: pystray.Icon, on_quit: QuitCallback) -> None:
    icon.stop()
    on_quit()
