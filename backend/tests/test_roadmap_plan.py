import json
from pathlib import Path

import pytest

from ion_score import agents_file, cli, roadmap_plan, score
from ion_score.shell import IonError
from tests.roadmap_repos import QUERY, SHOP, TRY, make

# No tests at all: what changes code waits for them.
UNTESTED = {name: text for name, text in SHOP.items() if not name.startswith("tests/")}


def plan_of(root: Path) -> roadmap_plan.Plan:
    return roadmap_plan.build(score.score_repo(root))


def test_tests_come_before_a_change_of_behaviour(tmp_path: Path) -> None:
    plan = plan_of(make(tmp_path, UNTESTED))

    rules = [item.rule for item in plan.items]
    assert rules.index("TESTS-PRESENT") < rules.index("BARE-EXCEPT")
    assert next(item for item in plan.items if item.rule == "BARE-EXCEPT").after == (
        "TESTS-PRESENT",
    )


def test_each_item_is_estimated_and_the_cheapest_sure_one_comes_first(tmp_path: Path) -> None:
    plan = plan_of(make(tmp_path, {**SHOP, "db.py": QUERY}))

    sure = [item for item in plan.items if not item.pack.confirm]
    assert all(item.minutes > 0 and item.tokens > 300 for item in plan.items)
    assert [item.tokens for item in sure] == sorted(item.tokens for item in sure)
    assert plan.items[-1].rule == "SQL-PARAMETERS"
    assert plan.points > 0


def test_many_places_are_cut_into_batches_of_under_an_hour(tmp_path: Path) -> None:
    files = {f"part{number}.py": QUERY for number in range(20)}

    plan = plan_of(make(tmp_path, {**SHOP, **files}))

    sql = next(item for item in plan.items if item.rule == "SQL-PARAMETERS")
    assert [len(batch.places) for batch in sql.batches] == [5, 5, 5, 5]
    assert all(batch.minutes < 60 for batch in sql.batches)
    assert sql.minutes == sum(batch.minutes for batch in sql.batches)
    assert sql.truncated


def test_a_budget_takes_the_set_that_gains_the_most(tmp_path: Path) -> None:
    plan = plan_of(make(tmp_path, {**UNTESTED, "db.py": QUERY}))
    minutes = {item.rule: item.minutes for item in plan.items}

    items, left = roadmap_plan.within(plan, minutes["TESTS-PRESENT"] + minutes["BARE-EXCEPT"])
    small, _ = roadmap_plan.within(plan, minutes["TESTS-PRESENT"] - 1)

    assert "TESTS-PRESENT" in {item.rule for item in items}
    assert sum(item.minutes for item in items) <= minutes["TESTS-PRESENT"] + 10
    assert len(items) + len(left) == len(plan.items)
    # Without the safety net, nothing that changes behaviour is chosen.
    assert all("TESTS-PRESENT" not in item.after for item in small)


@pytest.mark.parametrize(
    ("text", "minutes"), [("2h", 120), ("1h30", 90), ("45m", 45), ("90min", 90), ("20", 20)]
)
def test_a_budget_is_read_in_hours_or_minutes(text: str, minutes: int) -> None:
    assert roadmap_plan.minutes_of(text) == minutes


@pytest.mark.parametrize("text", ["", "soon", "0", "2d", "-1h"])
def test_a_budget_that_is_no_duration_is_refused(text: str) -> None:
    with pytest.raises(IonError, match="--budget"):
        roadmap_plan.minutes_of(text)


def test_for_claude_counts_its_tokens_and_paints_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make(tmp_path, SHOP)

    assert cli.main(["grade", str(root), "--for-claude"]) == 0

    text = capsys.readouterr().out
    assert text.startswith("roadmap: 1 gap(s), score ")
    assert "this document ~" in text and "## 1. BARE-EXCEPT" in text
    assert "\x1b[" not in text


def test_json_holds_the_packs_inline(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make(tmp_path, SHOP)

    assert cli.main(["grade", str(root), "--roadmap", "--json"]) == 0

    document = json.loads(capsys.readouterr().out)
    (item,) = document["items"]
    assert document["schema"] == 1 and item["rule"] == "BARE-EXCEPT"
    assert item["excerpts"][0]["path"] == "app.py"
    assert item["proof"] == "ion repo score --rule BARE-EXCEPT"
    assert item["batches"][0]["places"] == ["app.py:3"]


def test_the_budget_is_said_on_the_screen(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make(tmp_path, {**SHOP, "db.py": QUERY})

    assert cli.main(["grade", str(root), "--budget", "10m"]) == 0

    text = capsys.readouterr().out
    assert "1 of them in 10 min (10 min)" in text and "Left for later: SQL-PARAMETERS" in text


def test_the_agents_file_is_written_again_never_over_a_persons(tmp_path: Path) -> None:
    root = make(tmp_path, SHOP)
    path = root / agents_file.AGENTS_ROADMAP_PATH

    assert cli.main(["grade", str(root), "--write-agents"]) == 0
    first = path.read_text()
    (root / "app.py").write_text(TRY.replace("except:", "except ValueError:"))
    assert cli.main(["grade", str(root), "--write-agents"]) == 0

    assert "## 1. BARE-EXCEPT" in first and "`app.py:3`" in first and "except:\n" not in first
    assert "Nothing that needs judgment is left." in path.read_text()
    path.write_text("# mine\n")
    assert cli.main(["grade", str(root), "--write-agents"]) == cli.EXIT_FAILURE
    assert path.read_text() == "# mine\n"


def test_a_ticket_carries_its_estimate_and_recipe(tmp_path: Path) -> None:
    index = "# Backlog\n\n**Next free: shop#T-07.**\n"
    root = make(tmp_path, {**SHOP, "docs/backlog/README.md": index})

    assert cli.main(["grade", str(root), "--roadmap", "--write"]) == 0

    (ticket,) = (root / "docs/backlog/tickets").glob("*.md")
    text = ticket.read_text()
    assert "- **Effort**: XS" in text and "Recipe: " in text
    assert "Risk: behaviour change." in text
