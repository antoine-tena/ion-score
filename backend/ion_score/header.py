"""The head of the score's report, made to be screenshotted: the score drawn large in a
terminal, one line of words elsewhere, and every sentence wrapped within 80 columns."""

import textwrap

from ion_score import badge, ui

SCREEN_COLUMNS = 80
# Three rows of half blocks per digit.
DIGITS = {
    "0": ("█▀█", "█ █", "▀▀▀"),
    "1": ("▀█ ", " █ ", "▀▀▀"),
    "2": ("▀▀█", "█▀▀", "▀▀▀"),
    "3": ("▀▀█", " ▀█", "▀▀▀"),
    "4": ("█ █", "▀▀█", "  ▀"),
    "5": ("█▀▀", "▀▀█", "▀▀▀"),
    "6": ("█▀▀", "█▀█", "▀▀▀"),
    "7": ("▀▀█", "  █", "  ▀"),
    "8": ("█▀█", "█▀█", "▀▀▀"),
    "9": ("█▀█", "▀▀█", "▀▀▀"),
}
DIGIT_ROWS = 3


def head(score: int | None, met: str) -> list[str]:
    """`met`: how many of the rules that apply pass, said under the score."""
    title = ui.paint("ion repo score", ui.FIRE, bold=True)
    color = badge.TERMINAL_COLORS[badge.band(score)]
    value = "n/a" if score is None else f"{score}/100"
    shown = ui.paint(value, color, bold=True)
    if score is None or not ui.is_styled():
        return [f"\n  {title}  {shown}", ui.paint(f"  {met}", ui.STONE)]
    drawn = [
        ui.paint(" ".join(DIGITS[digit][row] for digit in str(score)), color, bold=True)
        for row in range(DIGIT_ROWS)
    ]
    beside = (title, shown, ui.paint(met, ui.STONE))
    return ["", *(f"  {digits}   {text}" for digits, text in zip(drawn, beside, strict=True))]


def wrapped(
    text: str, color: ui.Color | None = None, *, indent: int = 2, hanging: int = 0
) -> list[str]:
    """`text` on lines of 80 columns at most, indented; a word longer than that (an address, a
    path) keeps its own line, whole, so that it stays one click or one copy."""
    lines = textwrap.wrap(
        text,
        SCREEN_COLUMNS,
        initial_indent=" " * indent,
        subsequent_indent=" " * (indent + hanging),
        break_long_words=False,
        break_on_hyphens=False,
    )
    return [ui.paint(line, color) for line in lines]
