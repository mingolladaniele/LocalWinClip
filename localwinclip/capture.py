"""Clipboard-safe capture of the current text selection."""

import time
from typing import Optional

import keyboard
import pyperclip

CLIPBOARD_PLACEHOLDER = "__LOCALWINCLIP_COPY_PENDING__"
MODIFIER_KEYS = (
    "alt",
    "left alt",
    "right alt",
    "ctrl",
    "left ctrl",
    "right ctrl",
)
POLL_INTERVAL = 0.05


def _trace(message: str) -> None:
    print(f"[LocalWinClip][capture] {message}")


def _clear_trigger_modifiers() -> None:
    """Release hotkey modifiers so Ctrl+C reaches the focused application."""
    for key_name in MODIFIER_KEYS:
        try:
            keyboard.release(key_name)
        except Exception:
            pass


def _restore_clipboard(prior_clipboard: Optional[str]) -> None:
    if prior_clipboard is None:
        return
    try:
        pyperclip.copy(prior_clipboard)
    except Exception:
        pass


def grab_selection(wait_ms: int = 500) -> Optional[str]:
    """Copy the current selection via Ctrl+C and restore the prior clipboard.

    Args:
        wait_ms: Maximum time to poll for clipboard content after Ctrl+C.

    Returns:
        Stripped selection text, or ``None`` when nothing was captured.
    """
    prior_clipboard: Optional[str] = None
    clipboard_changed = False
    try:
        try:
            prior_clipboard = pyperclip.paste()
        except Exception:
            pass

        try:
            pyperclip.copy(CLIPBOARD_PLACEHOLDER)
            clipboard_changed = True
        except Exception:
            pass

        _clear_trigger_modifiers()
        time.sleep(POLL_INTERVAL)
        keyboard.send("ctrl+c")
        _trace(f"Sent Ctrl+C after releasing modifiers; waiting up to {wait_ms}ms.")

        expires_at = time.monotonic() + (wait_ms / 1000.0)
        try:
            captured = pyperclip.paste()
            while captured == CLIPBOARD_PLACEHOLDER and time.monotonic() < expires_at:
                time.sleep(POLL_INTERVAL)
                captured = pyperclip.paste()
        except Exception:
            captured = ""

        if captured == CLIPBOARD_PLACEHOLDER:
            _trace("Clipboard did not change after Ctrl+C; no selection captured.")
            return None

        trimmed = captured.strip()
        _trace(f"Captured selection length: {len(trimmed)} characters.")
        return trimmed or None
    finally:
        if clipboard_changed:
            _restore_clipboard(prior_clipboard)


def read_clipboard_text() -> Optional[str]:
    """Return stripped clipboard text, or ``None`` when empty or unreadable."""
    try:
        text = pyperclip.paste()
    except Exception:
        return None
    trimmed = text.strip()
    if not trimmed or trimmed == CLIPBOARD_PLACEHOLDER:
        return None
    return trimmed


def grab_text_for_skill(wait_ms: int = 500) -> Optional[str]:
    """Capture selected text, or fall back to clipboard when selection is empty."""
    clipboard_before = read_clipboard_text()
    text = grab_selection(wait_ms=wait_ms)
    if text:
        return text
    if clipboard_before:
        _trace("No selection; using clipboard text.")
    return clipboard_before
