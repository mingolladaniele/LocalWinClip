"""Condense long selections into a short summary."""

from .. import llm


def execute(source_text: str) -> str:
    """Build a summarization prompt and return model output."""
    user_prompt = (
        "Summarize the following text in a few concise sentences. "
        "Capture the main points without adding commentary. "
        "Output only the summary:\n\n"
        f"{source_text}"
    )
    return llm.invoke_model(user_prompt)
