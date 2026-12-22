"""A hook added to a pre-commit config reads back as one more entry, whatever its indent."""

from pathlib import Path

import pytest
import yaml

from ion_score.facts import read_repo
from ion_score.fixers import ci, precommit, resolve
from ion_score.shell import IonError
from tests.fix_repos import make

# `pre-commit sample-config` writes its entries at the margin.
SAMPLE = "# hooks\nrepos:\n-   repo: local\n    hooks: []\n"


def repos(root: Path) -> list[dict[str, object]]:
    return list(yaml.safe_load((root / ".pre-commit-config.yaml").read_text())["repos"])


def test_a_hook_takes_the_indent_of_the_config_and_keeps_its_comments(tmp_path: Path) -> None:
    root = make(tmp_path, {".pre-commit-config.yaml": SAMPLE})

    precommit.add_hook(read_repo(root), "https://github.com/a/b", "v1", "c")

    assert repos(root)[-1] == {
        "repo": "https://github.com/a/b",
        "rev": "v1",
        "hooks": [{"id": "c"}],
    }
    assert (root / ".pre-commit-config.yaml").read_text().startswith("# hooks\n")


def test_a_config_whose_repos_is_not_last_is_left_as_it_is(tmp_path: Path) -> None:
    config = "repos:\n  - repo: local\n    hooks: []\nci:\n  skip: []\n"
    root = make(tmp_path, {".pre-commit-config.yaml": config})

    with pytest.raises(IonError, match="`repos:` must be a list and its last key"):
        precommit.add_hook(read_repo(root), "https://github.com/a/b", "v1", "c")

    assert (root / ".pre-commit-config.yaml").read_text() == config


def test_the_secret_scan_joins_a_config_written_at_the_margin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(resolve, "latest_release", lambda repo, major=None: "v8.0.0")
    root = make(tmp_path, {".pre-commit-config.yaml": SAMPLE})

    ci.add_secret_scan(read_repo(root))

    assert repos(root)[-1]["hooks"] == [{"id": "gitleaks"}]
