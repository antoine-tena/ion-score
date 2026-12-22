"""CONTEXT-BUDGET: what an agent loads at every session, measured as it loads it."""

import subprocess
from pathlib import Path

import pytest

from ion_score import context_budget, score
from ion_score.facts import read_repo


def make(root: Path, files: dict[str, str]) -> Path:
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    for name, content in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(content)
    return root


def excesses(root: Path, files: dict[str, str]) -> list[str] | None:
    return context_budget.excesses(read_repo(make(root, files)))


def skill(description: str, more: str = "") -> str:
    return f"---\ndescription: {description}\n{more}---\nbody\n"


def test_a_repo_without_instructions_has_nothing_to_measure(tmp_path: Path) -> None:
    assert excesses(tmp_path, {"README.md": "# a\n"}) is None


def test_imports_count_with_the_file_that_imports_them(tmp_path: Path) -> None:
    files = {
        "CLAUDE.md": "See @docs/a.md.\n" + "line\n" * 99,
        "docs/a.md": "line\n" * 150,
    }

    assert excesses(tmp_path, files) == ["CLAUDE.md (250 lines with its imports, budget 199)"]


def test_a_path_in_code_and_a_comment_load_nothing(tmp_path: Path) -> None:
    files = {
        "CLAUDE.md": "Read `@docs/a.md` when asked.\n<!--\n" + "note\n" * 300 + "-->\n",
        "docs/a.md": "line\n" * 300,
    }

    assert excesses(tmp_path, files) == []


@pytest.mark.parametrize("name", ["CLAUDE.md", "AGENTS.md", ".claude/CLAUDE.md"])
def test_each_file_of_instructions_is_measured(tmp_path: Path, name: str) -> None:
    assert excesses(tmp_path, {name: "line\n" * 200}) == [
        f"{name} (200 lines with its imports, budget 199)"
    ]


def test_rules_loaded_at_launch_add_up_to_the_character_budget(tmp_path: Path) -> None:
    files = {
        "CLAUDE.md": "x" * 20_000,
        ".claude/rules/all.md": "x" * 20_001,
    }

    assert excesses(tmp_path, files) == [
        ".claude/rules/all.md (the largest of 40,001 characters loaded at launch, budget 40,000)"
    ]


def test_skill_descriptions_the_agent_sees_stay_under_their_tokens(tmp_path: Path) -> None:
    files = {f".claude/skills/s{index}/SKILL.md": skill("d" * 1500) for index in range(5)}
    files[".claude/skills/mine/SKILL.md"] = skill("d" * 1500, "disable-model-invocation: true\n")

    assert excesses(tmp_path, files) == [
        ".claude/skills (about 2,143 tokens of skill descriptions, budget 2,000)"
    ]


def test_the_score_shows_a_passed_budget_as_advice_only(tmp_path: Path) -> None:
    (tmp_path / ".claude").mkdir()
    report = score.score_repo(make(tmp_path, {"CLAUDE.md": "line\n" * 200}))

    assert "CONTEXT-BUDGET" in [found.rule for found in report.advice]
    assert "CONTEXT-BUDGET" not in [found.rule for found in report.findings]
