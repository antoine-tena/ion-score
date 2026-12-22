"""`ion repo fix`: every gap a script can close, closed on a work branch, with proof.

Each commit is proven: the rule's detector runs again (`fixed` when it passes, `partial` when a
gap is left), the whole grid is compared before and after (a converter that turns another rule
red is undone), and the repo's checks judge it. A rule a converter brings into play (a CI that
now needs an audit) joins the run. Each commit says the points it won.

The converters run in a throwaway worktree from the last commit: the user's tree, and its
uncommitted changes, are never touched; only the branch `ion-repo/fix-<date>` remains.

The repo's own checks (`checks`) run before and after each converter: one that turns them red is
undone and reported, never left in a commit, its log kept for `ion repo score --roadmap`. One commit
per rule, its message giving the why and the source. `--dry-run` shows the plan and the diff on a
throwaway worktree, the repo untouched; with `--verify` the checks judge each converter there too.
"""

import datetime
import re
import shutil
import subprocess
import tempfile
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path

import yaml

from ion_score import checks, detectors, score, show, ui
from ion_score.facts import read_repo
from ion_score.fix_report import CLOSED as CLOSED
from ion_score.fix_report import FIXED, PARTIAL, REVERTED, UNCHANGED, FixReport, summary
from ion_score.fix_report import Outcome as Outcome
from ion_score.fixers import FIXERS, Fixer
from ion_score.fixers.keepers import KEEPERS, Keeper
from ion_score.model import Rule, load_rules
from ion_score.shell import IonError

UNVERIFIED = "unverified: no check found"
NOTHING = "nothing to change"
# Throwaway worktrees go to the cache folder: /tmp may be in memory, a big repo would fill it.
SCRATCH = Path.home() / ".cache" / "ion-score" / "worktrees"
# Their place before the Ion family (kiln until 31 October 2026): what is left there is orphaned.
LEGACY_SCRATCH = Path.home() / ".cache" / "kiln" / "worktrees"
# Out of git but needed by the checks, at the root and one folder down: the installed Node
# dependencies (linked) and the local settings (copied). Python's are made by `uv run` itself.
LINKED = ("node_modules",)
COPIED = (".env", ".env.local")
# A commit of `ion repo fix`: a branch holding only these is updated rather than doubled.
FIX_SUBJECT = re.compile(r"^fix\([A-Z0-9-]+\): ")


@dataclass(frozen=True)
class _Batch:
    """How the converters of one run are applied. `keep` false (a dry run with `--verify`): no
    branch and no log are written for what the checks refuse, each diff is shown. `widen`: a
    rule a converter brings into play joins the run, but not one `skipped`."""

    branch: str = ""
    reused: bool = False
    keep: bool = True
    widen: bool = True
    skipped: frozenset[str] = frozenset()


def git(root: Path, *arguments: str, check: bool = True) -> str:
    done = subprocess.run(
        ["git", *arguments], cwd=root, capture_output=True, text=True, check=False
    )
    if check and done.returncode != 0:
        raise IonError(f"git {' '.join(arguments)}: {done.stderr.strip() or done.stdout.strip()}")
    return done.stdout


def plan(
    root: Path, only: str | Sequence[str] | None = None, skip: Sequence[str] = ()
) -> list[Rule]:
    """The failing scored rules a converter can close, waived ones and `skip` aside, `only`
    them when given. A rule out of the score (the compressor's, `trial`) runs only when `only`
    names it: its converter finds its own gaps, and spends test runs to prove each one."""
    wanted, skipped = _rule_ids(only or ()), _rule_ids(skip)
    failing = {found.rule for found in score.score_repo(root).gaps}

    def runs(rule: Rule) -> bool:
        if rule.fixer not in FIXERS or rule.id in skipped:
            return False
        if not wanted:
            return rule.id in failing
        return rule.id in wanted and (rule.id in failing or not rule.is_scored)

    return [rule for rule in load_rules() if runs(rule)]


def _rule_ids(names: str | Sequence[str]) -> frozenset[str]:
    """The IDs named on the command line, refused when the grid does not know one."""
    names = [names] if isinstance(names, str) else names
    return frozenset(show.find_rule(name).id for name in names)


