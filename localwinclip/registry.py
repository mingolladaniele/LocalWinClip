"""Built-in skill catalog for the LocalWinClip hotkey menu."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from . import custom_skills
from . import settings
from .skills import grammar, summary, translation

SkillHandler = Callable[[str], str]


@dataclass(frozen=True)
class SkillEntry:
    """One selectable skill shown in the popup menu."""

    id: str
    title: str
    description: str
    execute: SkillHandler
    is_custom: bool = False


_BUILTIN_CATALOG: tuple[SkillEntry, ...] = (
    SkillEntry(
        id="fix",
        title="Fix grammar",
        description="Correct spelling, grammar, and punctuation in the same language.",
        execute=grammar.execute,
    ),
    SkillEntry(
        id="summarize",
        title="Summarize",
        description="Condense the selection into a short summary.",
        execute=summary.execute,
    ),
)


def _translate_entry() -> SkillEntry:
    return SkillEntry(
        id="translate",
        title="Translate",
        description=f"Translate selected text into {settings.TARGET_LANG}.",
        execute=translation.execute,
    )


def _custom_entries() -> list[SkillEntry]:
    entries: list[SkillEntry] = []
    for record in custom_skills.load_custom_records():
        entries.append(
            SkillEntry(
                id=record.id,
                title=record.title,
                description=record.description or "Custom skill",
                execute=custom_skills.build_execute(record.instructions),
                is_custom=True,
            )
        )
    return entries


def list_skills() -> list[SkillEntry]:
    """Return built-in skills plus any user-defined custom skills."""
    return [_translate_entry(), *_BUILTIN_CATALOG] + _custom_entries()
