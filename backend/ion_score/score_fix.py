"""`ion repo score --fix`: score, fix, score again, in one go (ion-repo#T-195)."""

import contextlib
import sys
from pathlib import Path
from typing import TextIO

from ion_score import fix, score
from ion_score.fix_report import as_json


def run(root: Path, before: score.Report, out: TextIO, *, every: bool, machine: bool) -> None:
    """`machine`: the fix report alone on `out`, its `before` and `after` the two scores."""
    if not machine:
        _write(out, score.screen(before, every=every))
    with contextlib.redirect_stdout(sys.stderr) if machine else contextlib.nullcontext():
        result = fix.run(root)
    if machine:
        _write(out, [as_json(result)])
        return
    if not result.branch:
        return
    with fix.scratch_worktree(root, "--detach", ref=result.branch) as copy:
        after = score.score_repo(copy)
    heading = f"\n  Score again, on {result.branch} (merge it to keep what it closed):"
    _write(out, [heading, *score.screen(after, every=every)])


def _write(out: TextIO, lines: list[str]) -> None:
    out.write("".join(f"{line}\n" for line in lines))
    out.flush()
