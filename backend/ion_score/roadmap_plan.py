"""The roadmap ordered and costed (ion-repo#T-202): each gap's context pack with its estimate,
the prerequisites that put some first, the batches that fit a session, and the best set for a
time budget.

Estimates, to order and compare, never a bill:
- tokens: the pack (characters / 4), each file holding a place read once (characters / 4, one
  read at most `FILE_READ_MAX_TOKENS`), and `EDIT_TOKENS_PER_PLACE` written per place. What a
  conversation re-reads at each turn is not counted.
- minutes: the recipe's, plus its minutes per place.
Every rule weighs the same, so each gap closed gains the same points: ordering by points per
token is ordering the cheapest first, after what it depends on."""

import heapq
import itertools
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from ion_score import context_pack, detectors
from ion_score.context_pack import ContextPack
from ion_score.facts import Repo, read_repo
from ion_score.recipe import BEHAVIOUR, CONFIG, REFACTOR, recipe_for
from ion_score.score import FAILED, PASSED, Finding, Report
from ion_score.shell import IonError

CHARS_PER_TOKEN = 4
EDIT_TOKENS_PER_PLACE = 300
FILE_READ_MAX_TOKENS = 25_000
# A batch stays under an hour of session.
BATCH_MAX_MINUTES = 55
# Code is not changed before something can tell whether it broke.
SAFETY_NET_RULE = "TESTS-PRESENT"
GOOD_FIRST_MAX_MINUTES = 30
GOOD_FIRST_MAX_PLACES = 5
LICENSE_NAMES = ("license", "licence", "copying")
BUDGET_PATTERN = re.compile(r"^(?:(\d+)h)?\s*(?:(\d+)(?:m|min)?)?$")


@dataclass(frozen=True)
class Batch:
    places: tuple[str, ...]
    minutes: int
    tokens: int


@dataclass(frozen=True)
class Item:
    pack: ContextPack
    minutes: int
    tokens: int
    after: tuple[str, ...]  # open items to close first
    first_by_script: tuple[str, ...]  # open prerequisites `ion repo fix` closes
    batches: tuple[Batch, ...]
    good_first_issue: bool
    truncated: bool  # the detector stops listing places there: more may show afterwards
    source: str = ""  # the rule's first source

    @property
    def rule(self) -> str:
        return self.pack.rule


@dataclass(frozen=True)
class Plan:
    items: tuple[Item, ...]
    score: int | None
    points: float  # what closing one item adds to the score
    open_source: bool

    @property
    def tokens(self) -> int:
        return sum(item.tokens for item in self.items)


def build(report: Report) -> Plan:
    repo = read_repo(Path(report.root))
    open_source = _is_open_source(repo)
    found = report.roadmap()
    items = [_item(repo, gap, report, found, open_source) for gap in found]
    counted = sum(finding.status in (PASSED, FAILED) for finding in report.findings)
    return Plan(
        items=tuple(ordered(items)),
        score=report.score,
        points=round(100 / counted, 1) if counted else 0.0,
        open_source=open_source,
    )


def _item(
    repo: Repo, gap: Finding, report: Report, listed: list[Finding], open_source: bool
) -> Item:
    recipe = recipe_for(gap.rule, gap.title)
    pack = context_pack.build(repo, gap, recipe)
    wanted = list(recipe.after)
    if recipe.risk in (REFACTOR, BEHAVIOUR):
        wanted.append(SAFETY_NET_RULE)
    open_rules = {finding.rule for finding in report.gaps}
    in_roadmap = {finding.rule for finding in listed}
    before = [rule for rule in dict.fromkeys(wanted) if rule in open_rules and rule != gap.rule]
    batches = _batches(repo, pack)
    minutes = sum(batch.minutes for batch in batches)
    return Item(
        pack=pack,
        minutes=minutes,
        tokens=sum(batch.tokens for batch in batches),
        after=tuple(rule for rule in before if rule in in_roadmap),
        first_by_script=tuple(rule for rule in before if rule not in in_roadmap),
        batches=batches,
        good_first_issue=open_source and _is_good_first(pack, minutes),
        truncated=len(gap.locations) >= detectors.MAX_LOCATIONS,
        source=gap.source,
    )


