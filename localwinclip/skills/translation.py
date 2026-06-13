"""Translate the selection into the configured target language."""

from .. import llm
from ..settings import TARGET_LANG


def execute(source_text: str) -> str:
    """Build a translation prompt and return model output."""
    user_prompt = f"Translate the following text to {TARGET_LANG}:\n\n{source_text}"
    return llm.invoke_model(user_prompt)