def fix(
    root: Path,
    *,
    dry_run: bool = False,
    only: str | Sequence[str] | None = None,
    skip: Sequence[str] = (),
    on: str = "",
) -> list[Outcome]:
    """`on`: an existing branch the commits go on (kiln-bot's), left to its caller."""
    return list(run(root, dry_run=dry_run, only=only, skip=skip, on=on).outcomes)


def run(
    root: Path,
    *,
    dry_run: bool = False,
    verify: bool = False,
    only: str | Sequence[str] | None = None,
    skip: Sequence[str] = (),
    on: str = "",
) -> FixReport:
    """`fix`, and the whole of what it did. `verify`: a dry run judged by the repo's checks."""
    root = Path(git(root, "rev-parse", "--show-toplevel").strip())
    # Refused here: an unknown ID must not leave the run's branch behind.
    _rule_ids(only or ())
    skipped = _rule_ids(skip)
    widen = not only
    if git(root, "status", "--porcelain"):
        ui.note("From the last commit: uncommitted changes left out, and left as they are.")
    if dry_run:
        with scratch_worktree(root, "--detach") as copy:
            rules = _announce(copy, only, skip)
            batch = _Batch(keep=False, widen=widen, skipped=skipped)
            return _run(copy, rules, batch) if verify else _dry_run(copy, rules)
    if on:
        with scratch_worktree(root, ref=on) as copy:
            rules = _announce(copy, only, skip)
            return _run(copy, rules, _Batch(on, widen=widen, skipped=skipped))
    branch, reused = _branch(root)
    with scratch_worktree(root, "-B" if reused else "-b", branch) as copy:
        rules = _announce(copy, only, skip)
        report = _run(copy, rules, _Batch(branch, reused, widen=widen, skipped=skipped))
    if not git(root, "rev-list", f"HEAD..{branch}"):
        git(root, "branch", "-D", branch)
        report = replace(report, branch="")
    return report


def _announce(root: Path, only: str | Sequence[str] | None, skip: Sequence[str]) -> list[Rule]:
    rules = plan(root, only, skip)
    if not rules:
        ui.note("Nothing a script can close here: ion repo score lists what is left for judgment.")
        return []
    ui.step(f"{len(rules)} rule(s) a script can close: {', '.join(rule.id for rule in rules)}")
    reaching = [rule.id for rule in rules if FIXERS[rule.fixer].network]
    if reaching:
        ui.note(f"Network needed (commit SHAs, image digests) for: {', '.join(reaching)}")
    return rules


def _run(root: Path, rules: list[Rule], batch: _Batch) -> FixReport:
    report = score.score_repo(root)
    before = report.score
    if not rules:
        return FixReport(before, before, dry_run=not batch.keep)
    judges, unverified, unusable = _judges(root)
    outcomes = []
    pending, tried = list(rules), {rule.id for rule in rules} | batch.skipped
    while pending:
        rule = pending.pop(0)
        outcome, report = _apply(root, rule, FIXERS[rule.fixer], judges, unverified, report, batch)
        outcomes.append(outcome)
        # A gap the converter brought into play (the audit a new CI needs): closed in this run.
        brought = [
            found for found in _fixable_gaps(report) if batch.widen and found.id not in tried
        ]
        pending += brought
        tried |= {found.id for found in brought}
    for keeper, rule in _keepers(outcomes):
        outcome, report = _apply(
            root, rule, keeper.fixer, judges, unverified, report, batch, tool=keeper.tool
        )
        if outcome.note != NOTHING:  # the tool was there already: nothing to say
            outcomes.append(outcome)
    result = FixReport(
        before,
        report.score,
        tuple(outcomes),
        batch.branch,
        dry_run=not batch.keep,
        unverified=unverified,
        not_judging=tuple(unusable if judges else []),
    )
    _show_summary(result, batch)
    return result


def _judges(root: Path) -> tuple[list[checks.Check], str, list[str]]:
    """The repo's checks that are green before the first converter, why none can judge (empty
    when some can), and why each of the others cannot."""
    found = checks.find(root)
    ui.step(f"{len(found)} check(s) of the repo, run once before the first converter")
    results = [checks.run(root, check) for check in found]
    judges = [result.check for result in results if result.ok]
    unusable = [result.reason for result in results if not result.ok]
    if not found:
        return judges, UNVERIFIED, unusable
    return judges, "" if judges else f"unverified: {'; '.join(unusable)}", unusable


