"""The options of `ion repo fix` (ion-repo#T-176): several rules, `--skip`, a verified dry run.
The network is faked."""

import subprocess
from pathlib import Path

import pytest

from ion_score import checks, fix
from ion_score.cli import EXIT_FAILURE, EXIT_OK, main
from ion_score.fixers import containers, resolve
from ion_score.shell import IonError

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


def rules_of(root: Path, branch: str) -> set[str]:
    subjects = git(root, "log", "--format=%s", f"main..{branch}").splitlines()
    return {subject.split("(")[1].split(")")[0] for subject in subjects}


def fix_branch(root: Path) -> str:
    return git(root, "branch", "--list", "ion-repo/*", "--format=%(refname:short)").strip()


def test_several_rules_are_named_repeated_or_comma_separated(tmp_path: Path) -> None:
    root = make(tmp_path / "repo")
    named = ["TS-EXPECT-ERROR,NO-TRACKED-ENV", "no-obsolete-backports"]

    assert main(["fix", str(root), "--rule", named[0], "--rule", named[1]]) == EXIT_OK

    assert rules_of(root, fix_branch(root)) == {
        "TS-EXPECT-ERROR",
        "NO-TRACKED-ENV",
        "NO-OBSOLETE-BACKPORTS",
    }


def test_a_skipped_rule_is_left_out_even_when_brought_into_play(tmp_path: Path) -> None:
    root = make(tmp_path / "repo")

    report = fix.run(root, skip=["NO-TRACKED-ENV", "CI-PRESENT", "DEPENDENCY-UPDATES"])

    ran = {outcome.rule for outcome in report.outcomes}
    assert "TS-EXPECT-ERROR" in ran
    assert not ran & {"NO-TRACKED-ENV", "CI-PRESENT", "DEPENDENCY-UPDATES"}
    assert git(root, "ls-files", ".env").strip() == ".env"


@pytest.mark.parametrize("option", ["--rule", "--skip"])
def test_an_unknown_rule_is_refused_before_anything_runs(
    tmp_path: Path, option: str, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make(tmp_path / "repo")

    assert main(["fix", str(root), option, "NOT-A-RULE"]) == EXIT_FAILURE

    assert "no rule NOT-A-RULE" in capsys.readouterr().err
    assert fix_branch(root) == ""


def red_after_the_env_is_untracked(root: Path, check: checks.Check) -> checks.Result:
    tracked = git(root, "ls-files", ".env").strip()
    return checks.Result(check, checks.GREEN if tracked else checks.RED, "no .env\n")


def test_a_verified_dry_run_judges_each_converter_and_writes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make(tmp_path / "repo")
    check = checks.Check(("true",))
    monkeypatch.setattr(checks, "find", lambda root: [check])
    monkeypatch.setattr(checks, "run", red_after_the_env_is_untracked)
    before = git(root, "for-each-ref")

    assert main(["fix", str(root), "--dry-run", "--verify"]) == EXIT_OK

    out = capsys.readouterr().out
    assert "NO-TRACKED-ENV: reverted" in out and "a run would set it aside" in out
    assert "TS-EXPECT-ERROR: fixed" in out and "+// @ts-expect-error" in out
    assert "nothing written" in out
    assert git(root, "for-each-ref") == before
    assert git(root, "status", "--porcelain") == ""
    assert not (root / ".git" / "ion-score").exists()


def test_a_dry_run_without_verify_runs_no_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make(tmp_path / "repo")

    def never(root: Path) -> list[checks.Check]:
        raise AssertionError("no check in a plain dry run")

    monkeypatch.setattr(checks, "find", never)

    report = fix.run(root, dry_run=True)

    assert report.dry_run and report.branch == ""
    assert report.before is not None and report.after is not None and report.after > report.before


def test_verify_without_dry_run_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["fix", str(make(tmp_path / "repo")), "--verify"]) == EXIT_FAILURE
    assert "--verify goes with --dry-run" in capsys.readouterr().err


def test_fix_still_takes_one_rule_as_a_string(tmp_path: Path) -> None:
    """ion-repo's callers (kiln-bot, `ion repo adopt`) pass `only` as one ID."""
    root = make(tmp_path / "repo")

    outcomes = fix.fix(root, only="TS-EXPECT-ERROR")

    assert [outcome.rule for outcome in outcomes] == ["TS-EXPECT-ERROR"]
    with pytest.raises(IonError, match="did you mean"):
        fix.fix(root, only="EXPECT-ERROR")
