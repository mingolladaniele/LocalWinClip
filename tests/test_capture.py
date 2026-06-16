from unittest.mock import patch

from localwinclip import capture


def test_grab_selection_returns_stripped_text():
    with patch(
        "localwinclip.capture.pyperclip.paste",
        side_effect=["saved clip", "  hello world  "],
    ):
        with patch("localwinclip.capture.pyperclip.copy") as mock_copy:
            with patch("localwinclip.capture.keyboard.send") as mock_send:
                with patch("localwinclip.capture.keyboard.release") as mock_release:
                    with patch("localwinclip.capture.time.sleep"):
                        result = capture.grab_selection(wait_ms=0)
    assert result == "hello world"
    mock_send.assert_called_once_with("ctrl+c")
    mock_copy.assert_any_call(capture.CLIPBOARD_PLACEHOLDER)
    mock_copy.assert_any_call("saved clip")
    assert mock_release.call_count == len(capture.MODIFIER_KEYS)


def test_grab_selection_returns_none_when_empty():
    with patch("localwinclip.capture.pyperclip.paste", side_effect=["saved", "   "]):
        with patch("localwinclip.capture.pyperclip.copy"):
            with patch("localwinclip.capture.keyboard.send"):
                with patch("localwinclip.capture.keyboard.release"):
                    with patch("localwinclip.capture.time.sleep"):
                        result = capture.grab_selection(wait_ms=0)
    assert result is None


def test_grab_selection_returns_none_when_clipboard_does_not_change():
    with patch(
        "localwinclip.capture.pyperclip.paste",
        side_effect=["saved", capture.CLIPBOARD_PLACEHOLDER],
    ):
        with patch("localwinclip.capture.pyperclip.copy"):
            with patch("localwinclip.capture.keyboard.send"):
                with patch("localwinclip.capture.keyboard.release"):
                    with patch("localwinclip.capture.time.sleep"):
                        result = capture.grab_selection(wait_ms=0)
    assert result is None


def test_read_clipboard_text_returns_stripped_text():
    with patch("localwinclip.capture.pyperclip.paste", return_value="  clip text  "):
        assert capture.read_clipboard_text() == "clip text"


def test_read_clipboard_text_returns_none_when_empty():
    with patch("localwinclip.capture.pyperclip.paste", return_value="   "):
        assert capture.read_clipboard_text() is None


def test_grab_text_for_skill_uses_selection_when_available():
    with patch("localwinclip.capture.grab_selection", return_value="selected"):
        with patch("localwinclip.capture.read_clipboard_text", return_value="clip"):
            assert capture.grab_text_for_skill() == "selected"


def test_grab_text_for_skill_falls_back_to_clipboard():
    with patch("localwinclip.capture.grab_selection", return_value=None):
        with patch("localwinclip.capture.read_clipboard_text", return_value="clip"):
            assert capture.grab_text_for_skill() == "clip"


def test_grab_text_for_skill_returns_none_when_both_empty():
    with patch("localwinclip.capture.grab_selection", return_value=None):
        with patch("localwinclip.capture.read_clipboard_text", return_value=None):
            assert capture.grab_text_for_skill() is None


def test_read_clipboard_text_ignores_internal_placeholder():
    with patch(
        "localwinclip.capture.pyperclip.paste",
        return_value=capture.CLIPBOARD_PLACEHOLDER,
    ):
        assert capture.read_clipboard_text() is None


def test_grab_text_for_skill_uses_clipboard_saved_before_capture():
    """If restore fails after capture, do not send the internal placeholder to skills."""
    with patch(
        "localwinclip.capture.read_clipboard_text",
        side_effect=["saved article", capture.CLIPBOARD_PLACEHOLDER],
    ):
        with patch("localwinclip.capture.grab_selection", return_value=None):
            assert capture.grab_text_for_skill() == "saved article"


def test_grab_selection_restores_clipboard_when_initial_paste_fails():
    with patch(
        "localwinclip.capture.pyperclip.paste",
        side_effect=[Exception("read failed"), capture.CLIPBOARD_PLACEHOLDER],
    ):
        with patch("localwinclip.capture.pyperclip.copy") as mock_copy:
            with patch("localwinclip.capture.keyboard.send"):
                with patch("localwinclip.capture.keyboard.release"):
                    with patch("localwinclip.capture.time.sleep"):
                        result = capture.grab_selection(wait_ms=0)
    assert result is None
    mock_copy.assert_any_call(capture.CLIPBOARD_PLACEHOLDER)
