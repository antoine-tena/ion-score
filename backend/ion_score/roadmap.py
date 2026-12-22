"""`ion repo score --roadmap`: what no converter closes, handed to Claude as a short list.

Most of an agent's tokens go into exploring a repo to find what to do; the roadmap gives it the
places instead, so Claude pays to think, not to search. Each item has its rule, its why, where
to look (file and line) and how to prove it closed (`ion repo score --rule ID`). An approximate
detector's places are candidates "to confirm": Claude confirms or dismisses each in one look,
and a dismissal is a waiver on that path (`ion repo waive ID --paths … --permanent`), never flagged
again. `--write` turns the items into tickets, once each: a file per item in
`docs/backlog/tickets/` (ion-repo#T-454), or in the former single `docs/backlog/backlog.md` of a
repo not converted yet.
"""

import datetime
import re
import unicodedata
from pathlib import Path

from ion_score import checks, roadmap_plan, ui
from ion_score.recipe import RISK_LABELS
from ion_score.roadmap_plan import Item
from ion_score.score import FAILED, Finding, Report
from ion_score.shell import IonError
from ion_score.tickets import NEXT_FREE, ticket_id

BACKLOG_DIR = Path("docs") / "backlog"
LEGACY = BACKLOG_DIR / "backlog.md"
INDEX = BACKLOG_DIR / "README.md"
TICKETS_DIR = BACKLOG_DIR / "tickets"
NORMAL_SECTION = "## 🟡 Normal"
NORMAL_PRIORITY = "- **Priority**: 🟡 normal"
# A ticket file's slug, as ion-repo's `ticket_names` writes it (ion-repo imports this package).
SLUG_WORDS = 6
SLUG_LENGTH = 48
FILLERS = frozenset(
    {"a", "an", "the", "of", "to", "in", "on", "for", "and", "by", "with", "its", "is", "be",
     "le", "la", "les", "l", "un", "une", "des", "de", "du", "d", "et", "en", "au", "aux",
     "pour", "par", "sur", "dans", "ce", "qui", "que", "s"}
)  # fmt: skip
LIGATURES = str.maketrans({"œ": "oe", "Œ": "OE", "æ": "ae", "Æ": "AE", "ß": "ss"})
SHOWN_LOCATIONS = 5
# The backlog's effort sizes, by the minutes estimated; beyond, L.
EFFORT_MAX_MINUTES = (("XS", 15), ("S", 60), ("M", 240))
FALSE_POSITIVE = 'ion repo waive {rule} --paths <file> --permanent --reason "false positive: …"'


def screen(report: Report, budget: int | None = None) -> list[str]:
    """The planned roadmap for a person's terminal; `budget`: the minutes of one session."""
    plan = roadmap_plan.build(report)
    title = ui.paint("ion-repo roadmap", ui.FIRE, bold=True)
    count = ui.paint(f"{len(plan.items)} gap(s) for Claude", ui.GLOW, bold=True)
    lines = [f"\n  {title}  {count}"]
    if not plan.items:
        scripted = sum(found.by_script for found in report.gaps)
        rest = f"; {scripted} closed by script: ion repo fix" if scripted else ""
        lines.append(ui.paint(f"  Nothing that needs judgment{rest}.", ui.STONE))
        return lines
    order = f"  Prerequisites and sure gaps first, then the cheapest; each +{plan.points} points."
    lines.append(ui.paint(order, ui.STONE))
    items: list[Item] = list(plan.items)
    left: list[Item] = []
    if budget is not None:
        items, left = roadmap_plan.within(plan, budget)
        chosen = sum(item.minutes for item in items)
        lines.append(ui.paint(f"  {len(items)} of them in {budget} min ({chosen} min)", ui.STONE))
    logs = checks.reverted(Path(report.root)) if report.reverted else {}
    for number, item in enumerate(items, 1):
        lines += _screen_item(number, item, logs.get(item.rule))
    if left:
        later = ", ".join(f"{item.rule} ({item.minutes} min)" for item in left)
        lines.append(ui.paint(f"\n  Left for later: {later}", ui.STONE))
    lines.append(ui.paint("\n  One at a time with Claude Code: /repo:modernize", ui.STONE))
    lines.append(ui.paint(f"  A false positive: {FALSE_POSITIVE.format(rule='<ID>')}", ui.STONE))
    return lines


