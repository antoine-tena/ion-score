"""What a run of `ion repo fix` did: each converter's outcome, the score before and after, as
the summary panel and as `--json`."""

import json
import re
from dataclasses import asdict, dataclass

# The version of the `--json` output; it only goes up when a field changes meaning or leaves.
SCHEMA = 1
FIXED, PARTIAL, REVERTED, UNCHANGED = "fixed", "partial", "reverted", "unchanged"
CLOSED = "closed by an earlier converter"
# A commit of `ion repo fix`: a branch holding only these is updated rather than doubled.
FIX_SUBJECT = re.compile(r"^fix\([A-Z0-9-]+\): ")


@dataclass(frozen=True)
class Outcome:
    rule: str
    status: str  # fixed, partial (committed, a gap left), reverted, unchanged
    files: tuple[str, ...] = ()
    note: str = ""
    points: int | None = None  # what the commit added to the score
    safety: str = ""  # safe or unsafe, as ruff marks its fixes
    tool: str = ""  # the tool laid to keep the rule closed (ruff, zizmor)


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
        f"{_name(found)}: {found.status}{_points(found)}{_note(found)}" for found in report.outcomes
    ]
    lines.append(
        f"score: {report.before} → {report.after} (ion repo score for what is left to judgment)"
    )
    if report.unverified:
        lines.append(f"{report.unverified}: read each commit before merging")
    lines += [f"not judging: {reason}" for reason in report.not_judging]
    return lines


def _name(outcome: Outcome) -> str:
    return f"{outcome.rule}, kept by {outcome.tool}" if outcome.tool else outcome.rule


def _note(outcome: Outcome) -> str:
    unsafe = outcome.safety == "unsafe" and outcome.status in (FIXED, PARTIAL)
    notes = [outcome.note, "unsafe: read its diff" if unsafe else ""]
    said = "; ".join(note for note in notes if note)
    return f" ({said})" if said else ""


def _points(outcome: Outcome) -> str:
    return "" if outcome.points is None else f" {outcome.points:+d}"
