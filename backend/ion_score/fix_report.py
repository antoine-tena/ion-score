"""What a run of `ion repo fix` did: each converter's outcome, the score before and after, as
the summary panel and as `--json`."""

import json
from dataclasses import asdict, dataclass

# The version of the `--json` output; it only goes up when a field changes meaning or leaves.
SCHEMA = 1
FIXED, PARTIAL, REVERTED, UNCHANGED = "fixed", "partial", "reverted", "unchanged"
CLOSED = "closed by an earlier converter"


@dataclass(frozen=True)
class Outcome:
    rule: str
    status: str  # fixed, partial (committed, a gap left), reverted, unchanged
    files: tuple[str, ...] = ()
    note: str = ""
    points: int | None = None  # what the commit added to the score


@dataclass(frozen=True)
class FixReport:
    before: int | None
    after: int | None
    outcomes: tuple[Outcome, ...] = ()
    branch: str = ""  # "" when no branch remains: a dry run, or nothing committed
    dry_run: bool = False
    unverified: str = ""  # why no check of the repo judged the converters
    not_judging: tuple[str, ...] = ()
    pull_request: str = ""  # its URL, with `--pr`
    schema: int = SCHEMA


def as_json(report: FixReport) -> str:
    return json.dumps(asdict(report), indent=2, ensure_ascii=False)


def summary(report: FixReport) -> list[str]:
    """The lines of the panel that ends a run."""
    lines = [
        f"{found.rule}: {found.status}{_points(found)}{f' ({found.note})' if found.note else ''}"
        for found in report.outcomes
    ]
    lines.append(
        f"score: {report.before} → {report.after} (ion repo score for what is left to judgment)"
    )
    if report.unverified:
        lines.append(f"{report.unverified}: read each commit before merging")
    lines += [f"not judging: {reason}" for reason in report.not_judging]
    return lines


def _points(outcome: Outcome) -> str:
    return "" if outcome.points is None else f" {outcome.points:+d}"
