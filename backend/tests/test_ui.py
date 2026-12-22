"""Messages outside a styled terminal stay bare words: no mark a screen reader spells out."""

import pytest

from ion_score import ui


def test_a_plain_closing_line_and_error_carry_no_mark(capsys: pytest.CaptureFixture[str]) -> None:
    ui.success("Checks done")
    ui.error("no folder x")

    captured = capsys.readouterr()
    assert captured.out == "\nChecks done\n"
    assert captured.err == "ion-repo: no folder x\n"


def test_a_styled_closing_line_keeps_its_mark(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(ui, "is_styled", lambda stream=None: True)

    ui.success("Checks done")

    assert "✓" in capsys.readouterr().out