def _batches(repo: Repo, pack: ContextPack) -> tuple[Batch, ...]:
    """The places cut into pieces of under an hour; a rule without places is one batch."""
    each = pack.recipe.minutes_per_place
    size = max(1, (BATCH_MAX_MINUTES - pack.recipe.minutes) // each) if each else len(pack.places)
    chunks = list(itertools.batched(pack.places, max(1, size), strict=False)) or [()]
    reading = len("\n".join(context_pack.body(pack))) // CHARS_PER_TOKEN // len(chunks)
    return tuple(
        Batch(
            places=chunk,
            minutes=pack.recipe.minutes + each * len(chunk),
            tokens=reading + _file_tokens(repo, chunk) + EDIT_TOKENS_PER_PLACE * max(1, len(chunk)),
        )
        for chunk in chunks
    )


def _file_tokens(repo: Repo, places: tuple[str, ...]) -> int:
    paths = {context_pack.place(location)[0] for location in places}
    return sum(
        min(len(repo.text(path)) // CHARS_PER_TOKEN, FILE_READ_MAX_TOKENS)
        for path in paths
        if path in repo.files
    )


def _is_open_source(repo: Repo) -> bool:
    """A license at the root: what outside contributors need."""
    return any(
        PurePosixPath(name).stem.lower() in LICENSE_NAMES and "/" not in name for name in repo.files
    )


def _is_good_first(pack: ContextPack, minutes: int) -> bool:
    """Small and well placed, nothing to decide, nothing that is a flaw."""
    return (
        pack.recipe.risk in (CONFIG, REFACTOR)
        and not pack.recipe.sensitive
        and not pack.confirm
        and 0 < len(pack.places) <= GOOD_FIRST_MAX_PLACES
        and minutes <= GOOD_FIRST_MAX_MINUTES
    )


def ordered(items: list[Item]) -> list[Item]:
    """Prerequisites first; among what is ready, sure gaps before those to confirm, then the
    most points per token."""
    waiting = {item.rule: set(item.after) for item in items}
    ready = [_priority(item) for item in items if not item.after]
    heapq.heapify(ready)
    by_rule = {item.rule: item for item in items}
    done: list[Item] = []
    while waiting:
        # A circle of prerequisites leaves nothing ready: take the cheapest and go on.
        rule = (
            heapq.heappop(ready)[-1]
            if ready
            else min(_priority(by_rule[rule]) for rule in waiting)[-1]
        )
        del waiting[rule]
        done.append(by_rule[rule])
        for other, before in waiting.items():
            if rule in before:
                before.discard(rule)
                if not before:
                    heapq.heappush(ready, _priority(by_rule[other]))
    return done


def _priority(item: Item) -> tuple[bool, int, str]:
    return (item.pack.confirm, item.tokens, item.rule)


def minutes_of(text: str) -> int:
    """`2h`, `1h30`, `90m` or `90` minutes."""
    found = BUDGET_PATTERN.match(text.strip().lower())
    total = int(found[1] or 0) * 60 + int(found[2] or 0) if found else 0
    if total <= 0:
        raise IonError(f"--budget {text!r}: a duration, such as 2h, 1h30 or 45m")
    return total


def within(plan: Plan, minutes: int) -> tuple[list[Item], list[Item]]:
    """The set that gains the most points in `minutes`, and what is left.

    A knapsack where every item gains the same: once the prerequisites taken are chosen (every
    subset is tried, they are few), the shortest items that follow fill the most."""
    needed = {rule for item in plan.items for rule in item.after}
    first = [item for item in plan.items if item.rule in needed]
    others = sorted((item for item in plan.items if item.rule not in needed), key=_cost)
    best: list[Item] = []
    for count in range(len(first) + 1):
        for subset in itertools.combinations(first, count):
            chosen = _filled(list(subset), others, minutes)
            if chosen is not None and _value(chosen) > _value(best):
                best = chosen
    taken = {item.rule for item in best}
    return (
        [item for item in plan.items if item.rule in taken],
        [item for item in plan.items if item.rule not in taken],
    )


def _filled(chosen: list[Item], others: list[Item], minutes: int) -> list[Item] | None:
    """The prerequisites `chosen` and the shortest others they allow; None when they do not fit
    or miss a prerequisite of their own."""
    taken = {item.rule for item in chosen}
    spent = sum(item.minutes for item in chosen)
    if spent > minutes or any(set(item.after) - taken for item in chosen):
        return None
    for item in others:
        if set(item.after) <= taken and spent + item.minutes <= minutes:
            chosen.append(item)
            spent += item.minutes
    return chosen


def _cost(item: Item) -> tuple[int, bool, int, str]:
    return (item.minutes, item.pack.confirm, item.tokens, item.rule)


def _value(items: list[Item]) -> tuple[int, int]:
    return (len(items), -sum(item.minutes for item in items))
