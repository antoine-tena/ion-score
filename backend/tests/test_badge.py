"""The score to show: its badge, live or frozen, and a report that fits a screenshot."""

import json
import re
import subprocess
from pathlib import Path

import pytest

from ion_score import badge, cli, header, score, ui


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "app.py").write_text("x = 1  # noqa\n")
    return tmp_path


@pytest.mark.parametrize(
    ("value", "color"),
    [
        (0, "red"),
        (49, "red"),
        (50, "orange"),
        (89, "orange"),
        (90, "brightgreen"),
        (100, "brightgreen"),
        (None, "lightgrey"),
    ],
)
def test_the_badge_colour_follows_lighthouse_bands(value: int | None, color: str) -> None:
    assert f"-{color})" in badge.static_markdown(value)
    assert json.loads(badge.endpoint_json(value))["color"] == color


def test_badge_json_is_what_a_shields_endpoint_reads(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert cli.main(["grade", str(repo), "--badge", "--json"]) == cli.EXIT_OK

    payload = json.loads(capsys.readouterr().out)
    expected = score.score_repo(repo).score
    assert payload == {
        "schemaVersion": 1,
        "label": "ion score",
        "message": f"{expected}/100",
        "color": badge.BADGE_COLORS[badge.band(expected)],
    }


def test_the_live_badge_reads_its_json_at_the_address(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    address = "https://example.org/score.json"

    assert cli.main(["grade", str(repo), "--badge", "--endpoint", address]) == cli.EXIT_OK

    out = capsys.readouterr().out
    assert "img.shields.io/endpoint?url=https%3A%2F%2Fexample.org%2Fscore.json)" in out


@pytest.mark.parametrize(
    "options", [["--endpoint", "https://example.org/s.json"], ["--badge", "--endpoint", "s.json"]]
)
def test_an_endpoint_needs_a_badge_and_an_https_address(repo: Path, options: list[str]) -> None:
    assert cli.main(["grade", str(repo), *options]) == cli.EXIT_FAILURE


def test_a_terminal_draws_the_score_large_and_the_report_fits_80_columns(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(ui, "is_styled", lambda stream=None: True)
    report = score.score_repo(repo)

    lines = "\n".join(score.screen(report, every=True)).split("\n")

    visible = [re.sub(r"\033\[[0-9;]*m", "", line) for line in lines]
    assert any("▀" in line and "ion repo score" not in line for line in visible[:4])
    assert f"{report.score}/100" in visible[2]
    too_wide = [line for line in visible if len(line) > header.SCREEN_COLUMNS]
    # A lone address or path stays whole.
    assert all(len(line.split()) <= 2 for line in too_wide), too_wide


def test_outside_a_terminal_the_score_is_words(repo: Path) -> None:
    report = score.score_repo(repo)

    lines = score.screen(report)

    assert lines[0] == f"\n  ion repo score  {report.score}/100"
    assert not any("▀" in line or "█" in line for line in lines)
