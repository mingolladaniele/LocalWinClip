from unittest.mock import patch

from localwinclip import settings
from localwinclip.skills import grammar, summary, translation


def test_grammar_prompt_keeps_language_and_mentions_punctuation():
    with patch(
        "localwinclip.skills.grammar.llm.invoke_model", return_value="ok"
    ) as mock_invoke:
        grammar.execute("Hello wrld.")
    prompt = mock_invoke.call_args[0][0]
    assert "punctuation" in prompt
    assert "Do not translate" in prompt
    assert "Hello wrld." in prompt


def test_translation_prompt_targets_configured_language():
    with patch(
        "localwinclip.skills.translation.llm.invoke_model", return_value="ok"
    ) as mock_invoke:
        translation.execute("The meeting is tomorrow.")
    prompt = mock_invoke.call_args[0][0]
    assert settings.TARGET_LANG in prompt
    assert "Translate" in prompt
    assert "The meeting is tomorrow." in prompt


def test_summary_prompt_asks_for_summary():
    with patch(
        "localwinclip.skills.summary.llm.invoke_model", return_value="ok"
    ) as mock_invoke:
        summary.execute("Long article text here.")
    prompt = mock_invoke.call_args[0][0]
    assert "Summarize" in prompt
    assert "Long article text here." in prompt
