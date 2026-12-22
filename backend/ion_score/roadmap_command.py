"""`--roadmap` and its options, beside `cli.py`: which form of the planned roadmap is written."""

import argparse
from collections.abc import Callable
from pathlib import Path
from typing import TextIO

from ion_score import agents_file, roadmap, roadmap_issues, roadmap_plan, roadmap_render
from ion_score.score import Report
from ion_score.shell import IonError

# Options that ask for the roadmap on their own, without `--roadmap`.
ROADMAP_FLAGS = ("for_claude", "budget", "write_issues", "write_agents")


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--for-claude",
        action="store_true",
        help="the roadmap's context packs, token-counted (with --json: as JSON)",
    )
    parser.add_argument(
        "--budget", metavar="DURATION", help="the best set of items for a session (2h, 90m)"
    )
    parser.add_argument(
        "--write-issues",
        action="store_true",
        help="the items as GitHub or GitLab issues, shown first, written on your yes",
    )
    parser.add_argument(
        "--write-agents",
        action="store_true",
        help=f"the roadmap as {agents_file.AGENTS_ROADMAP_PATH}, for any coding agent",
    )
    parser.add_argument("--yes", action="store_true", help="with --write-issues: do not ask")
    parser.add_argument(
        "--dry-run", action="store_true", help="with --write-issues: show them, write nothing"
    )


def wanted(arguments: argparse.Namespace) -> bool:
    return arguments.roadmap or any(getattr(arguments, flag, None) for flag in ROADMAP_FLAGS)


def run(
    arguments: argparse.Namespace,
    root: Path,
    report: Report,
    out: TextIO,
    ask: Callable[[str], str] | None,
) -> None:
    def write(lines: list[str]) -> None:
        out.write("".join(f"{line}\n" for line in lines))
        out.flush()

    writes = arguments.write or arguments.write_issues or arguments.write_agents
    if writes and arguments.budget:
        raise IonError("--budget chooses what to read: not with --write…")
    if arguments.dry_run and not arguments.write_issues:
        raise IonError("--dry-run goes with --write-issues")
    if arguments.write:
        written = roadmap.write_tickets(root, report)
        where = roadmap.destination(root)
        write([f"{len(written)} ticket(s) written in {where}: {', '.join(written)}"])
    if arguments.write_agents:
        path = agents_file.write(root, roadmap_plan.build(report))
        write([f"written: {path} (name it in AGENTS.md or CLAUDE.md)"])
    if arguments.write_issues:
        plan = roadmap_plan.build(report)
        roadmap_issues.publish(root, plan, write, ask, yes=arguments.yes, dry_run=arguments.dry_run)
    elif not arguments.write_agents:
        write(_shown(arguments, report))


def _shown(arguments: argparse.Namespace, report: Report) -> list[str]:
    budget = roadmap_plan.minutes_of(arguments.budget) if arguments.budget else None
    if not (arguments.json or arguments.for_claude):
        return roadmap.screen(report, budget)
    plan = roadmap_plan.build(report)
    items, left = (list(plan.items), []) if budget is None else roadmap_plan.within(plan, budget)
    if arguments.json:
        return [roadmap_render.as_json(plan, items, left, budget)]
    return roadmap_render.for_claude(plan, items, left, budget)
