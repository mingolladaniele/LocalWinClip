import importlib
import json

import pytest

from localwinclip import config, settings


@pytest.fixture(autouse=True)
def restore_settings():
    yield
    importlib.reload(settings)


@pytest.fixture
def config_file(tmp_path):
    path = tmp_path / "config.json"
    return path


def test_load_config_uses_defaults_when_file_missing(config_file):
    defaults = {
        "target_lang": "English",
        "model_file": "SmolLM3-Q4_K_M.gguf",
        "model_url": "https://example.com/model.gguf",
        "context_size": 2048,
        "temperature": 0,
    }

    loaded = config.load_config(str(config_file.parent), defaults)

    assert loaded == defaults
    assert config_file.exists()
    assert json.loads(config_file.read_text(encoding="utf-8")) == defaults


def test_load_config_overrides_valid_fields(config_file):
    defaults = {
        "target_lang": "English",
        "model_file": "SmolLM3-Q4_K_M.gguf",
        "model_url": "https://example.com/model.gguf",
        "context_size": 2048,
        "temperature": 0,
    }
    config_file.write_text(
        json.dumps(
            {
                "target_lang": "French",
                "model_file": "custom-model.gguf",
                "model_url": "https://huggingface.co/org/repo/resolve/main/custom-model.gguf",
                "context_size": 4096,
                "temperature": 0.2,
            }
        ),
        encoding="utf-8",
    )

    loaded = config.load_config(str(config_file.parent), defaults)

    assert loaded["target_lang"] == "French"
    assert loaded["model_file"] == "custom-model.gguf"
    assert loaded["context_size"] == 4096
    assert loaded["temperature"] == 0.2


def test_load_config_falls_back_for_invalid_fields(config_file):
    defaults = {
        "target_lang": "English",
        "model_file": "SmolLM3-Q4_K_M.gguf",
        "model_url": "https://example.com/model.gguf",
        "context_size": 2048,
        "temperature": 0,
    }
    config_file.write_text(
        json.dumps(
            {
                "target_lang": "   ",
                "model_file": "../escape.gguf",
                "model_url": "ftp://bad.example/model.gguf",
                "context_size": -1,
                "temperature": 9,
            }
        ),
        encoding="utf-8",
    )

    loaded = config.load_config(str(config_file.parent), defaults)

    assert loaded == defaults


def test_load_config_applies_env_overrides(config_file, monkeypatch):
    defaults = {
        "target_lang": "English",
        "model_file": "SmolLM3-Q4_K_M.gguf",
        "model_url": "https://example.com/model.gguf",
        "context_size": 2048,
        "temperature": 0,
    }
    config_file.write_text(
        json.dumps({"target_lang": "Spanish"}),
        encoding="utf-8",
    )
    monkeypatch.setenv("LOCALWINCLIP_TARGET_LANG", "German")
    monkeypatch.setenv("LOCALWINCLIP_CONTEXT_SIZE", "3072")

    loaded = config.load_config(str(config_file.parent), defaults)

    assert loaded["target_lang"] == "German"
    assert loaded["context_size"] == 3072
    assert loaded["model_file"] == defaults["model_file"]


def test_settings_module_applies_loaded_config(monkeypatch):
    monkeypatch.setattr(
        config,
        "load_config",
        lambda app_root, defaults: {
            **defaults,
            "target_lang": "Italian",
            "model_file": "custom-model.gguf",
            "model_url": "https://huggingface.co/org/repo/resolve/main/custom-model.gguf",
            "context_size": 1024,
            "temperature": 0.5,
        },
    )

    importlib.reload(settings)

    assert settings.TARGET_LANG == "Italian"
    assert settings.MODEL_FILE == "custom-model.gguf"
    assert settings.MODEL_PATH.endswith("custom-model.gguf")
    assert settings.CONTEXT_SIZE == 1024
    assert settings.TEMPERATURE == 0.5

    importlib.reload(settings)
