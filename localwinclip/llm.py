"""Local GGUF model loading and chat-style inference."""

from __future__ import annotations

import os
import re
import shutil
import ssl
from typing import Callable, Optional
from urllib import request

from .settings import (
    CONTEXT_SIZE,
    ERROR_PREFIX,
    MODEL_FILE,
    MODEL_PATH,
    MODELS_DIR,
    MODEL_URL,
    TEMPERATURE,
)

ProgressCallback = Callable[[str], None]

_model_instance = None
_DOWNLOAD_CHUNK_BYTES = 1024 * 1024


def _build_ssl_context() -> ssl.SSLContext:
    """Return an SSL context, preferring certifi when installed."""
    try:
        import certifi

        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def _fetch_model_file(on_progress: Optional[ProgressCallback] = None) -> bool:
    """Download the GGUF weights to ``MODEL_PATH`` if missing."""
    os.makedirs(MODELS_DIR, exist_ok=True)
    partial_path = f"{MODEL_PATH}.part"

    if on_progress:
        on_progress(f"Downloading {MODEL_FILE} (one time only)...")

    try:
        ssl_ctx = _build_ssl_context()
        with request.urlopen(MODEL_URL, timeout=600, context=ssl_ctx) as response:
            total_bytes = int(response.headers.get("Content-Length", 0))
            received = 0
            with open(partial_path, "wb") as outfile:
                while True:
                    chunk = response.read(_DOWNLOAD_CHUNK_BYTES)
                    if not chunk:
                        break
                    outfile.write(chunk)
                    received += len(chunk)
                    if total_bytes and on_progress:
                        pct = int(received / total_bytes * 100)
                        mb_done = received // (1024 * 1024)
                        mb_total = total_bytes // (1024 * 1024)
                        on_progress(
                            f"Downloading model... {pct}% ({mb_done}/{mb_total} MB)"
                        )

        shutil.move(partial_path, MODEL_PATH)
        if on_progress:
            on_progress("Download complete. Loading model...")
        return True
    except Exception as exc:
        if os.path.exists(partial_path):
            os.remove(partial_path)
        if on_progress:
            on_progress(f"{ERROR_PREFIX} Download failed: {exc}")
        return False


def is_model_ready() -> bool:
    """Return True when weights exist on disk or the model is already loaded."""
    return _model_instance is not None or os.path.exists(MODEL_PATH)


def _ensure_model_loaded(on_progress: Optional[ProgressCallback] = None):
    """Load the llama.cpp model once and cache the handle."""
    global _model_instance
    if _model_instance is not None:
        return _model_instance

    if not os.path.exists(MODEL_PATH):
        if not _fetch_model_file(on_progress):
            return None

    from llama_cpp import Llama

    if on_progress:
        on_progress("Loading model...")
    try:
        _model_instance = Llama(
            model_path=MODEL_PATH,
            n_ctx=CONTEXT_SIZE,
            n_threads=os.cpu_count() or 4,
            verbose=False,
        )
    except Exception as exc:
        if on_progress:
            on_progress(f"{ERROR_PREFIX} Model load failed: {exc}")
        return None
    return _model_instance


def _chat_messages(user_prompt: str) -> list[dict[str, str]]:
    """Build the fixed system + user message pair for a skill prompt."""
    system_text = (
        "You are a helpful assistant. Follow instructions precisely. "
        "Output only what is asked, nothing extra. Never ask questions back. "
        "This is not a chat."
    )
    return [
        {"role": "system", "content": system_text},
        {"role": "user", "content": user_prompt},
    ]


def invoke_model(user_prompt: str) -> str:
    """Run a single-turn chat completion and return stripped model text."""
    try:
        model = _ensure_model_loaded()
        if model is None:
            return f"{ERROR_PREFIX} Model failed to load."

        completion = model.create_chat_completion(
            messages=_chat_messages(user_prompt),
            max_tokens=1024,
            temperature=TEMPERATURE,
        )
        content = completion["choices"][0]["message"]["content"].strip()
        content = re.sub(
            r"<think>[\s\S]*?</think>", "", content
        ).strip()
        return content
    except Exception as exc:
        return f"{ERROR_PREFIX} {exc}"
