"""Application-wide constants and paths for LocalWinClip."""

import os
import sys

_FROZEN = getattr(sys, "frozen", False)

if _FROZEN:
    APP_ROOT = os.path.join(
        os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
        "LocalWinClip",
    )
else:
    APP_ROOT = os.path.dirname(os.path.abspath(__file__))

os.makedirs(APP_ROOT, exist_ok=True)

HOTKEY_MENU = "ctrl+alt"
TARGET_LANG = "English"

MODELS_DIR = os.path.join(APP_ROOT, "models")
MODEL_FILE = "qwen2.5-1.5b-instruct-q4_k_m.gguf"
MODEL_PATH = os.path.join(MODELS_DIR, MODEL_FILE)
MODEL_URL = (
    "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/"
    "qwen2.5-1.5b-instruct-q4_k_m.gguf"
)
CONTEXT_SIZE = 2048
TEMPERATURE = 0
ERROR_PREFIX = "[LocalWinClip Error]"
