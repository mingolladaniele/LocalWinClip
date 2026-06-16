"""Application-wide constants and paths for LocalWinClip."""

import os
import sys

from . import config as _config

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
ERROR_PREFIX = "[LocalWinClip Error]"

_DEFAULT_TARGET_LANG = "English"
_DEFAULT_MODEL_FILE = "SmolLM3-Q4_K_M.gguf"
_DEFAULT_MODEL_URL = (
    "https://huggingface.co/ggml-org/SmolLM3-3B-GGUF/resolve/main/SmolLM3-Q4_K_M.gguf"
)
_DEFAULT_CONTEXT_SIZE = 2048
_DEFAULT_TEMPERATURE = 0

_USER_CONFIG = _config.load_config(
    APP_ROOT,
    {
        "target_lang": _DEFAULT_TARGET_LANG,
        "model_file": _DEFAULT_MODEL_FILE,
        "model_url": _DEFAULT_MODEL_URL,
        "context_size": _DEFAULT_CONTEXT_SIZE,
        "temperature": _DEFAULT_TEMPERATURE,
    },
)

TARGET_LANG = _USER_CONFIG["target_lang"]
MODEL_FILE = _USER_CONFIG["model_file"]
MODEL_URL = _USER_CONFIG["model_url"]
CONTEXT_SIZE = _USER_CONFIG["context_size"]
TEMPERATURE = _USER_CONFIG["temperature"]

MODELS_DIR = os.path.join(APP_ROOT, "models")
MODEL_PATH = os.path.join(MODELS_DIR, MODEL_FILE)
CONFIG_PATH = _config.config_path(APP_ROOT)
