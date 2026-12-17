import pytest

from toolbox.core import banco_temp, config


@pytest.fixture(autouse=True)
def _limpa():
    yield
    banco_temp.descartar()


def test_escolher_modo():
    assert banco_temp.escolher_modo(100, 10_000) == "memoria"
    assert banco_temp.escolher_modo(1_000, 10_000) == "arquivo"


def test_arquivo_e_descartado(dados, monkeypatch):
    monkeypatch.setattr(banco_temp, "escolher_modo", lambda *a, **k: "arquivo")
    con = banco_temp.abrir(1)
    con.execute("create table t(x)")
    assert any(config.pasta_temp().glob("*.db"))
    banco_temp.descartar()
    assert not any(config.pasta_temp().iterdir())
    assert banco_temp.atual() is None


def test_abrir_descarta_anterior(dados, monkeypatch):
    monkeypatch.setattr(banco_temp, "escolher_modo", lambda *a, **k: "arquivo")
    banco_temp.abrir(1)
    banco_temp.abrir(1)
    assert len(list(config.pasta_temp().glob("*.db"))) == 1


def test_modo_memoria(dados, monkeypatch):
    monkeypatch.setattr(banco_temp, "escolher_modo", lambda *a, **k: "memoria")
    banco_temp.abrir(1).execute("create table t(x)")
    assert not any(config.pasta_temp().iterdir())
