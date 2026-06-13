import json
from unittest.mock import patch

import pytest

from localwinclip import custom_skills, registry


@pytest.fixture
def skills_file(tmp_path, monkeypatch):
    path = tmp_path / "custom_skills.json"
    monkeypatch.setattr(custom_skills, "CUSTOM_SKILLS_PATH", str(path))
    return path


def test_slugify_title():
    assert custom_skills.slugify_title("Make Formal") == "make-formal"
    assert custom_skills.slugify_title("  Hello!!!  ") == "hello"


def test_save_and_load_custom_skill(skills_file):
    saved = custom_skills.save_custom_skill(
        title="Make formal",
        description="Rewrite formally",
        instructions="Rewrite formally:\n\n{text}",
    )
    assert saved.id == "make-formal"
    records = custom_skills.load_custom_records()
    assert len(records) == 1
    assert records[0].title == "Make formal"


def test_build_execute_replaces_placeholder():
    handler = custom_skills.build_execute("Translate to French:\n\n{text}")
    with patch("localwinclip.llm.invoke_model", return_value="bonjour") as mock_llm:
        result = handler("hello")
    assert result == "bonjour"
    assert "hello" in mock_llm.call_args[0][0]


def test_normalize_instructions_appends_placeholder():
    assert custom_skills.normalize_instructions("Summarize this") == (
        "Summarize this\n\n{text}"
    )
    assert custom_skills.normalize_instructions("Do:\n\n{text}") == "Do:\n\n{text}"


def test_display_instructions_hides_auto_placeholder():
    stored = "Summarize this\n\n{text}"
    assert custom_skills.display_instructions(stored) == "Summarize this"


def test_build_execute_appends_text_without_placeholder():
    handler = custom_skills.build_execute("Summarize:")
    with patch("localwinclip.llm.invoke_model", return_value="short") as mock_llm:
        handler("long text here")
    assert "long text here" in mock_llm.call_args[0][0]
    assert mock_llm.call_args[0][0].startswith("Summarize:")


def test_delete_custom_skill(skills_file):
    custom_skills.save_custom_skill(
        title="Temp",
        instructions="Do {text}",
    )
    assert len(custom_skills.load_custom_records()) == 1
    assert custom_skills.delete_custom_skill("temp") is True
    assert custom_skills.load_custom_records() == []


def test_registry_includes_custom_skills(skills_file):
    custom_skills.save_custom_skill(
        title="Tone check",
        description="Check tone",
        instructions="Analyze tone:\n\n{text}",
    )
    skill_ids = [skill.id for skill in registry.list_skills()]
    assert "tone-check" in skill_ids
    assert skill_ids[:3] == ["translate", "fix", "summarize"]


def test_save_requires_title_and_instructions(skills_file):
    with pytest.raises(ValueError, match="Title"):
        custom_skills.save_custom_skill(title="", instructions="x")
    with pytest.raises(ValueError, match="Instructions"):
        custom_skills.save_custom_skill(title="X", instructions="")
