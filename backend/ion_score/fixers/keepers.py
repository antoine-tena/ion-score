"""The tool that detected becomes the tool that keeps it closed (ion-repo#T-195): once `ion repo
fix` closed a rule, the tool's pre-commit hook and its CI step, where they are missing.

Each is added only when the tool passes on the tree, pinned to the version that passed: a gate
never arrives red.
"""

import re
import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from ion_score.detectors import WORKFLOWS
from ion_score.facts import Repo
from ion_score.fixers import Fixer
from ion_score.fixers.ci import write_workflow
from ion_score.fixers.precommit import PRE_COMMIT, add_hook
from ion_score.shell import INSTALL_HINTS, IonError

TOOL_TIMEOUT_SECONDS = 600
VERSION = re.compile(r"\d+\.\d+\.\d+")
# A CI that runs pre-commit runs the hooks added to its config.
RUNS_PRE_COMMIT = r"pre-commit run|pre-commit/action|pre-commit\.ci"
# ion-repo's own check and reusable workflows run ruff without naming it.
RUFF_IN_CI = (
    rf"\bruff\b|{RUNS_PRE_COMMIT}|(ion[ -]repo|kiln) check"
    r"|antoine-tena/(ion-repo|kiln)/\.github/workflows/(django|python)\.yml"
)
ZIZMOR_IN_CI = rf"zizmor|{RUNS_PRE_COMMIT}"


@dataclass(frozen=True)
class Keeper:
    tool: str
    rules: tuple[str, ...]  # one of them closed by a run brings the keeper in
    fixer: Fixer


def keep_ruff(repo: Repo) -> list[str]:
    """ruff's pre-commit hook, and `ruff check` in a GitHub CI that runs it nowhere: the
    project's own ruff when its `uv.lock` holds one."""
    hooked = _mentions(repo, PRE_COMMIT, "ruff")
    workflow = ".github/workflows/ruff.yml"
    gate = _lacks_step(repo, workflow, RUFF_IN_CI)
    if hooked and not gate:
        return []
    locked = 'name = "ruff"' in repo.text("uv.lock")
    version = proven(repo.root, "ruff", ["check"], locked=locked)
    changed = []
    if not hooked:
        source = "https://github.com/astral-sh/ruff-pre-commit"
        changed += add_hook(repo, source, f"v{version}", "ruff-check")
    if gate:
        if locked:
            steps = ["uv sync --locked", "uv run ruff check"]
        else:
            steps = [f"uvx ruff@{version} check"]
        write_workflow(repo, workflow, "ruff", steps)
        changed.append(workflow)
    return changed


def keep_zizmor(repo: Repo) -> list[str]:
    """zizmor's pre-commit hook, and its run in a GitHub CI that lacks it: what closed the
    workflows' gaps stays closed."""
    if not repo.matching(*WORKFLOWS):
        return []
    hooked = _mentions(repo, PRE_COMMIT, "zizmor")
    workflow = ".github/workflows/zizmor.yml"
    gate = _lacks_step(repo, workflow, ZIZMOR_IN_CI)
    if hooked and not gate:
        return []
    version = proven(repo.root, "zizmor", ["--offline", "."])
    changed = []
    if not hooked:
        source = "https://github.com/zizmorcore/zizmor-pre-commit"
        changed += add_hook(repo, source, f"v{version}", "zizmor")
    if gate:
        write_workflow(repo, workflow, "zizmor", [f"uvx zizmor@{version} --offline ."])
        changed.append(workflow)
    return changed


def _mentions(repo: Repo, patterns: Sequence[str], pattern: str) -> bool:
    return any(re.search(pattern, repo.text(name)) for name in repo.matching(*patterns))


def _lacks_step(repo: Repo, workflow: str, pattern: str) -> bool:
    """A GitHub CI that does not run the tool yet, with room for a workflow of its own; a repo
    with no CI gets one from CI-PRESENT's converter."""
    return (
        bool(repo.matching(*WORKFLOWS))
        and not _mentions(repo, WORKFLOWS, pattern)
        and not (repo.root / workflow).exists()
    )


def proven(root: Path, tool: str, arguments: Sequence[str], *, locked: bool = False) -> str:
    """The version of `tool` that passes on the tree, the one to pin; an `IonError` says why no
    gate is added. `locked`: the project's own, run as its CI will."""
    if shutil.which("uvx") is None:
        raise IonError(f"uv is needed to run {tool}: {INSTALL_HINTS['uv']}")
    runner = ["uv", "run", "--locked", tool] if locked else ["uvx", tool]
    code, said = run_tool(root, [*runner, "--version"])
    found = VERSION.search(said)
    if code != 0 or found is None:
        raise IonError(f"{tool} did not start: {said.strip()[-160:]}")
    version = found.group()
    pinned = runner if locked else ["uvx", f"{tool}@{version}"]
    code, _ = run_tool(root, [*pinned, *arguments])
    if code != 0:
        shown = " ".join([*(runner if locked else ["uvx", tool]), *arguments])
        raise IonError(f"its hook and CI step wait until `{shown}` passes")
    return version


def run_tool(root: Path, command: list[str]) -> tuple[int, str]:
    try:
        done = subprocess.run(
            command,
            cwd=root,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=TOOL_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return 1, f"timed out after {TOOL_TIMEOUT_SECONDS} s"
    return done.returncode, done.stdout + done.stderr


KEEPERS = (
    Keeper(
        "ruff",
        ("PYTHON-LINTER",),
        Fixer("keep_ruff", keep_ruff, "ruff kept in pre-commit and CI", network=True),
    ),
    Keeper(
        "zizmor",
        ("PINNED-ACTIONS", "WORKFLOW-INJECTION", "WORKFLOW-PERMISSIONS"),
        Fixer("keep_zizmor", keep_zizmor, "zizmor kept in pre-commit and CI", network=True),
    ),
)
