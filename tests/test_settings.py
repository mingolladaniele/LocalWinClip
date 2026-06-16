from localwinclip import config, settings


def test_menu_hotkey_defined():
    assert settings.HOTKEY_MENU == "ctrl+alt"


def test_no_direct_skill_hotkeys():
    assert not hasattr(settings, "HOTKEY_TRANSLATE")
    assert not hasattr(settings, "HOTKEY_FIX")


def test_target_lang_is_configured():
    assert settings.TARGET_LANG.strip()


def test_model_path_under_app_root():
    assert settings.MODEL_PATH.startswith(settings.APP_ROOT)
    assert settings.MODEL_PATH.endswith(settings.MODEL_FILE)


def test_config_path_under_app_root():
    assert settings.CONFIG_PATH == config.config_path(settings.APP_ROOT)


def test_no_posthog_config():
    assert not hasattr(settings, "POSTHOG_KEY")
    assert not hasattr(settings, "POSTHOG_HOST")
