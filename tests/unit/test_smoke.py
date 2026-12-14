import tomllib
from pathlib import Path

from rabu import __version__


def test_package_has_version() -> None:
    project = Path(__file__).parents[2] / "pyproject.toml"
    assert __version__ == tomllib.loads(project.read_text(encoding="utf-8"))["project"]["version"]
