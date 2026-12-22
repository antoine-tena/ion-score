"""The context pack of one gap (ion-repo#T-202): all a session needs to close it without
exploring the repo. The rule (why, recipe, a passing example), the places with the lines around
each, the repo's own passing example when one exists, and the command that proves it closed.

Secrets never travel: the places of a rule about secrets are named, not quoted, a secret file is
never read into a pack, and a value assigned to a secret's name is masked."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import PurePosixPath

from ion_score.facts import Repo
from ion_score.recipe import RISK_LABELS, Recipe
from ion_score.score import Finding

CONTEXT_LINES = 5
# A place without a line number (a whole file): its beginning.
FILE_HEAD_LINES = 30
EXCERPT_LINE_MAX_LENGTH = 160
PLACE_PATTERN = re.compile(r"^(?P<path>.*?)(?::(?P<line>\d+))?(?: \([^)]*\))?$")
SECRET_FILE_PATTERNS = (
    ".env", ".env.*", "*.env", "*.pem", "*.key", "*.p12", "*.pfx", "id_rsa*", "id_ed25519*",
    "credentials*.json", "secrets.*",
)  # fmt: skip
# A name that says its value is secret, up to the sign that gives it.
SECRET_NAME_PATTERN = re.compile(
    r"(?i)(?:secret|token|passw(?:or)?d|api_?key|private_?key|credential|dsn)[\w\"'\]]*\s*[:=]"
)
LITERAL_PATTERN = re.compile(r"([\"'])((?:(?!\1).)*)\1")
# A literal that only names an environment variable (`"SECRET_KEY"`): no value in it.
VARIABLE_NAME_PATTERN = re.compile(r"[A-Z][A-Z0-9_]*")
# An unquoted value (YAML, env files, Containerfiles), a variable reference apart.
BARE_VALUE_PATTERN = re.compile(r"^(\s*)(?![\s\"'$\[{<|>])[^\s#]+")
# Where an unquoted word after the sign is code, not the value itself.
CODE_SUFFIXES = frozenset({".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".vue"})
KNOWN_TOKEN_PATTERN = re.compile(
    r"\b(?:gh[pousr]_|github_pat_|sk_live_|sk_test_|rk_live_|xox[abp]-|AKIA|AIza)[\w-]{8,}"
)
# A password inside a URL (`postgres://user:password@host`).
URL_PASSWORD_PATTERN = re.compile(r"(://[^/\s:@]+:)[^/\s@]+@")
MASK = "…"


@dataclass(frozen=True)
class Excerpt:
    path: str
    first_line: int
    lines: tuple[str, ...]


@dataclass(frozen=True)
class ContextPack:
    rule: str
    title: str
    why: str
    recipe: Recipe
    places: tuple[str, ...]
    excerpts: tuple[Excerpt, ...]
    seen: str  # `path:line` where the repo already does it right, or ""
    proof: str
    detail: str = ""
    confirm: bool = False
    how: str = ""  # the rule's own `[fix] recipe`, in a sentence


def build(repo: Repo, found: Finding, recipe: Recipe) -> ContextPack:
    return ContextPack(
        rule=found.rule,
        title=found.title,
        why=found.why,
        recipe=recipe,
        places=found.locations,
        excerpts=excerpts(repo, found.locations) if recipe.quote else (),
        seen=seen_example(repo, recipe, found.locations),
        proof=f"ion repo score --rule {found.rule}",
        detail=found.detail,
        confirm=found.confirm,
        how=found.recipe,
    )


def place(location: str) -> tuple[str, int | None]:
    """`path`, `path:line` or followed by a remark."""
    found = PLACE_PATTERN.match(location)
    if found is None:
        return location, None
    return found["path"], int(found["line"]) if found["line"] else None


def is_secret_file(path: str) -> bool:
    name = PurePosixPath(path).name
    if name.endswith((".example", ".sample", ".template")):
        return False
    return any(fnmatchcase(name, pattern) for pattern in SECRET_FILE_PATTERNS)


def redact(line: str, path: str = "") -> str:
    """The line with what looks like a secret masked: a last guard, not a secret scanner."""
    if named := SECRET_NAME_PATTERN.search(line):
        value = LITERAL_PATTERN.sub(_masked, line[named.end() :])
        if PurePosixPath(path).suffix not in CODE_SUFFIXES:
            value = BARE_VALUE_PATTERN.sub(rf"\1{MASK}", value)
        line = line[: named.end()] + value
    line = URL_PASSWORD_PATTERN.sub(rf"\1{MASK}@", line)
    return KNOWN_TOKEN_PATTERN.sub(MASK, line)


def _masked(literal: re.Match[str]) -> str:
    quote, content = literal[1], literal[2]
    if not content or VARIABLE_NAME_PATTERN.fullmatch(content):
        return literal[0]
    return f"{quote}{MASK}{quote}"


def excerpts(repo: Repo, locations: Iterable[str]) -> tuple[Excerpt, ...]:
    """The lines around each place, overlapping ones merged, file by file."""
    spans: dict[str, list[tuple[int, int]]] = {}
    for location in locations:
        path, line = place(location)
        if path not in repo.files or is_secret_file(path) or not repo.is_code(path):
            continue
        span = (
            (max(1, line - CONTEXT_LINES), line + CONTEXT_LINES) if line else (1, FILE_HEAD_LINES)
        )
        spans.setdefault(path, []).append(span)
    return tuple(
        _excerpt(path, repo.text(path).splitlines(), span)
        for path, found in spans.items()
        for span in _merged(found)
    )


def _merged(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    merged: list[tuple[int, int]] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def _excerpt(path: str, text_lines: list[str], span: tuple[int, int]) -> Excerpt:
    start, end = span
    shown = [redact(line, path)[:EXCERPT_LINE_MAX_LENGTH] for line in text_lines[start - 1 : end]]
    return Excerpt(path, start, tuple(shown))


def seen_example(repo: Repo, recipe: Recipe, locations: Iterable[str]) -> str:
    """The first place of the repo already written the right way, outside the gap's places."""
    if not recipe.seen:
        return ""
    pattern = re.compile(recipe.seen, re.MULTILINE)
    faulty = {place(location) for location in locations}
    for path in repo.matching(*recipe.seen_in):
        if is_secret_file(path) or not repo.is_code(path):
            continue
        text = repo.text(path)
        for found in pattern.finditer(text):
            line = text.count("\n", 0, found.start()) + 1
            if (path, line) not in faulty and (path, None) not in faulty:
                return f"{path}:{line}"
    return ""


