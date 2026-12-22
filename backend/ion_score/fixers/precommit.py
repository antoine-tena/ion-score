"""A hook added to a repo's pre-commit config, or the config written when there is none."""

import re

import yaml

from ion_score.facts import Repo
from ion_score.shell import IonError

PRE_COMMIT = (".pre-commit-config.yaml", ".pre-commit-config.yml")
ENTRY = re.compile(r"(?m)^([ \t]*)-\s+repo:")


def add_hook(repo: Repo, source: str, rev: str, hook: str) -> list[str]:
    """The hook `hook` of `source` at `rev`, indented as the config's own entries. Appended as
    text, so that comments stay: refused when the file would not read back with one more entry."""
    names = repo.matching(*PRE_COMMIT)
    name = names[0] if names else PRE_COMMIT[0]
    text = repo.text(name) if names else "repos:\n"
    entry = ENTRY.search(text)
    indent = entry.group(1) if entry else "  "
    added = (
        f"{text.rstrip(chr(10))}\n{indent}- repo: {source}\n{indent}  rev: {rev}\n"
        f"{indent}  hooks:\n{indent}    - id: {hook}\n"
    )
    before = _entries(text)
    if before is None or _entries(added) != before + 1:
        raise IonError(f"{name} left as it is: `repos:` must be a list and its last key")
    (repo.root / name).write_text(added, encoding="utf-8")
    return [name]


def _entries(text: str) -> int | None:
    """The number of `repos` of a config; None when it does not read as one."""
    try:
        config = yaml.safe_load(text)
    except yaml.YAMLError:
        return None
    if not isinstance(config, dict) or "repos" not in config:
        return None
    repos = config["repos"] or []
    return len(repos) if isinstance(repos, list) else None
