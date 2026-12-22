"""The roadmap where the team works (ion-repo#T-206): one issue per gap, labelled by rule, the
small well-placed ones of an open-source repo (public, with a license) tagged `good first issue`.

Everything is shown before anything is written, and writing takes a yes. A flaw is never
published: on a public repo the security gaps stay out. An issue names places, it never quotes
code."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from ion_score import forge_issues
from ion_score.forge_issues import ForgeIssue
from ion_score.recipe import DECISION
from ion_score.roadmap_plan import Item, Plan

TOOL_LABEL = "ion-score"
GOOD_FIRST_LABEL = "good first issue"
# `/repo:good-first-issues` keeps a small stock: more rots unanswered.
GOOD_FIRST_MAX_OPEN = 3
ION_REPO_URL = "https://github.com/antoine-tena/ion-repo"
YES_ANSWERS = frozenset({"y", "yes", "o", "oui"})


@dataclass(frozen=True)
class Draft:
    rule: str
    title: str
    body: str
    labels: tuple[str, ...]


@dataclass(frozen=True)
class Drafts:
    to_create: tuple[Draft, ...]
    held_back: tuple[str, ...]  # flaws kept out of a public tracker
    already: tuple[str, ...]  # rules an issue already names


def marker(rule_id: str) -> str:
    return f"grid rule `{rule_id}`"


def drafts(plan: Plan, existing: list[ForgeIssue], public: bool) -> Drafts:
    already = [item for item in plan.items if any(marker(item.rule) in i.body for i in existing)]
    held = [
        item for item in plan.items if public and item.pack.recipe.sensitive and item not in already
    ]
    taken = sum(found.is_open and GOOD_FIRST_LABEL in found.labels for found in existing)
    slots = max(0, GOOD_FIRST_MAX_OPEN - taken)
    to_create: list[Draft] = []
    for item in plan.items:
        if item in already or item in held:
            continue
        good_first = public and item.good_first_issue and slots > 0
        slots -= good_first
        to_create.append(_draft(item, good_first))
    return Drafts(
        tuple(to_create),
        tuple(item.rule for item in held),
        tuple(item.rule for item in already),
    )


def _draft(item: Item, good_first: bool) -> Draft:
    labels = [TOOL_LABEL, f"rule:{item.rule}"] + [GOOD_FIRST_LABEL] * good_first
    return Draft(item.rule, item.pack.title, _body(item), tuple(labels))


def _body(item: Item) -> str:
    pack, recipe = item.pack, item.pack.recipe
    lines = [recipe.summary, "", f"**Why**: {pack.why}"]
    if recipe.risk == DECISION:
        lines += ["", "This needs a decision of the maintainers first."]
    if pack.confirm:
        lines += ["", "The places are candidates: the detector is approximate, check each."]
    lines += ["", "## What to do", *(f"- [ ] {step}" for step in recipe.steps)]
    if recipe.passing:
        lines += ["", "```", recipe.passing, "```"]
    if pack.places:
        lines += ["", "## Where to look", *(f"- `{place}`" for place in pack.places)]
    lines += [
        "",
        "## Done when",
        f"`{pack.proof}` ([ion-repo]({ION_REPO_URL})) passes and the project's checks stay green.",
        "",
        f"Found by ion-score, {marker(pack.rule)}.",
    ]
    return "\n".join(lines)


def preview(found: Drafts, forge: str, public: bool) -> list[str]:
    seen_by = "public: anyone will read them" if public else "private"
    lines = [f"{len(found.to_create)} issue(s) to create on {forge} ({seen_by})"]
    for draft in found.to_create:
        lines += ["", f"--- {draft.title}", f"labels: {', '.join(draft.labels)}", draft.body]
    if found.held_back:
        lines += [
            "",
            "kept out, a public repo does not publish its flaws: " + ", ".join(found.held_back),
        ]
    if found.already:
        lines += ["", "already have an issue: " + ", ".join(found.already)]
    return lines


def publish(
    root: Path,
    plan: Plan,
    write: Callable[[list[str]], None],
    ask: Callable[[str], str] | None,
    *,
    yes: bool = False,
    dry_run: bool = False,
) -> None:
    """Shows the issues, then creates them on the user's yes (`ask`) or `--yes`."""
    forge = forge_issues.detect(root)
    public = forge_issues.is_public(forge, root)
    found = drafts(plan, forge_issues.existing(forge, root), public)
    write(preview(found, forge, public))
    if not found.to_create or dry_run:
        return
    if not yes:
        if ask is None:
            write(["", "Nothing written: answer in a terminal, or pass --yes."])
            return
        answer = ask(f"Create {len(found.to_create)} issue(s) on {forge}? [y/N] ")
        if answer.strip().lower() not in YES_ANSWERS:
            write(["Nothing written."])
            return
    labels = dict.fromkeys(label for draft in found.to_create for label in draft.labels)
    forge_issues.create_labels(forge, root, list(labels))
    for draft in found.to_create:
        address = forge_issues.create(forge, root, draft.title, draft.body, draft.labels)
        write([f"created: {draft.rule} {address}"])
