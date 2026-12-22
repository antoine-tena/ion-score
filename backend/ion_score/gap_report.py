"""What the Ion standard does not know, told to ion-repo with the user's yes (ion-repo#T-38).

`ion repo score` ends with what it met that the standard does not cover (a stack, a known
package) and the rules that misfire (a waiver renewed again and again). In a terminal, it then
offers to tell ion-repo, showing exactly the lines that would leave: nothing else, never code,
paths or a private name (a package is only named when it is one of `NOTABLE_PACKAGES`). One issue
per gap, not per user: an open issue with the same title gets a 👍 instead. A "no" holds for the
repo; a line told once is not offered again (both in the repo's local git config, never
committed). Without `gh`, a prefilled issue link. A count is a signal, never a decision: a
practice enters the standard by the doctrine (maturity, sources), so a flood of reports cannot
poison it.
"""

import json
import shutil
import subprocess
import urllib.parse
from collections.abc import Callable
from pathlib import Path

from ion_score import ui
from ion_score.score import Report
from ion_score.versions import installed_version

ION_REPO_REPO = "antoine-tena/ion-repo"
CONSENT_KEY = "ion-score.report-gaps"
TOLD_KEY = "ion-score.reported-gap"
# Their names before the Ion family (kiln until 31 October 2026), still read.
LEGACY_CONSENT_KEY = "kiln.report-gaps"
LEGACY_TOLD_KEY = "kiln.reported-gap"
NEVER = "never"
GH_TIMEOUT = 20

Ask = Callable[[str], str]


def offer(root: Path, report: Report, ask: Ask | None) -> None:
    if ask is None or NEVER in (
        _git_config(root, CONSENT_KEY),
        _git_config(root, LEGACY_CONSENT_KEY),
    ):
        return
    told = {*_git_config_all(root, TOLD_KEY), *_git_config_all(root, LEGACY_TOLD_KEY)}
    # By title: a line told under a former wording stays told.
    told_titles = {title_of(line) for line in told}
    lines = [
        line for line in (*report.uncovered, *report.misfired) if title_of(line) not in told_titles
    ]
    if not lines:
        return
    ui.write_line(
        f"\n  {ui.paint('Tell ion-repo?', ui.FIRE, bold=True)} It opens an issue with this only:"
    )
    for line in lines:
        ui.write_line(ui.paint(f"    {line}", ui.STONE_LIGHT))
    reply = ask("  [y]es, [n]ot now, ne[v]er for this repo: ").strip().lower()
    if reply.startswith("v"):
        _set_git_config(root, CONSENT_KEY, NEVER)
        return
    if not reply.startswith("y"):
        return
    for line in lines:
        ui.success(tell(line))
        subprocess.run(["git", "config", "--add", TOLD_KEY, line], cwd=root, check=False)


def title_of(line: str) -> str:
    subject = line.split(":", 1)[0]
    kind = "misfire" if "waived again" in line else "gap"
    return f"Standard {kind}: {subject}"


def _former_title(title: str) -> str:
    """The title an issue opened before "the Ion standard" carries."""
    return title.replace("Standard ", "Grid ", 1)


def tell(line: str) -> str:
    """Opens the issue, or 👍 the open one with the same title; says what was done."""
    title = title_of(line)
    body = (
        f"{line}\n\nReported by `ion repo score` (ion-score {installed_version()}), "
        "with the user's yes."
    )
    if shutil.which("gh") is None:
        return f"{title}: open {issue_link(title, body)}"
    same = _open_issues(title, _former_title(title))
    if same is None:
        return f"{title}: open {issue_link(title, body)}"
    if same:
        number = same[0]
        _gh(
            "api",
            "-X",
            "POST",
            f"repos/{ION_REPO_REPO}/issues/{number}/reactions",
            "-f",
            "content=+1",
        )
        return f"{title}: 👍 on #{number}, already reported"
    created = _gh("issue", "create", "-R", ION_REPO_REPO, "--title", title, "--body", body)
    if created.returncode != 0:
        return f"{title}: open {issue_link(title, body)}"
    return f"{title}: {created.stdout.strip()}"


def _open_issues(*titles: str) -> list[int] | None:
    """The numbers of the open issues under one of `titles`; None when `gh` cannot say."""
    numbers: list[int] = []
    for title in titles:
        found = _gh(
            "issue",
            "list",
            "-R",
            ION_REPO_REPO,
            "--state",
            "open",
            "--search",
            f'in:title "{title}"',
            "--json",
            "number,title",
        )
        if found.returncode != 0:
            return None
        listed = json.loads(found.stdout or "[]")
        numbers += [issue["number"] for issue in listed if issue["title"] == title]
        if numbers:
            break
    return numbers


def issue_link(title: str, body: str) -> str:
    query = urllib.parse.urlencode({"title": title, "body": body})
    return f"https://github.com/{ION_REPO_REPO}/issues/new?{query}"


def _gh(*args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["gh", *args], capture_output=True, text=True, timeout=GH_TIMEOUT, check=False
        )
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(["gh", *args], 1, "", "timeout")


def _git_config(root: Path, key: str) -> str:
    return subprocess.run(
        ["git", "config", "--get", key], cwd=root, capture_output=True, text=True, check=False
    ).stdout.strip()


def _git_config_all(root: Path, key: str) -> list[str]:
    output = subprocess.run(
        ["git", "config", "--get-all", key], cwd=root, capture_output=True, text=True, check=False
    ).stdout
    return output.splitlines()


def _set_git_config(root: Path, key: str, value: str) -> None:
    subprocess.run(["git", "config", key, value], cwd=root, check=False)
