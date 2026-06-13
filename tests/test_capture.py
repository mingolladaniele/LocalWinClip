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
