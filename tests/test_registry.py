from localwinclip import registry


def test_registry_contains_expected_skills():
    skills = registry.list_skills()
    assert [skill.id for skill in skills] == ["translate", "fix", "summarize"]


def test_skills_have_titles_descriptions_and_handlers():
    for skill in registry.list_skills():
        assert skill.title
        assert skill.description
        assert callable(skill.execute)


def test_list_skills_returns_a_new_list():
    first = registry.list_skills()
    second = registry.list_skills()

    assert first is not second
    first.pop()
    assert len(second) == 3
