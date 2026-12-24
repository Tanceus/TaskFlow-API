import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_docs_do_not_contain_local_windows_paths():
    found = [
        f"{doc.name}: {line.strip()}"
        for doc in ROOT.glob("*.md")
        for line in doc.read_text(encoding="utf-8").splitlines()
        if re.search(r"\b[A-Za-z]:\\", line)
    ]
    assert found == []


def test_frontend_proxy_default_matches_the_compose_port():
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    vite = (ROOT / "frontend" / "vite.config.js").read_text(encoding="utf-8")
    port = re.search(r"API_PORT:-(\d+)", compose).group(1)
    assert f'|| "http://127.0.0.1:{port}"' in vite
