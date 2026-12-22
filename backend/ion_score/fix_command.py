"""`ion repo fix` as its command runs it: the run, then what the options ask of its report
(`--json` alone on the output, the progress on the error output; `--pr`)."""

import contextlib
import sys
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import TextIO

from ion_score import fix, pull_request, ui
from ion_score.fix_report import CLOSED, PARTIAL, REVERTED, UNCHANGED, FixReport, as_json
from ion_score.shell import IonError


def run(
    root: Path,
    out: TextIO,
    *,
    dry_run: bool = False,
    verify: bool = False,
    only: Sequence[str] = (),
    skip: Sequence[str] = (),
    machine: bool = False,
    open_pull_request: bool = False,
) -> None:
    """`machine`: the report as JSON on `out`."""
    if verify and not dry_run:
        raise IonError("--verify goes with --dry-run: a real run always verifies")
    if open_pull_request and dry_run:
        raise IonError("--pr pushes a branch: not with --dry-run")
    with contextlib.redirect_stdout(sys.stderr) if machine else contextlib.nullcontext():
        base = pull_request.base_branch(root) if open_pull_request else ""
        report = fix.run(root, dry_run=dry_run, verify=verify, only=only, skip=skip)
        if open_pull_request:
            report = _propose(root, base, report)
    if machine:
        out.write(f"{as_json(report)}\n")
        out.flush()


def _propose(root: Path, base: str, report: FixReport) -> FixReport:
    if not report.branch:
        ui.note("No pull request: nothing was committed.")
        return report
    description = pull_request.body(
        report.before,
        report.after,
        pull_request.commits(root, report.branch),
        left_for_a_person(report),
    )
    title = f"ion repo fix: score {report.before} → {report.after}"
    url = pull_request.publish(root, base, report.branch, title, description)
    ui.success(f"Pull request: {url}")
    return replace(report, pull_request=url)


def left_for_a_person(report: FixReport) -> list[str]:
    """The rules a run did not close, with why: set aside, unchanged, or closed in part."""
    return [
        f"`{found.rule}` {found.status}: {found.note}"
        for found in report.outcomes
        if found.status in (REVERTED, PARTIAL, UNCHANGED) and found.note and found.note != CLOSED
    ]