def body(pack: ContextPack) -> list[str]:
    """The pack as plain text lines: what a session reads, nothing decorative."""
    lines = [f"risk: {pack.recipe.risk} ({RISK_LABELS[pack.recipe.risk]})", f"why: {pack.why}"]
    if pack.detail:
        lines.append(f"found: {pack.detail}")
    if pack.confirm:
        lines.append(
            "to confirm: the detector is approximate, judge each place once; a false positive "
            "is waived, with the user's yes."
        )
    lines += ["recipe:", *(f"- {step}" for step in pack.recipe.steps)]
    if pack.recipe.passing:
        lines += ["passing example:", "```", pack.recipe.passing, "```"]
    if pack.seen:
        lines.append(f"this repo already does it right in {pack.seen}")
    if pack.places:
        lines.append("places: " + ", ".join(pack.places))
    if not pack.recipe.quote:
        lines.append("(not quoted: these places hold secrets)")
    for excerpt in pack.excerpts:
        lines += _numbered(excerpt)
    lines.append(f"proof: {pack.proof}")
    return lines


def _numbered(excerpt: Excerpt) -> list[str]:
    numbered = [
        f"{number}| {line}" for number, line in enumerate(excerpt.lines, excerpt.first_line)
    ]
    return [f"--- {excerpt.path}", *numbered]
