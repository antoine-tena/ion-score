"""G08 (ion-repo#T-195): the `[fix]` block of the rules and its ruff codes."""

from dataclasses import replace
from pathlib import Path

import pytest

from ion_score import fix, model
from ion_score.cli import EXIT_OK, main
from ion_score.fixers import FIXERS
from tests.fix_repos import git, make, offline  # noqa: F401 (the fixture)

RULES = {rule.id: rule for rule in model.load_rules()}


def test_every_rule_the_score_shows_says_how_it_is_fixed() -> None:
    shown = [rule for rule in RULES.values() if rule.is_scored or rule.advice]

    assert all(rule.fix.converter or rule.fix.ruff or rule.fix.recipe for rule in shown)
    assert all(rule.fix.safety in model.FIX_SAFETY for rule in RULES.values() if rule.fixer)
    assert all(rule.fixer in FIXERS for rule in RULES.values() if rule.fixer)


@pytest.mark.parametrize(
    ("block", "problem"),
    [
        (model.Fix(), "needs a [fix]"),
        (model.Fix(converter="add_ruff"), "safety '' is not one of safe, unsafe"),
        (model.Fix(converter="add_ruff", recipe="x", safety="safe"), "holds one of"),
        (model.Fix(recipe="x", safety="safe"), "safety is for a fix a script applies"),
    ],
)
def test_the_grid_refuses_a_fix_block_that_does_not_hold(block: model.Fix, problem: str) -> None:
    rule = replace(RULES["PYTHON-LINTER"], fix=block)

    assert any(problem in found for found in model.problems([rule]))


def test_the_old_fixer_key_is_named(tmp_path: Path) -> None:
    text = RULES["PYTHON-LINTER"].path.read_text()
    path = tmp_path / "PYTHON-LINTER.toml"
    path.write_text(text.replace("since = ", 'fixer = "add_ruff"\nsince = '))

    with pytest.raises(model.GridError, match="`fixer` is now `converter`"):
        model.load_rule(path)


def test_the_grid_card_says_the_fix_and_its_safety(capsys: pytest.CaptureFixture[str]) -> None:
    for rule in ("HARDENED-CONTAINERS", "BARE-EXCEPT"):
        assert main(["grid", rule]) == EXIT_OK

    out = capsys.readouterr().out
    assert "ion repo fix (harden_compose, unsafe)" in out
    assert f"by judgment: {RULES['BARE-EXCEPT'].fix.recipe}" in out


def test_the_roadmap_gives_claude_the_recipe(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make(tmp_path, {"a.py": "try:\n    pass\nexcept:\n    pass\n"})

    main(["grade", str(root), "--roadmap"])

    assert f"how: {RULES['BARE-EXCEPT'].fix.recipe}" in capsys.readouterr().out


def test_ruff_codes_named_by_a_rule_are_its_converter(tmp_path: Path) -> None:
    files = {
        "pyproject.toml": "[project]\nname = 'a'\nrequires-python = '>=3.14'\n",
        "a.py": "from typing import Optional\n\n\ndef f(x: Optional[int]) -> None: ...\n",
    }
    root = make(tmp_path, files)

    report = fix.run(root, only="MODERN-PYTHON")

    assert [(found.status, found.safety) for found in report.outcomes] == [("fixed", "safe")]
    assert "x: int | None" in git(root, "show", f"{report.branch}:a.py")
