from pathlib import Path

from ion_score import context_pack, score
from ion_score.context_pack import excerpts, place, redact
from ion_score.facts import read_repo
from ion_score.recipe import recipe_for
from tests.roadmap_repos import SHOP, make

NUMBERED = "".join(f"line {number}\n" for number in range(1, 41))


def pack_of(root: Path, rule_id: str) -> context_pack.ContextPack:
    found = score.rule_finding(score.score_repo(root), rule_id)
    assert found is not None
    return context_pack.build(read_repo(root), found, recipe_for(rule_id, found.title))


def test_a_place_is_a_path_a_line_or_a_remark() -> None:
    assert place("a/b.py:12") == ("a/b.py", 12)
    assert place("compose.yaml (web)") == ("compose.yaml", None)
    assert place("Containerfile") == ("Containerfile", None)


def test_five_lines_around_each_place_overlaps_merged(tmp_path: Path) -> None:
    repo = read_repo(make(tmp_path, {"long.py": NUMBERED}))

    near, far = excerpts(repo, ["long.py:3", "long.py:10", "long.py:30"])

    assert (near.first_line, near.lines[-1], len(near.lines)) == (1, "line 15", 15)
    assert (far.first_line, far.lines[-1], len(far.lines)) == (25, "line 35", 11)


def test_a_secret_file_is_never_read_into_a_pack(tmp_path: Path) -> None:
    repo = read_repo(make(tmp_path, {".env": "KEY=not-a-real-one\n", "id.pem": "x\n"}))

    assert excerpts(repo, [".env", "id.pem", "missing.py:1"]) == ()


def test_values_of_secret_names_are_masked() -> None:
    assert redact('API_KEY = "not-a-real-key"') == 'API_KEY = "…"'
    assert redact("{'password': 'not-real'}") == "{'password': '…'}"
    assert redact("url = 'postgres://app:not-real@db/shop'") == "url = 'postgres://app:…@db/shop'"
    assert redact("total = 'ten'") == "total = 'ten'"
    fallback = 'SECRET_KEY = os.environ.get("SECRET_KEY", "not-a-real-key")'
    assert redact(fallback, "a.py") == 'SECRET_KEY = os.environ.get("SECRET_KEY", "…")'
    assert redact("  POSTGRES_PASSWORD: not-real", "compose.yaml") == "  POSTGRES_PASSWORD: …"
    assert redact("  DB_PASSWORD: ${DB_PASSWORD}", "compose.yaml").endswith("${DB_PASSWORD}")
    assert redact("token = read_token()", "a.py") == "token = read_token()"


def test_a_pack_holds_the_rule_the_places_and_the_proof(tmp_path: Path) -> None:
    root = make(tmp_path, {**SHOP, "ok.py": "try:\n    pass\nexcept ValueError:\n    pass\n"})

    text = "\n".join(context_pack.body(pack_of(root, "BARE-EXCEPT")))

    assert "risk: behaviour (behaviour change)" in text
    assert "recipe:\n- Read what the `try` block can raise" in text
    assert "this repo already does it right in ok.py:3" in text
    assert "places: app.py:3\n--- app.py\n1| try:\n2|     pass\n3| except:" in text
    assert text.endswith("proof: ion repo score --rule BARE-EXCEPT")


def test_the_places_of_a_secret_rule_are_named_not_quoted(tmp_path: Path) -> None:
    settings = 'SECRET_KEY = "not-a-real-key"\n'
    root = make(tmp_path, {**SHOP, "manage.py": "", "shop/settings.py": settings})

    pack = pack_of(root, "DJANGO-SECRET-KEY")

    assert pack.places == ("shop/settings.py:1",)
    assert "not-a-real-key" not in "\n".join(context_pack.body(pack))
