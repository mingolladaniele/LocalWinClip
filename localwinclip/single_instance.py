"""Ensure only one LocalWinClip process runs at a time."""

from __future__ import annotations

import ctypes
import sys

_MUTEX_NAME = "LocalWinClip.SingleInstance.Mutex"
_ERROR_ALREADY_EXISTS = 183


def acquire_single_instance() -> bool:
    """Return True when this process becomes the sole running instance."""
    if sys.platform != "win32":
        return True

    kernel32 = ctypes.windll.kernel32
    kernel32.CreateMutexW(None, False, _MUTEX_NAME)
    return kernel32.GetLastError() != _ERROR_ALREADY_EXISTS
