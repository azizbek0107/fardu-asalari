from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.spa import mount_spa


def make_client(tmp_path: Path) -> TestClient:
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<html>app</html>", encoding="utf-8")
    (tmp_path / "assets" / "main.js").write_text("js", encoding="utf-8")
    (tmp_path.parent / "secret.txt").write_text("secret", encoding="utf-8")
    app = FastAPI()

    @app.get("/api/v1/ping")
    def ping() -> dict[str, str]:
        return {"ok": "1"}

    mount_spa(app, tmp_path)
    return TestClient(app)


def test_spa_serves_files_and_falls_back_to_index(tmp_path: Path) -> None:
    client = make_client(tmp_path)
    assert client.get("/api/v1/ping").json() == {"ok": "1"}
    page = client.get("/hives/12")
    assert page.text == "<html>app</html>"
    assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
    asset = client.get("/assets/main.js")
    assert asset.text == "js" and "immutable" in asset.headers["cache-control"]
    assert client.get("/assets/missing.js").status_code == 404
    assert client.get("/api/v1/missing").status_code == 404


def test_spa_never_serves_files_outside_root(tmp_path: Path) -> None:
    client = make_client(tmp_path)
    assert "secret" not in client.get("/..%2Fsecret.txt").text
    assert "secret" not in client.get("/%2e%2e/secret.txt").text
