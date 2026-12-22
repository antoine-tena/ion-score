"""F25 (ion-repo#T-195): the tool that detected keeps the rule closed, in pre-commit and CI,
only once it passes. The tools and the network are faked."""

from pathlib import Path

import pytest
import yaml

from ion_score import fix
from ion_score.cli import EXIT_OK, main
from ion_score.fixers import keepers
from tests.fix_repos import git, make, offline  # noqa: F401 (the fixture)

WORKFLOW = ".github/workflows/ci.yml"
BUILD_ONLY = (
    "on: push\njobs:\n  build:\n    runs-on: ubuntu-latest\n    steps:\n      - run: make\n"
)
PYTHON = {"pyproject.toml": "[project]\nname = 'a'\n", "a.py": "x = 1\n", WORKFLOW: BUILD_ONLY}


class Tools:
    """`uvx` answering for ruff and zizmor: their version, then `red` or green on the tree."""

    def __init__(self) -> None:
        self.red: set[str] = set()
        self.commands: list[list[str]] = []

    def __call__(self, root: Path, command: list[str]) -> tuple[int, str]:
        self.commands.append(command)
        # `uvx <tool>[@version] …`, or `uv run --locked <tool> …`.
        tool = command[3] if command[0] == "uv" else command[1].split("@")[0]
        if command[-1] == "--version":
            return 0, f"{tool} 1.2.3\n"
        return int(tool in self.red), ""


@pytest.fixture(autouse=True)
def tools(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> Tools:
    request.getfixturevalue("offline")  # first: it lays no tool
    fake = Tools()
    monkeypatch.setattr(keepers, "run_tool", fake)
    monkeypatch.setattr(fix, "KEEPERS", keepers.KEEPERS)
    return fake


def on_branch(root: Path, branch: str, name: str) -> str:
    return git(root, "show", f"{branch}:{name}")


def test_ruff_is_kept_in_precommit_and_ci_once_set_up(tmp_path: Path, tools: Tools) -> None:
    root = make(tmp_path / "repo", PYTHON)

    report = fix.run(root, only="PYTHON-LINTER")

    assert [(found.rule, found.tool, found.status) for found in report.outcomes] == [
        ("PYTHON-LINTER", "", "fixed"),
        ("PYTHON-LINTER", "ruff", "fixed"),
    ]
    hooks = yaml.safe_load(on_branch(root, report.branch, ".pre-commit-config.yaml"))["repos"]
    assert hooks == [
        {
            "repo": "https://github.com/astral-sh/ruff-pre-commit",
            "rev": "v1.2.3",
            "hooks": [{"id": "ruff-check"}],
        }
    ]
    step = "uvx ruff@1.2.3 check"
    assert f"- run: {step}" in on_branch(root, report.branch, ".github/workflows/ruff.yml")
    assert ["uvx", "ruff@1.2.3", "check"] in tools.commands
    subjects = git(root, "log", "--format=%s", f"main..{report.branch}").splitlines()
    assert subjects[0] == "fix(PYTHON-LINTER): ruff kept in pre-commit and CI"


def test_the_locked_ruff_of_the_project_is_the_one_proven(tmp_path: Path, tools: Tools) -> None:
    lock = 'version = 1\n\n[[package]]\nname = "ruff"\nversion = "1.2.3"\n'
    root = make(tmp_path / "repo", {**PYTHON, "uv.lock": lock})

    report = fix.run(root, only="PYTHON-LINTER")

    workflow = on_branch(root, report.branch, ".github/workflows/ruff.yml")
    assert "- run: uv sync --locked" in workflow and "- run: uv run ruff check" in workflow
    assert ["uv", "run", "--locked", "ruff", "check"] in tools.commands


def test_a_tool_still_red_adds_no_gate(
    tmp_path: Path, tools: Tools, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make(tmp_path / "repo", PYTHON)
    tools.red.add("ruff")

    report = fix.run(root, only="PYTHON-LINTER")

    kept = report.outcomes[-1]
    assert (kept.tool, kept.status) == ("ruff", "unchanged")
    assert "wait until `uvx ruff check` passes" in kept.note
    files = git(root, "ls-tree", "-r", "--name-only", report.branch)
    assert "ruff.yml" not in files and ".pre-commit-config.yaml" not in files
    assert "PYTHON-LINTER, kept by ruff: unchanged" in capsys.readouterr().out


def test_zizmor_is_kept_after_a_workflow_gap_is_closed(tmp_path: Path) -> None:
    root = make(tmp_path / "repo", {WORKFLOW: BUILD_ONLY})

    report = fix.run(root, only="WORKFLOW-PERMISSIONS")

    assert report.outcomes[-1].tool == "zizmor"
    assert "id: zizmor" in on_branch(root, report.branch, ".pre-commit-config.yaml")
    workflow = on_branch(root, report.branch, ".github/workflows/zizmor.yml")
    assert "- run: uvx zizmor@1.2.3 --offline ." in workflow
    assert "persist-credentials: false" in workflow


def test_nothing_is_added_where_the_tool_already_runs(tmp_path: Path, tools: Tools) -> None:
    files = {
        WORKFLOW: "on: push\njobs:\n  a:\n    runs-on: x\n    steps:\n"
        "      - run: pre-commit run --all-files\n",
        ".pre-commit-config.yaml": "repos:\n  - repo: local\n    hooks:\n      - id: zizmor\n",
    }
    root = make(tmp_path / "repo", files)

    report = fix.run(root, only="WORKFLOW-PERMISSIONS")

    assert [found.tool for found in report.outcomes] == [""]
    assert tools.commands == []


def test_no_tool_is_laid_for_a_rule_the_run_did_not_close(tmp_path: Path, tools: Tools) -> None:
    root = make(tmp_path / "repo", {**PYTHON, "a.ts": "// @ts-ignore\nconst x = 1\n"})

    report = fix.run(root, only="TS-EXPECT-ERROR")

    assert [found.tool for found in report.outcomes] == [""]
    assert tools.commands == []


def test_a_dry_run_shows_the_tool_s_diff(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make(tmp_path / "repo", PYTHON)

    assert main(["fix", str(root), "--dry-run", "--rule", "PYTHON-LINTER"]) == EXIT_OK

    out = capsys.readouterr().out
    assert "ruff kept in pre-commit and CI" in out and "+      - id: ruff-check" in out
    assert git(root, "branch", "--list", "ion-repo/*") == ""
