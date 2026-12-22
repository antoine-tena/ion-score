"""`--write-issues` against a stubbed `gh` or `glab` put first on the PATH: nothing leaves the
machine."""

import io
import json
import os
import sys
from pathlib import Path

import pytest

from ion_score import cli, forge_issues
from ion_score.shell import IonError
from tests.roadmap_repos import QUERY, SHOP, make

# A small gap with nothing to decide: what a newcomer can take.
NOTED = {**SHOP, "app.py": "import os  # noqa\n"}
GITHUB_ORIGIN = "git@github.com:acme/shop.git"
GITLAB_ORIGIN = "https://gitlab.example.com/acme/shop.git"
STUB = """#!{python}
import json, sys
from pathlib import Path
here = Path(__file__).parent
arguments = sys.argv[1:]
stdin = sys.stdin.read() if "-" in arguments else ""
with (here / "calls.jsonl").open("a") as log:
    log.write(json.dumps([Path(__file__).name, arguments, stdin]) + "\\n")
answers = json.loads((here / "answers.json").read_text())
line = " ".join(arguments)
found = [answer for start, answer in answers.items() if line.startswith(start)]
print(found[0] if found else "https://forge.example/issues/1")
"""


@pytest.fixture
def forge(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    folder = tmp_path_factory.mktemp("bin")
    for name in ("gh", "glab"):
        (folder / name).write_text(STUB.format(python=sys.executable))
        (folder / name).chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")
    return folder


def github_answers(forge: Path, visibility: str = "PUBLIC", issues: str = "[]") -> None:
    answers = {
        "repo view": json.dumps({"visibility": visibility}),
        "issue list": issues,
        "label list": '[{"name": "good first issue"}]',
    }
    (forge / "answers.json").write_text(json.dumps(answers))


def calls(forge: Path, start: str) -> list[tuple[list[str], str]]:
    lines = (forge / "calls.jsonl").read_text().splitlines()
    found = [json.loads(line) for line in lines]
    return [(args, stdin) for _, args, stdin in found if " ".join(args).startswith(start)]


def run(root: Path, *options: str, answer: str | None = None) -> tuple[str, list[str]]:
    arguments = cli.build_parser().parse_args(["grade", str(root), "--write-issues", *options])
    out, asked = io.StringIO(), []

    def ask(question: str) -> str:
        asked.append(question)
        return answer or ""

    cli.run_score(arguments, None if answer is None else ask, out)
    return out.getvalue(), asked


@pytest.mark.parametrize("options", [(), ("--dry-run",), ("--dry-run", "--yes")])
def test_without_a_yes_the_issues_are_shown_and_nothing_is_written(
    tmp_path: Path, forge: Path, options: tuple[str, ...]
) -> None:
    github_answers(forge)

    text, _ = run(make(tmp_path, NOTED, GITHUB_ORIGIN), *options)

    assert "1 issue(s) to create on github (public: anyone will read them)" in text
    assert "labels: ion-score, rule:NOQA-CODES, good first issue" in text
    assert "## Where to look\n- `app.py:1`" in text and "import os" not in text
    assert calls(forge, "issue create") == [] and calls(forge, "label create") == []


def test_no_keeps_the_forge_as_it_was(tmp_path: Path, forge: Path) -> None:
    github_answers(forge)

    text, asked = run(make(tmp_path, NOTED, GITHUB_ORIGIN), answer="n")

    assert asked == ["Create 1 issue(s) on github? [y/N] "] and "Nothing written." in text
    assert calls(forge, "issue create") == []


def test_yes_creates_labelled_issues_with_the_body_shown(tmp_path: Path, forge: Path) -> None:
    github_answers(forge)

    text, _ = run(make(tmp_path, NOTED, GITHUB_ORIGIN), answer="y")

    ((arguments, body),) = calls(forge, "issue create")
    assert "rule:NOQA-CODES" in arguments and "good first issue" in arguments
    assert "grid rule `NOQA-CODES`" in body and body in text
    created = [args[2] for args, _ in calls(forge, "label create")]
    assert created == ["ion-score", "rule:NOQA-CODES"]
    assert "created: NOQA-CODES https://forge.example/issues/1" in text


def test_a_public_repo_never_publishes_its_flaws(tmp_path: Path, forge: Path) -> None:
    github_answers(forge)

    text, _ = run(make(tmp_path, {**SHOP, "db.py": QUERY}, GITHUB_ORIGIN), "--yes")

    assert "kept out, a public repo does not publish its flaws: SQL-PARAMETERS" in text
    assert all("SQL" not in body for _, body in calls(forge, "issue create"))


def test_a_private_repo_gets_every_gap(tmp_path: Path, forge: Path) -> None:
    github_answers(forge, "PRIVATE")

    text, _ = run(make(tmp_path, {**NOTED, "db.py": QUERY}, GITHUB_ORIGIN), "--yes")

    assert len(calls(forge, "issue create")) == 2
    # Outside contributors cannot reach a private repo.
    assert "good first issue" not in text


def test_a_rule_with_an_issue_is_not_opened_twice(tmp_path: Path, forge: Path) -> None:
    body = "Found by ion-score, grid rule `BARE-EXCEPT`."
    github_answers(forge, issues=json.dumps([{"body": body, "labels": [], "state": "CLOSED"}]))

    text, _ = run(make(tmp_path, SHOP, GITHUB_ORIGIN), "--yes")

    assert "already have an issue: BARE-EXCEPT" in text
    assert calls(forge, "issue create") == []


def test_good_first_issues_stop_at_a_small_stock(tmp_path: Path, forge: Path) -> None:
    taken = {"body": "", "labels": [{"name": "good first issue"}], "state": "OPEN"}
    github_answers(forge, issues=json.dumps([taken] * 3))

    text, _ = run(make(tmp_path, NOTED, GITHUB_ORIGIN))

    assert "labels: ion-score, rule:NOQA-CODES\n" in text


def test_gitlab_takes_the_issues_through_glab(tmp_path: Path, forge: Path) -> None:
    answers = {
        "api projects/:fullpath/issues": "[]",
        "api --method POST": '{"web_url": "https://gitlab.example.com/acme/shop/-/issues/1"}',
        "api projects/:fullpath": '{"visibility": "public"}',
    }
    (forge / "answers.json").write_text(json.dumps(answers))

    text, _ = run(make(tmp_path, NOTED, GITLAB_ORIGIN), "--yes")

    ((arguments, _),) = calls(forge, "api --method POST")
    assert "labels=ion-score,rule:NOQA-CODES,good first issue" in arguments
    assert "created: NOQA-CODES https://gitlab.example.com/acme/shop/-/issues/1" in text


@pytest.mark.parametrize("origin", ["git@git.sr.ht:~acme/shop", "/srv/git/shop.git"])
def test_another_forge_is_refused(tmp_path: Path, origin: str) -> None:
    with pytest.raises(IonError, match="neither GitHub nor GitLab"):
        forge_issues.detect(make(tmp_path, SHOP, origin))
