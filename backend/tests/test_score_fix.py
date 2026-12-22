"""K12 (ion-repo#T-195): `ion repo score --fix`, score, fix, score again. The network is
faked."""

import json
from pathlib import Path

import pytest

from ion_score.cli import EXIT_FAILURE, EXIT_OK, main
from tests.fix_repos import git, make, offline  # noqa: F401 (the fixture)


def test_score_fix_scores_fixes_and_scores_again(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make(tmp_path, {"a.ts": "// @ts-ignore\nconst x = 1\n", "README.md": "# a\n"})

    assert main(["grade", str(root), "--fix"]) == EXIT_OK

    out = capsys.readouterr().out
    first, _, again = out.partition("Score again, on ion-repo/fix-")
    assert "TS-EXPECT-ERROR" in first and "TS-EXPECT-ERROR" not in again
    assert "/100" in again
    assert git(root, "status", "--porcelain") == ""


def test_score_fix_json_gives_both_scores(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make(tmp_path, {"a.ts": "// @ts-ignore\nconst x = 1\n"})

    assert main(["grade", str(root), "--fix", "--json"]) == EXIT_OK

    report = json.loads(capsys.readouterr().out)
    assert report["after"] > report["before"] and report["branch"].startswith("ion-repo/fix-")


@pytest.mark.parametrize("option", [["--badge"], ["--roadmap"], ["--rule", "README"]])
def test_score_fix_goes_with_no_other_view(
    tmp_path: Path, option: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    root = make(tmp_path, {"README.md": "# a\n"})

    assert main(["grade", str(root), "--fix", *option]) == EXIT_FAILURE
    assert f"--fix does not go with {option[0]}" in capsys.readouterr().err
