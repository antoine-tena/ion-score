"""Command-line interface: reads the arguments, calls the Ion standard, writes the result.

No computation here ([THIN-CLI]): the work lives in the other modules. ion-repo builds its
`ion repo standard`, `ion repo score` and `ion repo fix` from the same `add_*_arguments` and
`run_*`.
"""

import argparse
import sys
from collections.abc import Callable, Sequence
from importlib.metadata import version
from pathlib import Path
from typing import TextIO

from ion_score import badge, score
from ion_score.model import LEVELS, THEMES
from ion_score.shell import IonError

PROGRAM = "ion-score"
# The installed package the version is read from, its name on PyPI.
DISTRIBUTION = "ion-score"
EXIT_OK = 0
EXIT_FAILURE = 1

# Asks the user a question, returns the answer; None: nobody to ask (a script, an agent).
type Ask = Callable[[str], str] | None


def add_grid_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("rule", nargs="?", help="one rule, in full (its ID)")
    parser.add_argument("--theme", choices=THEMES, help="only this theme")
    parser.add_argument("--scope", help="universal, language, framework, tool, domain, or a name")
    parser.add_argument("--level", choices=LEVELS, help="only this level")


def add_score_arguments(parser: argparse.ArgumentParser) -> None:
    _add_path_argument(parser)
    parser.add_argument("--json", action="store_true", help="the report as JSON")
    parser.add_argument("--all", action="store_true", help="every rule and every location")
    parser.add_argument(
        "--fix",
        action="store_true",
        help="score, close by script what can be (ion repo fix), score again",
    )
    parser.add_argument(
        "--badge",
        action="store_true",
        help="a README badge (Markdown); with --json, the JSON a shields.io endpoint badge reads",
    )
    parser.add_argument(
        "--endpoint",
        metavar="URL",
        help="with --badge: the badge that stays current, reading its JSON at this address",
    )
    parser.add_argument(
        "--online",
        action="store_true",
        help="refresh end-of-life dates from endoflife.date and the GitHub settings",
    )
    parser.add_argument(
        "--roadmap", action="store_true", help="what needs judgment, for Claude, with its places"
    )
    parser.add_argument(
        "--write", action="store_true", help="with --roadmap: the items as backlog tickets"
    )
    parser.add_argument("--rule", help="one rule only: fails while its gap is open")
    parser.add_argument(
        "--against", metavar="REF", help="the change since a commit (a pull request's base)"
    )
    from ion_score import roadmap_command

    roadmap_command.add_arguments(parser)


def add_fix_arguments(parser: argparse.ArgumentParser) -> None:
    _add_path_argument(parser)
    parser.add_argument("--dry-run", action="store_true", help="the plan and the diff only")
    parser.add_argument(
        "--verify",
        action="store_true",
        help="with --dry-run: the repo's checks judge each converter on the throwaway copy",
    )
    parser.add_argument(
        "--rule",
        type=_rule_list,
        action="extend",
        metavar="ID",
        help="only these rules (repeat it, or ID,ID)",
    )
    parser.add_argument(
        "--skip",
        type=_rule_list,
        action="extend",
        metavar="ID",
        help="leave these rules out (repeat it, or ID,ID)",
    )
    parser.add_argument(
        "--json", action="store_true", help="the outcomes as JSON, the progress on stderr"
    )
    parser.add_argument(
        "--pr", action="store_true", help="push the branch and open its pull request (gh)"
    )


def _rule_list(value: str) -> list[str]:
    return [name for name in value.split(",") if name]


def _add_path_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "path", type=Path, nargs="?", default=Path(), help="the repo (default: here)"
    )


def run_grid(arguments: argparse.Namespace, out: TextIO) -> None:
    from ion_score import show

    if arguments.rule:
        _write(out, show.rule_card(arguments.rule))
    else:
        rules = show.rule_list(theme=arguments.theme, scope=arguments.scope, level=arguments.level)
        _write(out, rules)


