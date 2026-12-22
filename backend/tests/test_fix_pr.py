"""`ion repo fix --json` and `--pr` (ion-repo#T-176), on a local bare remote with a stubbed `gh`:
nothing leaves the machine."""

import json
import subprocess
from pathlib import Path

import pytest

from ion_score import show
from ion_score.cli import EXIT_FAILURE, EXIT_OK, main
from tests.fix_repos import FILES, git, make, offline  # noqa: F401 (the fixture)

GH = """#!/bin/sh
echo "$@" >> "{log}"
case "$2" in
  list) cat "{open}" 2>/dev/null || true ;;
  create) cat > "{body}"; echo https://example.test/pr/1 ;;
  edit) cat > "{body}" ;;
esac
"""


class Stub:
    def __init__(self, folder: Path) -> None:
        self.log, self.open, self.body = folder / "gh.log", folder / "gh.open", folder / "body.md"
        script = folder / "bin" / "gh"
        script.parent.mkdir(parents=True)
        script.write_text(GH.format(log=self.log, open=self.open, body=self.body))
        script.chmod(0o755)
        self.path = script.parent

    def calls(self) -> list[str]:
        return self.log.read_text().splitlines() if self.log.exists() else []


@pytest.fixture
def gh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Stub:
    stub = Stub(tmp_path / "stub")
    monkeypatch.setenv("PATH", str(stub.path), prepend=":")
    return stub


def published(tmp_path: Path, files: dict[str, str] = FILES) -> tuple[Path, Path]:
    """A repo whose `main` is on its remote, a bare one next to it."""
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    root = make(tmp_path / "repo", files)
    git(root, "remote", "add", "origin", str(remote))
    git(root, "push", "-q", "origin", "main")
    return root, remote


def fix_branches(repo: Path) -> list[str]:
    return git(repo, "branch", "--list", "ion-repo/*", "--format=%(refname:short)").split()


def test_json_alone_is_on_the_output(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make(tmp_path / "repo")

    assert main(["fix", str(root), "--json", "--rule", "TS-EXPECT-ERROR"]) == EXIT_OK

    captured = capsys.readouterr()
    report = json.loads(captured.out)
    assert report["schema"] == 1 and report["dry_run"] is False
    assert report["branch"] == fix_branches(root)[0]
    assert report["after"] > report["before"]
    assert report["outcomes"] == [
        {
            "rule": "TS-EXPECT-ERROR",
            "status": "fixed",
            "files": ["a.ts"],
            "note": "unverified: no check found",
            "points": report["after"] - report["before"],
            "safety": "safe",
            "tool": "",
        }
    ]
    assert "ion repo fix on" in captured.err


def test_json_of_a_dry_run_keeps_the_diff_off_the_output(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make(tmp_path / "repo")

    assert main(["fix", str(root), "--json", "--dry-run"]) == EXIT_OK

    captured = capsys.readouterr()
    report = json.loads(captured.out)
    assert report["dry_run"] is True and report["branch"] == ""
    assert "+// @ts-expect-error" in captured.err


def test_pr_pushes_the_branch_and_opens_a_pull_request(
    tmp_path: Path, gh: Stub, capsys: pytest.CaptureFixture[str]
) -> None:
    root, remote = published(tmp_path)

    assert main(["fix", str(root), "--pr", "--json", "--rule", "TS-EXPECT-ERROR"]) == EXIT_OK

    report = json.loads(capsys.readouterr().out)
    branch = fix_branches(root)[0]
    assert report["pull_request"] == "https://example.test/pr/1"
    assert git(remote, "rev-parse", branch) == git(root, "rev-parse", branch)
    created = next(call for call in gh.calls() if call.startswith("pr create"))
    assert f"--head {branch} --base main" in created
    body = gh.body.read_text()
    assert body.startswith(f"## ion repo score: {report['before']} → {report['after']} (+")
    assert "- **fix(TS-EXPECT-ERROR): " in body and " · Score: " in body
    assert f"  {show.find_rule('TS-EXPECT-ERROR').why}" in body


def test_a_second_run_updates_the_branch_and_its_open_pull_request(
    tmp_path: Path, gh: Stub
) -> None:
    root, remote = published(tmp_path)
    assert main(["fix", str(root), "--pr", "--rule", "TS-EXPECT-ERROR"]) == EXIT_OK
    gh.open.write_text("https://example.test/pr/1\n")

    assert main(["fix", str(root), "--pr", "--rule", "NO-TRACKED-ENV"]) == EXIT_OK

    branch = fix_branches(root)[0]
    assert git(remote, "rev-parse", branch) == git(root, "rev-parse", branch)
    assert any(call.startswith("pr edit https://example.test/pr/1") for call in gh.calls())
    assert sum(call.startswith("pr create") for call in gh.calls()) == 1
    assert "fix(NO-TRACKED-ENV)" in gh.body.read_text()


def test_pr_never_overwrites_commits_it_did_not_write(
    tmp_path: Path, gh: Stub, capsys: pytest.CaptureFixture[str]
) -> None:
    root, remote = published(tmp_path)
    assert main(["fix", str(root), "--pr", "--rule", "TS-EXPECT-ERROR"]) == EXIT_OK
    branch = fix_branches(root)[0]
    other = tmp_path / "other"
    subprocess.run(["git", "clone", "-q", "-b", branch, str(remote), str(other)], check=True)
    git(other, "commit", "-q", "--allow-empty", "-m", "docs: a person's note")
    git(other, "push", "-q", "origin", branch)
    theirs = git(remote, "rev-parse", branch)

    assert main(["fix", str(root), "--pr", "--rule", "NO-TRACKED-ENV"]) == EXIT_FAILURE

    assert "did not write (docs: a person's note)" in capsys.readouterr().err
    assert git(remote, "rev-parse", branch) == theirs


def test_pr_refuses_to_publish_unpushed_commits(
    tmp_path: Path, gh: Stub, capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = published(tmp_path)
    git(root, "commit", "-q", "--allow-empty", "-m", "feat: not pushed yet")

    assert main(["fix", str(root), "--pr"]) == EXIT_FAILURE

    assert "1 commit(s) not on origin" in capsys.readouterr().err
    assert fix_branches(root) == [] and gh.calls() == []


@pytest.mark.parametrize(
    ("command", "message"),
    [
        (["checkout", "-q", "--detach"], "HEAD is detached"),
        (["checkout", "-q", "-b", "feat/local"], "feat/local is not on origin"),
        (["remote", "remove", "origin"], "needs a remote named origin"),
    ],
)
def test_pr_says_what_is_missing_before_any_converter(
    tmp_path: Path, gh: Stub, command: list[str], message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    root, _ = published(tmp_path)
    git(root, *command)

    assert main(["fix", str(root), "--pr"]) == EXIT_FAILURE

    assert message in capsys.readouterr().err
    assert fix_branches(root) == []


def test_pr_with_nothing_committed_opens_nothing(tmp_path: Path, gh: Stub) -> None:
    root, remote = published(tmp_path, {"README.md": "# a\n"})

    assert main(["fix", str(root), "--pr", "--rule", "TS-EXPECT-ERROR"]) == EXIT_OK

    assert gh.calls() == []
    assert git(remote, "branch", "--list", "ion-repo/*") == ""


def test_pr_goes_with_a_real_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["fix", str(make(tmp_path / "repo")), "--pr", "--dry-run"]) == EXIT_FAILURE
    assert "not with --dry-run" in capsys.readouterr().err
