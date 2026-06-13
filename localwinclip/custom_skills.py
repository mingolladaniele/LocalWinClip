"""Persist and run user-defined skills stored as JSON."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Callable

from . import llm
from .settings import APP_ROOT

CUSTOM_SKILLS_PATH = os.path.join(APP_ROOT, "custom_skills.json")
TEXT_PLACEHOLDER = "{text}"
MAX_INSTRUCTIONS_LEN = 4000
MAX_TITLE_LEN = 80
MAX_DESCRIPTION_LEN = 200


@dataclass(frozen=True)
class CustomSkillRecord:
    """Serializable custom skill definition."""

    id: str
    title: str
    description: str
    instructions: str


def slugify_title(title: str) -> str:
    """Build a stable id from a human-readable title."""
    normalized = title.strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", normalized).strip("-")
    return slug or "custom-skill"


def _read_raw_records() -> list[dict]:
    if not os.path.isfile(CUSTOM_SKILLS_PATH):
        return []
    with open(CUSTOM_SKILLS_PATH, encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, list):
        return []
    return payload


def _write_raw_records(records: list[dict]) -> None:
    os.makedirs(os.path.dirname(CUSTOM_SKILLS_PATH), exist_ok=True)
    with open(CUSTOM_SKILLS_PATH, "w", encoding="utf-8") as handle:
        json.dump(records, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def load_custom_records() -> list[CustomSkillRecord]:
    """Load all custom skills from disk."""
    parsed: list[CustomSkillRecord] = []
    for item in _read_raw_records():
        if not isinstance(item, dict):
            continue
        skill_id = str(item.get("id", "")).strip()
        title = str(item.get("title", "")).strip()
        instructions = str(item.get("instructions", "")).strip()
        description = str(item.get("description", "")).strip()
        if not skill_id or not title or not instructions:
            continue
        parsed.append(
            CustomSkillRecord(
                id=skill_id,
                title=title,
                description=description,
                instructions=instructions,
            )
        )
    return parsed


def normalize_instructions(instructions: str) -> str:
    """Ensure saved instructions include the selected-text placeholder."""
    clean = instructions.strip()
    if not clean:
        return ""
    if TEXT_PLACEHOLDER in clean:
        return clean
    return f"{clean}\n\n{TEXT_PLACEHOLDER}"


def display_instructions(stored: str) -> str:
    """Show instructions in the editor without the auto-appended placeholder."""
    clean = stored.strip()
    auto_suffix = f"\n\n{TEXT_PLACEHOLDER}"
    if clean.endswith(auto_suffix):
        return clean[: -len(auto_suffix)].strip()
    return clean.replace(TEXT_PLACEHOLDER, "").strip()


def build_execute(instructions: str) -> Callable[[str], str]:
    """Return a skill handler that applies ``instructions`` to selected text."""
    normalized = normalize_instructions(instructions)

    def execute(source_text: str) -> str:
        prompt = normalized.replace(TEXT_PLACEHOLDER, source_text)
        return llm.invoke_model(prompt)

    return execute


def _ensure_unique_id(base_id: str, existing_ids: set[str], current_id: str | None) -> str:
    if base_id == current_id:
        return base_id
    candidate = base_id
    suffix = 2
    while candidate in existing_ids:
        candidate = f"{base_id}-{suffix}"
        suffix += 1
    return candidate


def save_custom_skill(
    title: str,
    instructions: str,
    description: str = "",
    skill_id: str | None = None,
) -> CustomSkillRecord:
    """Create or update a custom skill and persist it."""
    clean_title = title.strip()
    clean_description = description.strip()
    clean_instructions = normalize_instructions(instructions)

    if not clean_title:
        raise ValueError("Title is required.")
    if len(clean_title) > MAX_TITLE_LEN:
        raise ValueError(f"Title must be at most {MAX_TITLE_LEN} characters.")
    if len(clean_description) > MAX_DESCRIPTION_LEN:
        raise ValueError(f"Description must be at most {MAX_DESCRIPTION_LEN} characters.")
    if not clean_instructions:
        raise ValueError("Instructions are required.")
    if len(clean_instructions) > MAX_INSTRUCTIONS_LEN:
        raise ValueError(f"Instructions must be at most {MAX_INSTRUCTIONS_LEN} characters.")

    records = _read_raw_records()
    existing_ids = {str(item.get("id", "")) for item in records if isinstance(item, dict)}
    base_id = skill_id or slugify_title(clean_title)
    resolved_id = _ensure_unique_id(base_id, existing_ids, skill_id)

    payload = {
        "id": resolved_id,
        "title": clean_title,
        "description": clean_description,
        "instructions": clean_instructions,
    }

    replaced = False
    for index, item in enumerate(records):
        if isinstance(item, dict) and item.get("id") == skill_id:
            records[index] = payload
            replaced = True
            break

    if not replaced:
        records.append(payload)

    _write_raw_records(records)
    return CustomSkillRecord(**payload)


def delete_custom_skill(skill_id: str) -> bool:
    """Remove a custom skill by id. Returns True if one was deleted."""
    records = _read_raw_records()
    filtered = [
        item for item in records if not (isinstance(item, dict) and item.get("id") == skill_id)
    ]
    if len(filtered) == len(records):
        return False
    _write_raw_records(filtered)
    return True
