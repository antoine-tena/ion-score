"""A repo for the tests of `ion repo fix`'s options, the network faked."""

import subprocess
from pathlib import Path

import pytest

from ion_score import checks, fix
from ion_score.fixers import containers, resolve

# Three gaps a script closes: two need no network, one is a `.ts` comment.
FILES = {
    "a.ts": "// @ts-ignore\nconst x = 1\n",
    "requirements.txt": "flask==3.1\ntyping==3.7.4.3\n",
    ".env": "A=1\n",
    ".github/dependabot.yml": "version: 2\nupdates:\n  - package-ecosystem: npm\n"
    "    directory: /\n",
}


@pytest.fixture(autouse=True)
def offline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(resolve, "commit_of", lambda repo, ref: "b" * 40)
    monkeypatch.setattr(resolve, "exact_version", lambda repo, sha: "v4.2.2")
    monkeypatch.setattr(resolve, "latest_release", lambda repo, major=None: "v4.2.0")
    monkeypatch.setattr(resolve, "image_digest", lambda image: "sha256:" + "a" * 64)
    monkeypatch.setattr(containers, "_podman_ready", lambda: False)
    monkeypatch.setattr(checks, "image_builds", lambda root, changed: [])
    monkeypatch.setattr(checks, "find", lambda root: [])
    monkeypatch.setattr(fix, "KEEPERS", ())  # tests/test_keepers.py


def git(root: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", *arguments], cwd=root, capture_output=True, text=True, check=True
    ).stdout


def make(root: Path, files: dict[str, str] = FILES) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    git(root, "init", "-q", "-b", "main")
    for name, content in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(content)
    git(root, "add", "--all")
    git(root, "commit", "-q", "-m", "start")
    return root
