import re
import tomllib

from ion_score.model import load_rules
from ion_score.recipe import CONFIG, DECISION, RECIPES_DIR, RISK_LABELS, load_recipes, recipe_for

SCORED = {rule.id: rule for rule in load_rules() if rule.is_scored}


def test_every_scored_rule_has_one_recipe_and_no_other_rule_has_one() -> None:
    written = [
        rule_id
        for path in RECIPES_DIR.glob("*.toml")
        for rule_id in tomllib.loads(path.read_text())
    ]

    assert sorted(written) == sorted(SCORED)


def test_each_recipe_holds() -> None:
    for recipe in load_recipes().values():
        assert recipe.risk in RISK_LABELS, recipe.rule
        assert recipe.summary and "\n" not in recipe.summary and recipe.steps, recipe.rule
        assert 0 < recipe.minutes <= 45, recipe.rule
        assert set(recipe.after) <= set(SCORED), recipe.rule
        assert bool(recipe.seen) == bool(recipe.seen_in), recipe.rule
        re.compile(recipe.seen)


def test_prerequisites_never_go_round_in_a_circle() -> None:
    before = {recipe.rule: set(recipe.after) for recipe in load_recipes().values()}
    while ready := [rule for rule, waits in before.items() if not waits & set(before)]:
        for rule in ready:
            del before[rule]

    assert before == {}


def test_security_flaws_are_never_published_and_secrets_never_quoted() -> None:
    recipes = load_recipes()

    assert all(
        recipes[rule.id].sensitive for rule in SCORED.values() if rule.theme == "app-security"
    )
    assert not recipes["DJANGO-SECRET-KEY"].quote
    assert not recipes["NO-TRACKED-ENV"].quote


def test_settings_only_an_admin_sees_are_never_published() -> None:
    read_on_the_forge = [
        rule.id
        for rule in SCORED.values()
        if str(rule.detector.get("check", "")).startswith(("forge_", "protected_branch"))
    ]

    assert {"DEPENDABOT-ALERTS", "PROTECTED-BRANCH"} <= set(read_on_the_forge)
    assert all(load_recipes()[rule_id].sensitive for rule_id in read_on_the_forge)


def test_no_recipe_text_would_notify_someone_on_a_forge() -> None:
    for recipe in load_recipes().values():
        for text in (recipe.summary, *recipe.steps):
            assert "@" not in re.sub(r"`[^`]*`", "", text), recipe.rule


def test_a_rule_without_a_recipe_asks_first() -> None:
    recipe = recipe_for("OTHER-RULE", "A rule of another grid")

    assert recipe.risk == DECISION and recipe.risk != CONFIG
    assert recipe.sensitive  # may be a flaw: not published on a doubt
