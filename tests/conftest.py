import pytest


@pytest.fixture
def dados(tmp_path, monkeypatch):
    monkeypatch.setenv("TOOLBOX_DADOS", str(tmp_path))
    return tmp_path
