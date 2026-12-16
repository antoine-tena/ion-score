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

from ion_score import checks, ui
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
FALSE_POSITIVE = 'ion repo waive {rule} --paths <file> --permanent --reason "false positive: …"'


def screen(report: Report) -> list[str]:
    items = report.roadmap()
    lines: list[str] = []
    title = ui.paint("ion-repo roadmap", ui.FIRE, bold=True)
    lines.append(f"\n  {title}  {ui.paint(f'{len(items)} gap(s) for Claude', ui.GLOW, bold=True)}")
    if not items:
        scripted = sum(found.by_script for found in report.gaps)
        rest = f"; {scripted} closed by script: ion repo fix" if scripted else ""
        lines.append(ui.paint(f"  Nothing that needs judgment{rest}.", ui.STONE))
        return lines
    lines.append(ui.paint("  Sure gaps first, then the smallest; each one +1 rule met.", ui.STONE))
    logs = checks.reverted(Path(report.root)) if report.reverted else {}
    for number, found in enumerate(items, 1):
        mark = ui.paint("  to confirm", ui.FIRE) if found.confirm else ""
        lines.append(
            f"\n  {number}. {ui.paint(found.rule, ui.EMBER, bold=True)}  {found.title}{mark}"
        )
        lines.append(ui.paint(f"     why: {found.why}", ui.STONE_LIGHT))
        for location in found.locations[:SHOWN_LOCATIONS]:
            lines.append(ui.paint(f"     {location}", ui.STONE))
        if (more := len(found.locations) - SHOWN_LOCATIONS) > 0:
            lines.append(
                ui.paint(f"     … and {more} more (ion repo score --rule {found.rule})", ui.STONE)
            )
        if found.detail:
            lines.append(ui.paint(f"     {found.detail}", ui.STONE))
        if log := logs.get(found.rule):
            lines.append(
                ui.paint(f"     ion repo fix's commit broke a check, set aside: {log}", ui.STONE)
            )
        lines.append(ui.paint(f"     done when: ion repo score --rule {found.rule}", ui.STONE))
    lines.append(ui.paint("\n  One at a time with Claude Code: /repo:modernize", ui.STONE))
    lines.append(ui.paint(f"  A false positive: {FALSE_POSITIVE.format(rule='<ID>')}", ui.STONE))
    return lines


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
    items = [found for found in report.roadmap() if _marker(found.rule) not in tracked]
    if not items:
        return []
    numbered = list(enumerate(items, int(match.group(1))))
    following = numbered[-1][0] + 1
    text = NEXT_FREE.sub(f"Next free: {ticket_id(root, following)}", text, count=1)
    if legacy:
        blocks = [_block(ticket_id(root, number), found, day) for number, found in numbered]
        text = text.replace(NORMAL_SECTION, NORMAL_SECTION + "\n\n" + "\n\n".join(blocks), 1)
    else:
        for number, found in numbered:
            _write_file(root, number, found, day)
    index.write_text(text, encoding="utf-8")
    return [ticket_id(root, number) for number, _ in numbered]


def _folder_text(root: Path) -> str:
    paths = (root / TICKETS_DIR).glob("*.md")
    return "".join(path.read_text(encoding="utf-8") for path in paths)


def _write_file(root: Path, number: int, found: Finding, day: str) -> None:
    written_id = ticket_id(root, number)
    stem = written_id.replace("#", "-")
    subject = slug(found.title)
    name = f"{stem}-{subject}.md" if subject else f"{stem}.md"
    heading = f"# {written_id} · {found.title}"
    lines = _fields(found, day)
    lines.insert(1, NORMAL_PRIORITY)
    (root / TICKETS_DIR).mkdir(parents=True, exist_ok=True)
    (root / TICKETS_DIR / name).write_text("\n".join([heading, *lines, ""]), encoding="utf-8")


def _marker(rule_id: str) -> str:
    return f"grid rule `{rule_id}`"


def _block(written_id: str, found: Finding, day: str) -> str:
    """A ticket of the former single file, where its section says the priority."""
    return "\n".join([f"### {written_id} · {found.title}", *_fields(found, day)])


def _fields(found: Finding, day: str) -> list[str]:
    where = "\n".join(f"- [ ] `{location}`" for location in found.locations)
    confirm = " Candidates to confirm: a false positive is dismissed by a waiver." * found.confirm
    lines = [
        "- **Type**: improvement",
        "- **Status**: todo",
        f"- **Opened**: {day}",
        "- **Effort**: S · **Owner**: — · **Due**: —",
        f"- **Origin**: ion repo score --roadmap, {_marker(found.rule)}",
        "",
        f"{found.why}{confirm} Source: {found.source}. Done when `ion repo score --rule "
        f"{found.rule}` "
        "passes and the checks stay green (`/repo:modernize`).",
    ]
    if where:
        lines += ["", where]
    return lines
