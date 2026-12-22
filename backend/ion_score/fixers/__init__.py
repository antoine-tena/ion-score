"""The converters of `ion repo fix`, by name: what a script can close, closed by script.

A rule names its converter in its `[fix]` block (`converter = "…"`, or `ruff = "…"` codes); a
`recipe` there means only judgment closes the gap (Claude, through the roadmap). A converter
edits the files of the repo in place and returns the paths it changed; it never commits,
`ion repo fix` does, one commit per rule. `network` says it reaches the internet (a commit SHA
or an image digest to resolve), told before it starts.
"""

from collections.abc import Callable
from dataclasses import dataclass

from ion_score.facts import Repo


@dataclass(frozen=True)
class Fixer:
    name: str
    convert: Callable[[Repo], list[str]]
    summary: str  # the commit subject, after `fix(<RULE>): `
    network: bool = False


FIXERS: dict[str, Fixer] = {}


def register(fixer: Fixer) -> None:
    FIXERS[fixer.name] = fixer


# Each module registers its converters on import.
from ion_score.fixers import ci, containers, python, slimming, workflows  # noqa: E402, F401