def _show_summary(report: FixReport, batch: _Batch) -> None:
    where = f"{batch.branch} (updated from the last commit)" if batch.reused else batch.branch
    title = f"ion repo fix on {where}" if batch.keep else "ion repo fix, dry run: nothing written"
    ui.panel(title, summary(report))


def _fixable_gaps(report: score.Report) -> list[Rule]:
    failing = {found.rule for found in report.findings if found.status == score.FAILED}
    return [rule for rule in load_rules() if rule.id in failing and rule.fixer in FIXERS]


def _keepers(outcomes: list[Outcome]) -> list[tuple[Keeper, Rule]]:
    """The tools to lay after a run, each with the rule that brings it: the first of its rules
    the run closed."""
    closed = {found.rule for found in outcomes if found.status in (FIXED, PARTIAL)}
    rules = {rule.id: rule for rule in load_rules()}
    return [
        (keeper, rules[rule_id])
        for keeper in KEEPERS
        if (rule_id := next((name for name in keeper.rules if name in closed), ""))
    ]


def _branch(root: Path, base: str = "") -> tuple[str, bool]:
    """Today's branch (or `base`), and whether it is taken over: one holding only `ion repo fix`
    commits, and checked out nowhere, starts again from the last commit (what kiln-bot updates);
    any other gets a suffix (`ion-repo/fix-2026-10-24-2`)."""
    base = base or f"ion-repo/fix-{datetime.date.today().isoformat()}"
    checked_out = {
        line.removeprefix("branch refs/heads/")
        for line in git(root, "worktree", "list", "--porcelain").splitlines()
        if line.startswith("branch ")
    }
    name, number = base, 1
    while git(root, "branch", "--list", name).strip():
        subjects = git(root, "log", "--format=%s", f"HEAD..{name}").splitlines()
        if name not in checked_out and all(FIX_SUBJECT.match(subject) for subject in subjects):
            return name, True
        number += 1
        name = f"{base}-{number}"
    return name, False


@contextmanager
def scratch_worktree(root: Path, *options: str, ref: str = "HEAD") -> Iterator[Path]:
    """A worktree of the last commit out of the user's tree (`options`: `--detach`, or `-b`
    and a branch), with what the checks need from the tree; removed afterwards, its branch kept."""
    remove_legacy_worktrees(root)
    SCRATCH.mkdir(parents=True, exist_ok=True)
    scratch = Path(tempfile.mkdtemp(prefix="ion-repo-fix-", dir=SCRATCH))
    copy = scratch / "repo"
    try:
        git(root, "worktree", "add", "-q", *options, str(copy), ref)
        _bring_local_files(root, copy)
        yield copy
    finally:
        git(root, "worktree", "remove", "--force", str(copy), check=False)
        shutil.rmtree(scratch, ignore_errors=True)


def remove_legacy_worktrees(root: Path) -> None:
    """The repo's worktrees left under the old place by a run cut short: no run uses it now."""
    for line in git(root, "worktree", "list", "--porcelain", check=False).splitlines():
        path = Path(line.removeprefix("worktree "))
        if line.startswith("worktree ") and path.is_relative_to(LEGACY_SCRATCH):
            git(root, "worktree", "remove", "--force", str(path), check=False)
            folder = LEGACY_SCRATCH / path.relative_to(LEGACY_SCRATCH).parts[0]
            shutil.rmtree(folder, ignore_errors=True)
    git(root, "worktree", "prune", check=False)


def _bring_local_files(root: Path, copy: Path) -> None:
    folders = [Path("."), *(child.relative_to(root) for child in root.iterdir() if child.is_dir())]
    for folder in folders:
        if folder.name == ".git" or not (copy / folder).is_dir():
            continue
        for name in LINKED:
            if (root / folder / name).is_dir() and not (copy / folder / name).exists():
                (copy / folder / name).symlink_to(root / folder / name, target_is_directory=True)
        for name in COPIED:
            if (root / folder / name).is_file() and not (copy / folder / name).exists():
                shutil.copy2(root / folder / name, copy / folder / name)


