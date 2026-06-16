"""Translate the selection into the configured target language."""

from .. import llm, settings


def execute(source_text: str) -> str:
    """Build a translation prompt and return model output."""
    user_prompt = (
        f"Translate the following text to {settings.TARGET_LANG}:\n\n{source_text}"
    )
    return llm.invoke_model(user_prompt)
