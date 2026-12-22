"""The planned roadmap written out: `--for-claude`, its packs as text, token-counted and nothing
decorative; `--json`, the same packs for a program (`/repo:modernize` reads that one document)."""

import json
from dataclasses import asdict

from ion_score import context_pack
from ion_score.roadmap_plan import CHARS_PER_TOKEN, Item, Plan

# The version of the `--roadmap --json` output; it only goes up when a field changes meaning.
ROADMAP_SCHEMA = 1
ESTIMATES_NOTE = (
    "minutes: hand-set per recipe. tokens: the pack (characters / 4), each file holding a place "
    "read once (characters / 4), 300 written per place; re-reading the conversation not counted."
)


def for_claude(
    plan: Plan, items: list[Item], left: list[Item], budget: int | None = None
) -> list[str]:
    body = [line for number, item in enumerate(items, 1) for line in _item(number, item)]
    if left:
        body += ["", "left for later: " + ", ".join(_later(item) for item in left)]
    size = len("\n".join(body)) // CHARS_PER_TOKEN
    score = "n/a" if plan.score is None else f"{plan.score}/100"
    header = [
        f"roadmap: {len(items)} gap(s), score {score}, +{plan.points} points each, "
        f"~{sum(item.tokens for item in items)} tokens of work, this document ~{size} tokens",
        f"estimates: {ESTIMATES_NOTE}",
    ]
    if budget is not None:
        header.append(f"budget: {budget} min, {sum(item.minutes for item in items)} min chosen")
    if items:
        header.append(
            "Work in this order, one commit per gap, prove each with its command. A product "
            "decision is the user's: ask, never guess."
        )
    return header + body


def _item(number: int, item: Item) -> list[str]:
    pack = item.pack
    lines = ["", f"## {number}. {pack.rule}: {pack.title}", f"for the user: {pack.recipe.summary}"]
    cost = f"cost: {item.minutes} min, ~{item.tokens} tokens"
    if item.after:
        cost += f"; after {', '.join(item.after)}"
    lines.append(cost)
    lines += [f"first, by script: ion repo fix --rule {rule}" for rule in item.first_by_script]
    lines += context_pack.body(pack)
    if len(item.batches) > 1:
        lines.append("batches, each under an hour of session:")
        lines += [
            f"{index}. {batch.minutes} min, ~{batch.tokens} tokens: {', '.join(batch.places)}"
            for index, batch in enumerate(item.batches, 1)
        ]
    if item.truncated:
        lines.append(
            f"the detector lists {len(pack.places)} places at a time: run the roadmap again after."
        )
    return lines


def _later(item: Item) -> str:
    """An item out of the budget; its first batch when it is cut in several."""
    if len(item.batches) == 1:
        return f"{item.rule} ({item.minutes} min)"
    first = item.batches[0].minutes
    return f"{item.rule} ({item.minutes} min, {len(item.batches)} batches, first {first} min)"


def as_json(plan: Plan, items: list[Item], left: list[Item], budget: int | None = None) -> str:
    document = {
        "schema": ROADMAP_SCHEMA,
        "score": plan.score,
        "points_per_item": plan.points,
        "estimates": ESTIMATES_NOTE,
        "budget_minutes": budget,
        "items": [_as_dict(item) for item in items],
        "left": [{"rule": item.rule, "minutes": item.minutes} for item in left],
    }
    return json.dumps(document, indent=2, ensure_ascii=False)


def _as_dict(item: Item) -> dict[str, object]:
    pack, recipe = item.pack, item.pack.recipe
    return {
        "rule": pack.rule,
        "title": pack.title,
        "summary": recipe.summary,
        "risk": recipe.risk,
        "why": pack.why,
        "detail": pack.detail,
        "confirm": pack.confirm,
        "recipe": recipe.steps,
        "passing": recipe.passing,
        "seen": pack.seen,
        "places": pack.places,
        "excerpts": [asdict(excerpt) for excerpt in pack.excerpts],
        "proof": pack.proof,
        "minutes": item.minutes,
        "tokens": item.tokens,
        "after": item.after,
        "first_by_script": item.first_by_script,
        "batches": [asdict(batch) for batch in item.batches],
        "good_first_issue": item.good_first_issue,
        "truncated": item.truncated,
    }
