"""Issues of the repo's forge, through its own command (`gh` on GitHub, `glab` on GitLab): the
only door of `--write-issues` to the network, so that tests put a stub in its place."""

import json
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from ion_score.shell import IonError

GITHUB, GITLAB = "github", "gitlab"
TOOLS = {GITHUB: "gh", GITLAB: "glab"}
FORGE_TIMEOUT_SECONDS = 60
GITHUB_ISSUE_MAX_COUNT = 1000
GITLAB_PAGE_SIZE = 100
LABEL_COLOR = "d93f0b"


@dataclass(frozen=True)
class ForgeIssue:
    body: str
    labels: tuple[str, ...]
    is_open: bool


def detect(root: Path) -> str:
    """The forge `origin` points to."""
    url = _call(["git", "remote", "get-url", "origin"], root).strip()
    # `git@host:owner/repo` is not a URL: its host is between `@` and `:`.
    host = urlsplit(url).hostname if "://" in url else url.split("@")[-1].split(":")[0]
    if host == "github.com":
        return GITHUB
    if host and "gitlab" in host:
        return GITLAB
    raise IonError(f"--write-issues: origin is neither GitHub nor GitLab ({host or 'no host'})")


def is_public(forge: str, root: Path) -> bool:
    if forge == GITHUB:
        answer = json.loads(_call(["gh", "repo", "view", "--json", "visibility"], root))
    else:
        answer = json.loads(_call(["glab", "api", "projects/:fullpath"], root))
    # Unknown is public: a flaw is never published on a doubt.
    return str(answer.get("visibility", "public")).lower() not in ("private", "internal")


def existing(forge: str, root: Path) -> list[ForgeIssue]:
    """The issues the repo already has, closed ones included."""
    if forge == GITHUB:
        command = ["gh", "issue", "list", "--state", "all", "--json", "body,labels,state"]
        listed = json.loads(_call([*command, "--limit", str(GITHUB_ISSUE_MAX_COUNT)], root))
        return [
            ForgeIssue(
                str(found.get("body") or ""),
                tuple(label["name"] for label in found.get("labels", [])),
                found.get("state") == "OPEN",
            )
            for found in listed
        ]
    return [
        ForgeIssue(
            str(found.get("description") or ""),
            tuple(found.get("labels", [])),
            found.get("state") == "opened",
        )
        for found in _gitlab_issues(root)
    ]


def _gitlab_issues(root: Path) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    page, full = 1, True
    while full:
        query = f"projects/:fullpath/issues?per_page={GITLAB_PAGE_SIZE}&page={page}"
        listed = json.loads(_call(["glab", "api", query], root))
        found += listed
        page, full = page + 1, len(listed) == GITLAB_PAGE_SIZE
    return found


def create_labels(forge: str, root: Path, labels: Sequence[str]) -> None:
    """GitHub refuses an issue whose label does not exist; GitLab makes it on the way."""
    if forge != GITHUB:
        return
    listed = json.loads(_call(["gh", "label", "list", "--json", "name", "--limit", "1000"], root))
    # GitHub compares label names without their case.
    known = {label["name"].lower() for label in listed}
    for label in labels:
        if label.lower() not in known:
            _call(["gh", "label", "create", label, "--color", LABEL_COLOR], root)


def create(forge: str, root: Path, title: str, body: str, labels: Sequence[str]) -> str:
    """Opens the issue; returns its address."""
    if forge == GITHUB:
        flags = [flag for label in labels for flag in ("--label", label)]
        command = ["gh", "issue", "create", "--title", title, "--body-file", "-", *flags]
        return _call(command, root, stdin=body).strip()
    fields = (f"title={title}", f"description={body}", f"labels={','.join(labels)}")
    command = ["glab", "api", "--method", "POST", "projects/:fullpath/issues"]
    command += [part for field in fields for part in ("--raw-field", field)]
    return str(json.loads(_call(command, root)).get("web_url", ""))


def _call(command: list[str], root: Path, stdin: str | None = None) -> str:
    try:
        completed = subprocess.run(
            command,
            cwd=root,
            input=stdin,
            capture_output=True,
            text=True,
            timeout=FORGE_TIMEOUT_SECONDS,
            check=False,
        )
    except FileNotFoundError as error:
        raise IonError(f"`{command[0]}` is not installed") from error
    except subprocess.TimeoutExpired as error:
        raise IonError(f"`{' '.join(command[:3])}` did not answer") from error
    if completed.returncode != 0:
        raise IonError(f"`{' '.join(command[:3])}` failed: {completed.stderr.strip()}")
    return completed.stdout
