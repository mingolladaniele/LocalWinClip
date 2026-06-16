"""Load and persist user-editable settings from config.json."""

from __future__ import annotations

import json
import os
from typing import Any
from urllib.parse import urlparse

CONFIG_FILENAME = "config.json"

_ENV_PREFIX = "LOCALWINCLIP_"
_ENV_FIELD_MAP = {
    "TARGET_LANG": "target_lang",
    "MODEL_FILE": "model_file",
    "MODEL_URL": "model_url",
    "CONTEXT_SIZE": "context_size",
    "TEMPERATURE": "temperature",
}


def config_path(app_root: str) -> str:
    """Return the absolute path to the user config file."""
    return os.path.join(app_root, CONFIG_FILENAME)


def _is_valid_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _is_valid_model_file(value: str) -> bool:
    clean = value.strip()
    if not clean or clean != os.path.basename(clean):
        return False
    return clean.lower().endswith(".gguf")


def _coerce_string(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    clean = value.strip()
    return clean or None


def _coerce_positive_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if isinstance(value, float) and value.is_integer() and value > 0:
        return int(value)
    if isinstance(value, str) and value.strip().isdigit():
        parsed = int(value.strip())
        return parsed if parsed > 0 else None
    return None


def _coerce_temperature(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        parsed = float(value)
        return parsed if 0 <= parsed <= 2 else None
    if isinstance(value, str):
        try:
            parsed = float(value.strip())
        except ValueError:
            return None
        return parsed if 0 <= parsed <= 2 else None
    return None


def _validate_field(field: str, value: Any) -> Any | None:
    if field == "target_lang":
        return _coerce_string(value)
    if field == "model_file":
        clean = _coerce_string(value)
        return clean if clean and _is_valid_model_file(clean) else None
    if field == "model_url":
        clean = _coerce_string(value)
        return clean if clean and _is_valid_url(clean) else None
    if field == "context_size":
        return _coerce_positive_int(value)
    if field == "temperature":
        return _coerce_temperature(value)
    return None


def _read_json_file(path: str) -> dict[str, Any]:
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _write_config(path: str, values: dict[str, Any]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(values, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def _apply_env_overrides(values: dict[str, Any]) -> dict[str, Any]:
    merged = dict(values)
    for env_key, field in _ENV_FIELD_MAP.items():
        raw = os.environ.get(f"{_ENV_PREFIX}{env_key}")
        if raw is None:
            continue
        validated = _validate_field(field, raw)
        if validated is not None:
            merged[field] = validated
    return merged


def load_config(app_root: str, defaults: dict[str, Any]) -> dict[str, Any]:
    """Load user config, falling back to defaults for missing/invalid fields."""
    path = config_path(app_root)
    raw = _read_json_file(path)

    resolved = dict(defaults)
    for field, default_value in defaults.items():
        if field not in raw:
            continue
        validated = _validate_field(field, raw[field])
        if validated is not None:
            resolved[field] = validated

    if not os.path.isfile(path):
        _write_config(path, resolved)

    return _apply_env_overrides(resolved)