def run_score(arguments: argparse.Namespace, ask: Ask, out: TextIO) -> None:
    """`ask`: who says yes to reporting the gaps upstream or writing issues; None outside a
    person's terminal."""
    from ion_score import roadmap_command

    root = arguments.path.resolve()
    if not root.is_dir():
        raise IonError(f"no folder {arguments.path}")
    if arguments.endpoint and not arguments.badge:
        raise IonError("--endpoint goes with --badge")
    if arguments.fix:
        _refuse_with_fix(arguments)
    if arguments.online:
        from ion_score import forge

        score.refresh_end_of_life()
        forge.REFRESH = True
    report = score.score_repo(root)
    if arguments.fix:
        from ion_score import score_fix

        score_fix.run(root, report, out, every=arguments.all, machine=arguments.json)
    elif arguments.against:
        from ion_score import fix

        with fix.scratch_worktree(root, "--detach", ref=arguments.against) as copy:
            _write(out, score.compared(score.score_repo(copy), report))
    elif arguments.rule or roadmap_command.wanted(arguments):
        _run_roadmap(arguments, root, report, out, ask)
    elif arguments.badge:
        _write(out, [_badge(arguments, report.score)])
    elif arguments.json:
        _write(out, [score.as_json(report)])
    else:
        from ion_score import gap_report

        _write(out, score.screen(report, every=arguments.all))
        gap_report.offer(root, report, ask)


def _badge(arguments: argparse.Namespace, value: int | None) -> str:
    if arguments.json:
        return badge.endpoint_json(value)
    if arguments.endpoint:
        return badge.endpoint_markdown(arguments.endpoint)
    return badge.static_markdown(value)


def _refuse_with_fix(arguments: argparse.Namespace) -> None:
    from ion_score import roadmap_command

    others = ("badge", "roadmap", "write", "rule", "against", *roadmap_command.ROADMAP_FLAGS)
    if given := [name for name in others if getattr(arguments, name)]:
        raise IonError(f"--fix does not go with --{given[0].replace('_', '-')}")


def _run_roadmap(
    arguments: argparse.Namespace, root: Path, report: score.Report, out: TextIO, ask: Ask
) -> None:
    from ion_score import roadmap, roadmap_command

    if arguments.rule:
        found = score.rule_finding(report, arguments.rule)
        _write(out, roadmap.rule_screen(found, arguments.rule))
        if found is not None and roadmap.is_open(found):
            raise roadmap.still_open(found)
        return
    roadmap_command.run(arguments, root, report, out, ask)


def run_fix(arguments: argparse.Namespace, out: TextIO | None = None) -> None:
    from ion_score import fix_command

    fix_command.run(
        arguments.path.resolve(),
        out or sys.stdout,
        dry_run=arguments.dry_run,
        verify=arguments.verify,
        only=arguments.rule or (),
        skip=arguments.skip or (),
        machine=arguments.json,
        open_pull_request=arguments.pr,
    )


def _write(out: TextIO, lines: list[str]) -> None:
    out.write("".join(f"{line}\n" for line in lines))
    out.flush()


def is_interactive() -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=PROGRAM, description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {version(DISTRIBUTION)}")
    commands = parser.add_subparsers(dest="command", required=True)
    add_grid_arguments(
        commands.add_parser(
            "standard", aliases=["grid"], help="the Ion standard: its rules, with sources"
        )
    )
    add_score_arguments(
        commands.add_parser("grade", help="any repo measured against the Ion standard, in seconds")
    )
    add_fix_arguments(
        commands.add_parser("fix", help="close by script every gap a script can close")
    )
    return parser


def main(
    argv: Sequence[str] | None = None, out: TextIO | None = None, err: TextIO | None = None
) -> int:
    """`out`, `err`: standard output and error unless given, read at the call (tests capture)."""
    out, err = out or sys.stdout, err or sys.stderr
    arguments = build_parser().parse_args(argv)
    try:
        if arguments.command in ("standard", "grid"):
            run_grid(arguments, out)
        elif arguments.command == "grade":
            # Only a person at a terminal says yes: a script or a Claude session is never asked.
            run_score(arguments, input if is_interactive() else None, out)
        else:
            run_fix(arguments, out)
    except IonError as error:
        err.write(f"{PROGRAM}: {error}\n")
        return EXIT_FAILURE
    return EXIT_OK
