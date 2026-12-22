"""Small repos with known gaps, for the roadmap's tests."""

import subprocess
from pathlib import Path

TRY = "try:\n    pass\nexcept:\n    pass\n"
QUERY = 'def find(cursor, name):\n    cursor.execute(f"SELECT * FROM t WHERE n = {name}")\n'
SHOP = {
    "README.md": "# shop\n\n## Map\n- `app.py`: the app.\n",
    "LICENSE": "MIT\n",
    "pyproject.toml": '[project]\nname = "shop"\n\n[tool.ruff]\n\n[tool.mypy]\nstrict = true\n',
    "uv.lock": "",
    "app.py": TRY,
    "tests/test_app.py": "def test_app() -> None:\n    assert True\n",
}


def make(root: Path, files: dict[str, str], origin: str = "") -> Path:
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    for name, content in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(content)
    if origin:
        subprocess.run(["git", "-C", str(root), "remote", "add", "origin", origin], check=True)
    return root