def _screen_item(number: int, item: Item, log: Path | None) -> list[str]:
    pack = item.pack
    mark = ui.paint("  to confirm", ui.FIRE) if pack.confirm else ""
    lines = [f"\n  {number}. {ui.paint(pack.rule, ui.EMBER, bold=True)}  {pack.title}{mark}"]
    lines.append(f"     {pack.recipe.summary}")
    lines.append(ui.paint(f"     why: {pack.why}", ui.STONE_LIGHT))
    if pack.how:
        lines.append(ui.paint(f"     how: {pack.how}", ui.STONE_LIGHT))
    cost = f"~{item.minutes} min · ~{item.tokens} tokens · {RISK_LABELS[pack.recipe.risk]}"
    if item.after:
        cost += f" · after {', '.join(item.after)}"
    if len(item.batches) > 1:
        cost += f" · {len(item.batches)} batches"
    details = [cost, *pack.places[:SHOWN_LOCATIONS]]
    if (more := len(pack.places) - SHOWN_LOCATIONS) > 0:
        details.append(f"… and {more} more (ion repo score --rule {pack.rule})")
    details += [f"first: ion repo fix --rule {rule}" for rule in item.first_by_script]
    if pack.detail:
        details.append(pack.detail)
    if log:
        details.append(f"ion repo fix's commit broke a check, set aside: {log}")
    details.append(f"done when: {pack.proof}")
    return lines + [ui.paint(f"     {line}", ui.STONE) for line in details]


def rule_screen(found: Finding | None, rule_id: str) -> list[str]:
    """`--rule ID`: the proof that a gap is closed, its places while it is open (`is_open`)."""
    if found is None:
        raise IonError(f"{rule_id}: not scored in this repo (unknown, or not for its stacks)")
    if not is_open(found):
        return [f"\n{ui.paint('✓', ui.MOSS, bold=True)} {rule_id}: {found.status}, {found.title}"]
    lines: list[str] = []
    lines.append(f"\n  {ui.paint(rule_id, ui.EMBER, bold=True)}  {found.title}")
    for location in found.locations:
        lines.append(ui.paint(f"    {location}", ui.STONE))
    if found.detail:
        lines.append(ui.paint(f"    {found.detail}", ui.STONE))
    if found.recipe:
        lines.append(ui.paint(f"    how: {found.recipe}", ui.STONE_LIGHT))
    return lines


def is_open(found: Finding) -> bool:
    return found.status == FAILED


def still_open(found: Finding) -> IonError:
    return IonError(f"{found.rule} still open ({len(found.locations) or 1} place(s))")


def destination(root: Path) -> Path:
    """Where `--write` puts the tickets: the former single file while it is there."""
    return LEGACY if (root / LEGACY).is_file() else TICKETS_DIR


def slug(title: str) -> str:
    """Lowercase ASCII words of the title, fillers dropped, short enough for a file name."""
    spelled = title.translate(LIGATURES)
    ascii_title = unicodedata.normalize("NFKD", spelled).encode("ascii", "ignore").decode()
    found = re.findall(r"[a-z0-9]+(?:\.[0-9]+)*", ascii_title.lower())
    meaningful = [word.replace(".", "-") for word in found if word not in FILLERS]
    kept: list[str] = []
    for word in meaningful[:SLUG_WORDS]:
        if len("-".join([*kept, word])) > SLUG_LENGTH:
            break
        kept.append(word)
    return "-".join(kept)


