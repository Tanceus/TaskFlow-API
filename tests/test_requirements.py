from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _requirements(name: str) -> list[str]:
    lines = (ROOT / name).read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith(("#", "-r"))]


def test_every_dependency_is_pinned():
    unpinned = [
        line
        for name in ("requirements.txt", "requirements-dev.txt")
        for line in _requirements(name)
        if "==" not in line
    ]
    assert unpinned == []


def test_test_tools_are_not_installed_in_the_api_image():
    names = {line.split("==")[0].split(">=")[0] for line in _requirements("requirements.txt")}
    assert names.isdisjoint({"pytest", "httpx"})