def convert_in_place(root: Path, spared: list[str]) -> list[str]:
    """`ion repo update`'s pass: the same converters, after the template, left in the tree with its
    changes for the review the update asks for; no branch, no commit. The `spared` files (frozen,
    kept) come out as they went in. A converter that fails is named and skipped. Returns the
    rules converted."""
    before = {name: _read_bytes(root / name) for name in spared}
    converted = []
    for rule in plan(root):
        if _closed(root, rule):
            continue
        try:
            changed = FIXERS[rule.fixer].convert(read_repo(root))
        except Exception as error:  # a converter's bug never stops the update
            ui.note(f"{rule.id} left for ion repo fix: {_failure(error)}")
            continue
        if set(changed) - set(spared):
            converted.append(rule.id)
    for name, content in before.items():
        path = root / name
        if content is not None:
            path.write_bytes(content)
        elif path.is_file():
            path.unlink()
    if converted:
        ui.note(f"Converted after the template (ion repo fix's converters): {', '.join(converted)}")
    return converted


def _read_bytes(path: Path) -> bytes | None:
    return path.read_bytes() if path.is_file() else None


def _apply(
    root: Path,
    rule: Rule,
    fixer: Fixer,
    judges: list[checks.Check],
    unverified: str,
    report: score.Report,
    batch: _Batch,
    *,
    tool: str = "",
) -> tuple[Outcome, score.Report]:
    """One converter, proven, and the grid after it. `unverified` says why the checks cannot
    judge it; empty when they can. `tool`: the converter keeps the rule closed, after it."""
    done = partial(Outcome, rule.id, safety="safe" if tool else rule.fix.safety, tool=tool)
    ui.step(f"{rule.id}: {fixer.summary}")
    if not tool and _closed(root, rule):
        return done(UNCHANGED, note=CLOSED), report
    try:
        changed = fixer.convert(read_repo(root))
    except Exception as error:  # a converter's bug: the tree is put back, the run goes on
        _reset(root)
        return done(UNCHANGED, note=_failure(error)), report
    _stage(root, changed)
    if not git(root, "diff", "--cached", "--name-only"):
        return done(UNCHANGED, note=NOTHING), report
    if not batch.keep:
        ui.write_line(git(root, "diff", "--cached"))
    after = score.score_repo(root)
    broken = [
        found.rule
        for found in after.findings
        if found.status == score.FAILED and _status(report, found.rule) == score.PASSED
    ]
    if broken:
        _reset(root)
        note = f"turned {', '.join(broken)} red: undone (a converter bug, to report to ion-repo)"
        return done(REVERTED, tuple(changed), note), report
    failure = None if unverified else checks.first_failure(root, judges)
    builds = checks.image_builds(root, changed)
    build_failure = checks.first_failure(root, builds) if failure is None else None
    if build_failure is not None and not _built_before(root, build_failure.check):
        # The image did not build before the converter either: it cannot judge it.
        unverified = (unverified + "; " if unverified else "") + (
            f"unverified: `{build_failure.check}` was red before the fix"
        )
        build_failure = None
    failure = failure or build_failure
    points = None if after.score is None or report.score is None else after.score - report.score
    message = _message(rule, fixer.summary, report.score, after.score)
    if failure is not None:
        if batch.keep:
            aside = _set_aside(root, rule, batch.branch, failure, message)
            note = f"`{failure.check}` turned red: set aside on {aside} (ion repo score --roadmap)"
        else:
            _reset(root)
            note = f"`{failure.check}` turned red: a run would set it aside"
        return done(REVERTED, tuple(changed), note), report
    if batch.keep:
        checks.forget_log(root, rule.id)
    proven = [*map(str, judges), *(str(build) for build in builds if not unverified)]
    body = f"{unverified}" if unverified else f"Checked: {', '.join(proven)}"
    git(root, "commit", "-q", "-m", message[0], "-m", f"{message[1]}\n\n{body}")
    left = not tool and _status(after, rule.id) == score.FAILED
    notes = [*([unverified] if unverified else []), *(["a gap left for judgment"] if left else [])]
    status = PARTIAL if left else FIXED
    return done(status, tuple(changed), "; ".join(notes), points), after


def _message(rule: Rule, summary: str, before: int | None, after: int | None) -> tuple[str, str]:
    """The subject and body of a converter's commit: why, the source, the points won."""
    source = rule.sources[0].url if rule.sources else ""
    body = f"{rule.why}\n\nSource: {source}\nRule: ion repo grid {rule.id}"
    if before is not None and after is not None:
        body += f"\nScore: {before} → {after} ({after - before:+d})"
    return f"fix({rule.id}): {summary}", body


