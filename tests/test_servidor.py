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


def autenticado():
    c = cliente()
    c.get("/?t=tok", follow_redirects=False)
    return c


def test_token_nao_ascii_nao_quebra():
    assert cliente().get("/?t=%C3%A9").status_code == 403


def test_cookie_nao_ascii_nao_quebra():
    c = cliente()
    r = c.get("/", headers={"cookie": "toolbox_sessao=é".encode("utf-8")})
    assert r.status_code == 403


def test_saude_so_get():
    assert cliente().post("/saude").status_code == 403


def test_redirect_nao_aberto():
    r = cliente().get("//evil.com?t=tok", follow_redirects=False)
    loc = r.headers["location"]
    assert loc.startswith("/") and not loc.startswith("//")
    r = cliente().get("/\\evil.com?t=tok", follow_redirects=False)
    assert not r.headers["location"].startswith(("//", "/\\"))


def test_origin_de_outra_porta_bloqueada():
    c = autenticado()
    assert c.post("/api/vivo", headers={"origin": "http://127.0.0.1:9999"}).status_code == 403
    assert c.post("/api/vivo", headers={"origin": "http://127.0.0.1:8765"}).status_code == 204


def test_sec_fetch_site_cross_bloqueado():
    c = autenticado()
    assert c.post("/api/vivo", headers={"sec-fetch-site": "same-site"}).status_code == 403
    assert c.post("/api/vivo", headers={"sec-fetch-site": "same-origin"}).status_code == 204


def test_token_vazio_recusado():
    import pytest
    with pytest.raises(ValueError):
        criar_app("", 8765)


def test_host_localhost_aceito_e_porta_errada_rejeitada():
    c = cliente()
    assert c.get("/saude", headers={"host": "localhost:8765"}).status_code == 200
    assert c.get("/saude", headers={"host": "127.0.0.1:9999"}).status_code == 403
    assert c.get("/saude", headers={"host": ""}).status_code == 403


def test_static_exige_cookie():
    assert cliente().get("/static/.gitkeep").status_code == 403


def test_query_preservada_e_atributos_do_cookie():
    r = cliente().get("/?t=tok&a=1", follow_redirects=False)
    assert r.headers["location"] == "/?a=1"
    sc = r.headers["set-cookie"].lower()
    assert "path=/" in sc and "max-age=31536000" in sc


def test_respostas_dinamicas_sem_cache(cli):
    assert cli.get("/api/clientes").headers["cache-control"] == "no-store"
    assert cli.get("/").headers["cache-control"] == "no-store"
