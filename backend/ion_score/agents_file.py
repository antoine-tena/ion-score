"""The roadmap as a file any coding agent reads (ion-repo#T-206), `AGENTS.md` style: what is
left, in what order, how, and how to prove it. Committed with the repo, so it names places and
quotes no code; written again in full each time, and never over a file a person wrote."""

from pathlib import Path

from ion_score.recipe import RISK_LABELS
from ion_score.roadmap_plan import Item, Plan
from ion_score.shell import IonError

AGENTS_ROADMAP_PATH = Path("docs") / "roadmap-agents.md"
GENERATED_MARK = "<!-- Written by `ion repo score --roadmap --write-agents`: do not edit. -->"


def write(root: Path, plan: Plan) -> Path:
    path = root / AGENTS_ROADMAP_PATH
    if path.exists() and GENERATED_MARK not in path.read_text(encoding="utf-8", errors="replace"):
        raise IonError(f"{AGENTS_ROADMAP_PATH} was not written by ion-score: left as it is")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join([*content(plan), ""]), encoding="utf-8")
    return AGENTS_ROADMAP_PATH


def content(plan: Plan) -> list[str]:
    lines = [
        GENERATED_MARK,
        "# Roadmap for coding agents",
        "",
        "The gaps of this repo against the Ion standard that need judgment, in the order to close "
        "them. For any agent, or a person.",
        "",
        "- One gap at a time, one commit per gap; open only the places named and what they call.",
        "- Code no test runs: write the test that pins it first.",
        "- A product decision is the user's: ask, never guess.",
        "- A gap is closed when its proof command passes and the project's checks are green.",
    ]
    if not plan.items:
        return [*lines, "", "Nothing that needs judgment is left."]
    for number, item in enumerate(plan.items, 1):
        lines += _item(number, item)
    return lines


def _item(number: int, item: Item) -> list[str]:
    pack, recipe = item.pack, item.pack.recipe
    cost = f"{RISK_LABELS[recipe.risk]}, about {item.minutes} min"
    if item.after:
        cost += f", after {', '.join(item.after)}"
    lines = ["", f"## {number}. {pack.rule}: {pack.title}", "", recipe.summary, ""]
    lines += [f"- Risk and cost: {cost}.", f"- Why: {pack.why}"]
    lines += [f"- First: `ion repo fix --rule {rule}`." for rule in item.first_by_script]
    if pack.places:
        confirm = " (candidates, check each)" if pack.confirm else ""
        lines.append(f"- Places{confirm}: {', '.join(f'`{place}`' for place in pack.places)}")
    lines += [f"- Do: {step}" for step in recipe.steps]
    lines.append(f"- Proof: `{pack.proof}`")
    return lines
