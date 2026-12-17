from fastapi.testclient import TestClient

from toolbox.web.servidor import criar_app

TOKEN = "tok"


def cliente():
    return TestClient(criar_app(TOKEN, 8765), base_url="http://127.0.0.1:8765")


def test_saude_livre():
    assert cliente().get("/saude").json() == {"ok": True}


def test_host_estranho_bloqueado():
    c = cliente()
    assert c.get("/saude", headers={"host": "evil.com:8765"}).status_code == 403


def test_api_sem_cookie_bloqueada():
    assert cliente().post("/api/vivo").status_code == 403


def test_token_vira_cookie_e_libera():
    c = cliente()
    r = c.get("/?t=tok", follow_redirects=False)
    assert r.status_code == 303 and "t=" not in r.headers["location"]
    assert "httponly" in r.headers["set-cookie"].lower()
    assert "samesite=strict" in r.headers["set-cookie"].lower()
    assert c.post("/api/vivo").status_code == 204


def test_token_errado():
    c = cliente()
    c.get("/?t=outro", follow_redirects=False)
    assert c.post("/api/vivo").status_code == 403


def test_pagina_sem_cookie_mostra_acesso_negado():
    r = cliente().get("/")
    assert r.status_code == 403 and "ícone perto do relógio" in r.text


def test_vivo_atualiza_sinal():
    app = criar_app(TOKEN, 8765)
    c = TestClient(app, base_url="http://127.0.0.1:8765")
    c.get("/?t=tok", follow_redirects=False)
    antes = app.state.ultimo_sinal
    c.post("/api/vivo")
    assert app.state.ultimo_sinal > antes
