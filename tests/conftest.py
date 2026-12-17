import pytest


@pytest.fixture
def dados(tmp_path, monkeypatch):
    monkeypatch.setenv("TOOLBOX_DADOS", str(tmp_path))
    return tmp_path


@pytest.fixture
def cli(dados):
    from fastapi.testclient import TestClient

    from toolbox.web.servidor import criar_app

    c = TestClient(criar_app("tok", 8765), base_url="http://127.0.0.1:8765")
    c.get("/?t=tok", follow_redirects=False)
    return c