def write_tickets(root: Path, report: Report, today: datetime.date | None = None) -> list[str]:
    """One normal-priority ticket per roadmap item not tracked yet; returns their IDs."""
    legacy = destination(root) == LEGACY
    index = root / (LEGACY if legacy else INDEX)
    if not index.is_file():
        raise IonError(f"no {BACKLOG_DIR}/ in this repo: ion repo adopt sets it up")
    text = index.read_text(encoding="utf-8")
    match = NEXT_FREE.search(text)
    if match is None:
        raise IonError(f"{index.relative_to(root)}: no 'Next free: <repo>#T-NN'")
    if legacy and NORMAL_SECTION not in text:
        raise IonError(f"{LEGACY}: no '{NORMAL_SECTION}' section")
    day = (today or datetime.date.today()).isoformat()
    tracked = text if legacy else _folder_text(root)
    planned = roadmap_plan.build(report).items
    items = [item for item in planned if _marker(item.rule) not in tracked]
    if not items:
        return []
    numbered = list(enumerate(items, int(match.group(1))))
    following = numbered[-1][0] + 1
    text = NEXT_FREE.sub(f"Next free: {ticket_id(root, following)}", text, count=1)
    if legacy:
        blocks = [_block(ticket_id(root, number), item, day) for number, item in numbered]
        text = text.replace(NORMAL_SECTION, NORMAL_SECTION + "\n\n" + "\n\n".join(blocks), 1)
    else:
        for number, item in numbered:
            _write_file(root, number, item, day)
    index.write_text(text, encoding="utf-8")
    return [ticket_id(root, number) for number, _ in numbered]


def _folder_text(root: Path) -> str:
    paths = (root / TICKETS_DIR).glob("*.md")
    return "".join(path.read_text(encoding="utf-8") for path in paths)


def _write_file(root: Path, number: int, item: Item, day: str) -> None:
    written_id = ticket_id(root, number)
    stem = written_id.replace("#", "-")
    subject = slug(item.pack.title)
    name = f"{stem}-{subject}.md" if subject else f"{stem}.md"
    heading = f"# {written_id} · {item.pack.title}"
    lines = _fields(item, day)
    lines.insert(1, NORMAL_PRIORITY)
    (root / TICKETS_DIR).mkdir(parents=True, exist_ok=True)
    (root / TICKETS_DIR / name).write_text("\n".join([heading, *lines, ""]), encoding="utf-8")


def _marker(rule_id: str) -> str:
    return f"grid rule `{rule_id}`"


def _block(written_id: str, item: Item, day: str) -> str:
    """A ticket of the former single file, where its section says the priority."""
    return "\n".join([f"### {written_id} · {item.pack.title}", *_fields(item, day)])


def _effort(minutes: int) -> str:
    return next((size for size, most in EFFORT_MAX_MINUTES if minutes <= most), "L")


def _fields(item: Item, day: str) -> list[str]:
    pack = item.pack
    where = "\n".join(f"- [ ] `{location}`" for location in pack.places)
    confirm = " Candidates to confirm: a false positive is dismissed by a waiver." * pack.confirm
    source = f" Source: {item.source}." if item.source else ""
    lines = [
        "- **Type**: improvement",
        "- **Status**: todo",
        f"- **Opened**: {day}",
        f"- **Effort**: {_effort(item.minutes)} · **Owner**: — · **Due**: —",
        f"- **Origin**: ion repo score --roadmap, {_marker(pack.rule)}",
        "",
        f"{pack.why}{confirm}{source} Done when `{pack.proof}` passes and the checks stay green "
        "(`/repo:modernize`).",
        "",
        f"Risk: {RISK_LABELS[pack.recipe.risk]}.",
        *(f"Recipe: {step}" for step in pack.recipe.steps),
        *(["", f"How: {pack.how}"] if pack.how else []),
    ]
    if item.good_first_issue:
        lines.append("Good first issue: small and well placed (`/repo:good-first-issues`).")
    if where:
        lines += ["", where]
    return lines
