"""What every session of a coding agent loads before the first question, against its budget.

Three measures, each against a figure Claude Code's documentation gives (checked 2026-12-22):
- a `CLAUDE.md` with what it imports, under 200 lines ("target under 200 lines per CLAUDE.md
  file", imports load with it);
- all the instructions loaded at launch (that file, and the rules without `paths`), at most
  40,000 characters: where Claude Code warns on a 200K window, its figure for one file held
  here over the sum;
- the skills' descriptions, at most 1% of a 200K window, 2,000 tokens: past it Claude Code
  drops descriptions.
Characters are counted, not tokens: deterministic and offline. 3.5 characters per token is the
glossary's figure for the older tokenizer; newer ones give more tokens for the same text, so
the estimate errs on the side of letting through.
"""

import re
from pathlib import PurePosixPath

import yaml

from ion_score.facts import Repo

MAIN_FILES = ("CLAUDE.md", ".claude/CLAUDE.md")
# Read in place of CLAUDE.md when the repo has none.
FALLBACK_FILE = "AGENTS.md"
RULE_FILES = ".claude/rules/**/*.md"
SKILL_FILES = (".claude/skills/*/SKILL.md", ".claude/commands/**/*.md")
MAIN_MAX_LINES = 199
LAUNCH_MAX_CHARS = 40_000
SKILL_LISTING_MAX_TOKENS = 2_000
CHARS_PER_TOKEN = 3.5
# Claude Code cuts one skill's `description` and `when_to_use` past this.
SKILL_DESCRIPTION_MAX_CHARS = 1_536
IMPORT_MAX_HOPS = 4

FRONTMATTER = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n", re.DOTALL)
# Claude Code strips block comments before loading a file, and imports nothing from code.
BLOCK_COMMENT = re.compile(r"^<!--.*?-->[ \t]*\n?", re.DOTALL | re.MULTILINE)
CODE = re.compile(r"^```.*?^```|`[^`\n]*`", re.DOTALL | re.MULTILINE)
IMPORT = re.compile(r"(?<![\w@])@((?:\\ |[^\s`])+)")


def excesses(repo: Repo) -> list[str] | None:
    """Each budget passed, with its figure; None when the repo loads nothing of its own."""
    mains = [name for name in MAIN_FILES if name in repo.files]
    if not mains and FALLBACK_FILE in repo.files:
        mains = [FALLBACK_FILE]
    rules = [name for name in repo.matching(RULE_FILES) if not _frontmatter(repo, name)[0]]
    skills = repo.matching(*SKILL_FILES)
    if not (mains or rules or skills):
        return None
    found: list[str] = []
    loaded: dict[str, str] = {}
    for main in mains:
        texts = _with_imports(repo, main)
        lines = sum(len(text.splitlines()) for text in texts.values())
        if lines > MAIN_MAX_LINES:
            found.append(f"{main} ({lines} lines with its imports, budget {MAIN_MAX_LINES})")
        loaded |= texts
    for rule in rules:
        loaded |= _with_imports(repo, rule)
    if (chars := sum(map(len, loaded.values()))) > LAUNCH_MAX_CHARS:
        largest = max(loaded, key=lambda name: len(loaded[name]))
        found.append(
            f"{largest} (the largest of {chars:,} characters loaded at launch, "
            f"budget {LAUNCH_MAX_CHARS:,})"
        )
    tokens = round(sum(_listed_chars(repo, name) for name in skills) / CHARS_PER_TOKEN)
    if tokens > SKILL_LISTING_MAX_TOKENS:
        found.append(
            f"{skills[0].rsplit('/', 2)[0]} (about {tokens:,} tokens of skill descriptions, "
            f"budget {SKILL_LISTING_MAX_TOKENS:,})"
        )
    return found


def _with_imports(repo: Repo, name: str, hops: int = 0) -> dict[str, str]:
    """A file and what it imports from the repo, as loaded: {path: text}."""
    text = BLOCK_COMMENT.sub("", FRONTMATTER.sub("", repo.text(name)))
    loaded = {name: text}
    if hops == IMPORT_MAX_HOPS:
        return loaded
    for found in IMPORT.finditer(CODE.sub("", text)):
        target = _resolved(PurePosixPath(name).parent, found.group(1).replace("\\ ", " "))
        if target in repo.files and target not in loaded:
            loaded |= _with_imports(repo, target, hops + 1)
    return loaded


def _resolved(folder: PurePosixPath, written: str) -> str:
    """An import's path from the repo's root; a sentence's closing mark left out."""
    parts: list[str] = []
    for part in (folder / written.rstrip(".,;:)")).parts:
        if part == ".." and parts:
            parts.pop()
        else:
            parts.append(part)
    return "/".join(parts)


def _frontmatter(repo: Repo, name: str) -> tuple[bool, dict[str, object]]:
    """Whether the file is scoped by `paths`, and its frontmatter ({} when unreadable)."""
    found = FRONTMATTER.match(repo.text(name))
    if not found:
        return False, {}
    try:
        fields = yaml.safe_load(found.group(1))
    except yaml.YAMLError:
        return False, {}
    if not isinstance(fields, dict):
        return False, {}
    return bool(fields.get("paths")), fields


def _listed_chars(repo: Repo, name: str) -> int:
    """What a skill adds to the listing: nothing when only the person can call it."""
    fields = _frontmatter(repo, name)[1]
    if fields.get("disable-model-invocation") is True:
        return 0
    said = [str(fields.get(key) or "") for key in ("description", "when_to_use")]
    return min(sum(map(len, said)), SKILL_DESCRIPTION_MAX_CHARS)
