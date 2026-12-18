import re

from toolbox.web import registro


def test_inicio_tem_categorias_e_cinzas(cli):
    html = cli.get("/").text
    assert "Fiscal" in html and "Utilitários" in html
    assert html.count("em desenvolvimento") == len([f for f in registro.FERRAMENTAS if f.status != "ativa"])
    assert 'href="/ferramentas/simples-nacional"' in html


def test_configuracoes(cli):
    html = cli.get("/configuracoes").text
    assert "Raiz dos clientes" in html and "Cole aqui" in html


def test_sem_recurso_externo(cli):
    for url in ("/", "/configuracoes", "/ferramentas/simples-nacional"):
        html = cli.get(url).text
        assert 'src="http' not in html
        assert not re.search(r"<link[^>]*http", html)
        for tag in re.findall(r"<[^>]*href=\"https[^>]*>", html):
            assert tag.startswith("<a ") and 'target="_blank" rel="noopener noreferrer"' in tag


def test_estaticos(cli):
    assert cli.get("/static/js/comum.js").status_code == 200


def test_entrada_invalida_422_sem_eco(cli):
    r = cli.post("/api/clientes", json={"texto": 123})
    assert r.status_code == 422 and r.json() == {"erro": "Dados inválidos."}
