"""`ion repo fix --pr`: the fix branch pushed to `origin` and a pull request opened for it, its
body the score before and after and the why of each commit (the base of ion-repo-bot's).

The pull request goes against the branch the fix started from, which `origin` must already hold:
never a commit the user had not pushed. A fix branch already on `origin` is replaced only when
it holds nothing but `ion repo fix` commits, and its open pull request is updated.
"""

import re
import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from ion_score.shell import INSTALL_HINTS, IonError

REMOTE = "origin"
NETWORK_TIMEOUT_SECONDS = 120
# A commit of `ion repo fix`: a branch holding only these is updated rather than doubled.
FIX_SUBJECT = re.compile(r"^fix\([A-Z0-9-]+\): ")
STANDARD_URL = "https://github.com/antoine-tena/ion-repo/blob/develop/docs/reference.md"
INTRO = (
    f"Each commit closes a rule of [the Ion standard]({STANDARD_URL}), proven: its rule passes"
    " again and no other rule turned red; the repo's own checks judged it where the commit says"
    " `Checked:`, none could where it says `unverified`."
)
POINTS = re.compile(r"^Score: .*$", re.MULTILINE)


@dataclass(frozen=True)
class Commit:
    subject: str
    body: str


def body(
    before: int | None,
    after: int | None,
    commits: Sequence[Commit],
    left: Sequence[str] = (),
    *,
    with_points: bool = True,
) -> str:
    """The description, in Markdown. `left`: what a person still has to do. `with_points` false
    when commits were left out, their points no longer adding up."""
    delta = f" ({after - before:+d})" if before is not None and after is not None else ""
    lines = [f"## ion repo score: {before} → {after}{delta}", "", INTRO, "", "### Commits"]
    for commit in commits:
        why = commit.body.split("\n\n", 1)[0].replace("\n", " ")
        points = POINTS.search(commit.body)
        shown = f" · {points.group(0)}" if points and with_points else ""
        lines.append(f"- **{commit.subject}**{shown}")
        if why and not why.startswith(("Score:", "Checked:", "unverified")):
            lines.append(f"  {why}")
    if left:
        lines += ["", "### Left for a person", *(f"- {note}" for note in left)]
    return "\n".join(lines) + "\n"


def base_branch(root: Path) -> str:
    """The branch the pull request goes against, checked before any converter runs: `gh` there,
    a branch checked out, `origin` holding all of it."""
    if shutil.which("gh") is None:
        raise IonError(f"--pr needs gh: {INSTALL_HINTS['gh']}")
    if _run(root, "git", "remote", "get-url", REMOTE).returncode != 0:
        raise IonError(f"--pr needs a remote named {REMOTE}")
    branch = _run(root, "git", "symbolic-ref", "--short", "-q", "HEAD").stdout.strip()
    if not branch:
        raise IonError("--pr needs a branch checked out: HEAD is detached")
    if not _remote_head(root, branch):
        raise IonError(f"--pr: {branch} is not on {REMOTE}, push it first")
    _output(root, "git", "fetch", "-q", REMOTE, branch)
    count = _output(root, "git", "rev-list", "--count", "FETCH_HEAD..HEAD")
    if count != "0":
        raise IonError(
            f"--pr: {branch} holds {count} commit(s) not on {REMOTE}, which the pull request"
            f" would publish: push them first"
        )
    return branch


def commits(root: Path, branch: str) -> list[Commit]:
    """The commits `branch` adds to the branch checked out, oldest first."""
    log = _output(root, "git", "log", "--reverse", "--format=%s%x1f%b%x1e", f"HEAD..{branch}")
    return [
        Commit(subject.strip(), text.strip())
        for entry in log.split("\x1e")
        if entry.strip()
        for subject, _, text in [entry.partition("\x1f")]
    ]


def publish(root: Path, base: str, branch: str, title: str, description: str) -> str:
    """Pushes `branch` and opens its pull request against `base`, or updates the one open;
    returns its URL."""
    _push(root, branch)
    found = _output(
        root, "gh", "pr", "list", "--head", branch, "--state", "open",
        "--json", "url", "--jq", ".[0].url // empty",
    )  # fmt: skip
    if found:
        _output(root, "gh", "pr", "edit", found, "--body-file", "-", stdin=description)
        return found
    created = _output(
        root, "gh", "pr", "create", "--head", branch, "--base", base,
        "--title", title, "--body-file", "-", stdin=description,
    )  # fmt: skip
    return created.splitlines()[-1] if created else ""


def _push(root: Path, branch: str) -> None:
    theirs = _remote_head(root, branch)
    lease: list[str] = []
    if theirs:
        _output(root, "git", "fetch", "-q", REMOTE, branch)
        subjects = _output(root, "git", "log", "--format=%s", f"HEAD..{theirs}").splitlines()
        if foreign := [subject for subject in subjects if not FIX_SUBJECT.match(subject)]:
            raise IonError(
                f"{REMOTE}/{branch} holds commits ion repo fix did not write ({foreign[0]}):"
                " merge or delete it, then run again"
            )
        # The branch was started again from the last commit: replaced only if still as read.
        lease = [f"--force-with-lease={branch}:{theirs}"]
    _output(root, "git", "push", "-q", *lease, REMOTE, f"{branch}:{branch}")


def _remote_head(root: Path, branch: str) -> str:
    """The commit of `branch` on `origin`; "" when it has none."""
    listed = _output(root, "git", "ls-remote", REMOTE, f"refs/heads/{branch}")
    return listed.split()[0] if listed else ""


def _output(root: Path, *command: str, stdin: str | None = None) -> str:
    done = _run(root, *command, stdin=stdin)
    if done.returncode != 0:
        said = done.stderr.strip() or done.stdout.strip()
        raise IonError(f"`{' '.join(command[:3])}` failed: {said}")
    return done.stdout.strip()


def _run(root: Path, *command: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command,
            cwd=root,
            input=stdin,
            capture_output=True,
            text=True,
            timeout=NETWORK_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired as expired:
        raise IonError(f"`{' '.join(command[:3])}` timed out") from expired
