"""Keep the source inventory and the matching test guides navigable."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FEATURES = ROOT / "src/rabu/features"
TESTS = ROOT / "tests"


def test_each_feature_has_a_guide_and_tests():
    index = (FEATURES / "README.md").read_text(encoding="utf8")
    test_index = (TESTS / "README.md").read_text(encoding="utf8")
    for package in FEATURES.glob("*/__init__.py"):
        name = package.parent.name
        assert f"({name}/README.md)" in index
        assert f"({name}/README.md)" in test_index
        assert any((TESTS / name).glob("test_*.py")), name
        guide = (package.parent / "README.md").read_text(encoding="utf8")
        for module in package.parent.rglob("*.py"):
            if module.name != "__init__.py":
                assert f"({module.relative_to(package.parent).as_posix()})" in guide, module


def test_local_guide_links_resolve():
    for folder in (FEATURES, TESTS):
        for guide in folder.rglob("README.md"):
            for link in re.findall(r"\]\(([^)]+)\)", guide.read_text(encoding="utf8")):
                if "://" not in link:
                    target = link.split("#", 1)[0]
                    assert (guide.parent / target).exists(), (guide, link)
