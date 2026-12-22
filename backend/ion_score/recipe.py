"""How each gap is closed, as data (ion-repo#T-202): one table per rule in `recipes/*.toml`,
so that two sessions fix a gap the same way. Beside the rule (which says what and why), a recipe
says how, what it risks, how long it takes and what comes first. Minutes are hand-set estimates
of a Claude Code session, used to order and batch the roadmap, never a promise."""

import functools
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

RECIPES_DIR = Path(__file__).parent / "recipes"

# What a change risks; `decision` stops and asks the user.
CONFIG, REFACTOR, BEHAVIOUR, DECISION = "config", "refactor", "behaviour", "decision"
RISK_LABELS = {
    CONFIG: "settings, CI, docs or tests only",
    REFACTOR: "pure refactor",
    BEHAVIOUR: "behaviour change",
    DECISION: "product decision: ask the user first",
}
DEFAULT_MINUTES = 15


@dataclass(frozen=True)
class Recipe:
    rule: str
    summary: str  # one line in plain words, for the person
    risk: str
    steps: tuple[str, ...]
    passing: str = ""  # an example that passes the rule
    minutes: int = DEFAULT_MINUTES  # whatever the number of places
    minutes_per_place: int = 0
    after: tuple[str, ...] = ()  # rules to close first when they are open too
    quote: bool = True  # False: its places hold secrets, never quoted
    sensitive: bool = False  # a flaw: never published as a public issue
    seen: str = ""  # pattern of the right way, to find the repo's own example
    seen_in: tuple[str, ...] = ()


@functools.cache
def load_recipes(directory: Path = RECIPES_DIR) -> Mapping[str, Recipe]:
    found: dict[str, Recipe] = {}
    for path in sorted(directory.glob("*.toml")):
        for rule_id, table in tomllib.loads(path.read_text(encoding="utf-8")).items():
            found[rule_id] = _recipe(rule_id, table)
    return found


def _recipe(rule_id: str, table: dict[str, Any]) -> Recipe:
    lists = {
        name: tuple(table.pop(name)) for name in ("steps", "after", "seen_in") if name in table
    }
    fields: dict[str, Any] = dict(table) | dict(lists)
    fields["passing"] = str(table.get("passing", "")).strip("\n")
    return Recipe(rule_id, **fields)


def recipe_for(rule_id: str, title: str) -> Recipe:
    """The rule's recipe; a rule without one (another grid) asks before anything, and may be a
    flaw: never published on a doubt."""
    steps = (f"Read `ion repo standard {rule_id}`, what passes it.",)
    return load_recipes().get(rule_id) or Recipe(rule_id, title, DECISION, steps, sensitive=True)
