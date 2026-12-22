"""The score's colour bands and its README badge: a number frozen in the image's address, or a
shields.io endpoint badge whose JSON the CI or a bot keeps current."""

import json
import urllib.parse

from ion_score import ui
from ion_score.shell import IonError

# Lighthouse's bands: 0-49 poor, 50-89 fair, 90-100 good
# (https://developer.chrome.com/docs/lighthouse/performance/performance-scoring).
SCORE_GOOD_MIN = 90
SCORE_FAIR_MIN = 50
BADGE_COLORS = {"good": "brightgreen", "fair": "orange", "poor": "red", "": "lightgrey"}
TERMINAL_COLORS = {"good": ui.MOSS, "fair": ui.FIRE, "poor": ui.EMBER, "": ui.STONE}
BADGE_LABEL = "ion score"
BADGE_ALT = "ion repo score"
BADGE_LINK = "https://github.com/antoine-tena/ion-repo"
SHIELDS_URL = "https://img.shields.io"
# The version of shields.io's endpoint format (https://shields.io/badges/endpoint-badge).
ENDPOINT_SCHEMA = 1


def band(score: int | None) -> str:
    """ "good", "fair" or "poor"; "" when no rule applies."""
    if score is None:
        return ""
    if score >= SCORE_GOOD_MIN:
        return "good"
    return "fair" if score >= SCORE_FAIR_MIN else "poor"


def static_markdown(score: int | None) -> str:
    value = "n/a" if score is None else f"{score}%2F100"
    label = BADGE_LABEL.replace(" ", "_")
    return _linked(f"{SHIELDS_URL}/badge/{label}-{value}-{BADGE_COLORS[band(score)]}")


def endpoint_json(score: int | None) -> str:
    """What shields.io reads at the endpoint's address: the CI or a bot publishes it."""
    payload = {
        "schemaVersion": ENDPOINT_SCHEMA,
        "label": BADGE_LABEL,
        "message": "n/a" if score is None else f"{score}/100",
        "color": BADGE_COLORS[band(score)],
    }
    return json.dumps(payload)


def endpoint_markdown(url: str) -> str:
    """The badge that reads its JSON at `url`, a public https address."""
    address = urllib.parse.urlsplit(url)
    if address.scheme != "https" or not address.netloc:
        raise IonError(f"--endpoint takes the https address of the badge's JSON, not {url!r}")
    return _linked(f"{SHIELDS_URL}/endpoint?url={urllib.parse.quote(url, safe='')}")


def _linked(image: str) -> str:
    return f"[![{BADGE_ALT}]({image})]({BADGE_LINK})"