def _set_aside(
    root: Path, rule: Rule, branch: str, failure: checks.Result, message: tuple[str, str]
) -> str:
    """A converter that turns the repo's checks red leaves the batch, never dropped: committed
    on a branch of its own with the failing output, the log kept for `ion repo score --roadmap`."""
    aside, _ = _branch(root, f"{branch}-{rule.id.lower()}")
    log = checks.keep_log(root, rule.id, failure, aside)
    red = f"Red: `{failure.check}`, its output in {log}" if log else f"Red: `{failure.check}`"
    git(root, "commit", "-q", "-m", message[0], "-m", f"{message[1]}\n\n{red}")
    git(root, "branch", "-f", aside, "HEAD")
    git(root, "reset", "-q", "--hard", "HEAD~1")
    return aside


def _status(report: score.Report, rule_id: str) -> str:
    found = score.rule_finding(report, rule_id)
    return found.status if found is not None else score.LEFT_OUT


def _failure(error: Exception) -> str:
    """What a converter's error says: its own words, or a bug named as one."""
    if isinstance(error, (OSError, ValueError, IonError)) and not isinstance(
        error, (UnicodeError, yaml.YAMLError)
    ):
        return str(error)
    return f"converter bug ({type(error).__name__}: {error}), to report to ion-repo"


def _reset(root: Path) -> None:
    git(root, "reset", "-q", "--hard")
    git(root, "clean", "-fdq")


def _closed(root: Path, rule: Rule) -> bool:
    """An earlier converter closed the rule too (the minimal CI runs the linters): nothing left
    to add. A rule on trial has no detector yet: nothing tells, so its converter runs."""
    if not rule.detector:
        return False
    return detectors.detect(rule.detector, read_repo(root)).status != detectors.FAIL


def _built_before(root: Path, build: checks.Check) -> bool:
    """Whether the image built from the last commit, the converter's change aside."""
    with scratch_worktree(root, "--detach") as copy:
        return checks.run(copy, build).ok


def _stage(root: Path, changed: list[str]) -> None:
    """Everything the converter touched, files the repo's `.gitignore` would hide included:
    a repo that ignores `.*` still gets its `.github/dependabot.yml`."""
    git(root, "add", "--all")
    if changed:
        git(root, "add", "--force", "--", *changed)


def _dry_run(copy: Path, rules: list[Rule]) -> FixReport:
    before = score.score_repo(copy).score
    outcomes = [_preview(copy, rule, FIXERS[rule.fixer]) for rule in rules]
    for keeper, rule in _keepers(outcomes):
        outcome = _preview(copy, rule, keeper.fixer, tool=keeper.tool)
        if outcome.status == FIXED or outcome.note != "dry run":
            outcomes.append(outcome)
    ui.note("Dry run: nothing written. ion repo fix to apply.")
    after = score.score_repo(copy).score if outcomes else before
    return FixReport(before, after, tuple(outcomes), dry_run=True)


def _preview(copy: Path, rule: Rule, fixer: Fixer, *, tool: str = "") -> Outcome:
    """One converter's diff on the throwaway copy, no check run."""
    done = partial(Outcome, rule.id, safety="safe" if tool else rule.fix.safety, tool=tool)
    title = ui.paint(rule.id, ui.FIRE, bold=True)
    try:
        changed = fixer.convert(read_repo(copy))
    except Exception as error:  # a converter's bug: the next one still shows its diff
        _reset(copy)
        ui.write_line(f"\n  {title}  not changed: {_failure(error)}")
        return done(UNCHANGED, note=_failure(error))
    _stage(copy, changed)
    diff = git(copy, "diff", "--cached", "--stat")
    if diff or not tool:
        unsafe = "  (unsafe: read its diff)" if rule.fix.safety == "unsafe" and not tool else ""
        ui.write_line(f"\n  {title}  {fixer.summary}{unsafe}")
        ui.write_line(git(copy, "diff", "--cached") or "  (nothing to change)")
    git(copy, "commit", "-q", "--allow-empty", "-m", rule.id)
    return done(FIXED if diff else UNCHANGED, tuple(changed), "dry run")
