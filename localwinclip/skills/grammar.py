"""Correct spelling, grammar, and punctuation without changing language."""

from .. import llm


def execute(source_text: str) -> str:
    """Build a grammar-fix prompt and return model output."""
    user_prompt = (
        "Fix all spelling, grammar, and punctuation errors in the following text. "
        "Keep the same language as the input. Do not translate. "
        "Do not change the meaning or style. Output ONLY the corrected text:\n\n"
        f"{source_text}"
    )
    return llm.invoke_model(user_prompt)
