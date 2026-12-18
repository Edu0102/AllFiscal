import pytest

CORPO = {"competencia": "2026-12", "rbt12": "500000.00", "fs12": None, "meses_atividade": None,
         "linhas": [{"anexo": "I", "receita": "50000.00", "icms_st": False, "monofasico": False, "iss_retido": False}]}


def test_calcular_ok(cli):
    r = cli.post("/api/simples/calcular", json=CORPO)
    assert r.status_code == 200
    j = r.json()
    assert j["das_total"] == "3364.00" and j["janela"] == "12/2025 a 11/2026"
    assert j["linhas"][0]["efetiva"] == "6.7280"


@pytest.mark.parametrize("mexe", [
    {"rbt12": "-1"}, {"competencia": "2026-13"}, {"linhas": []},
    {"linhas": [{"anexo": "VI", "receita": "1"}]}, {"rbt12": "abc"},
    {"linhas": [CORPO["linhas"][0]] * 21},
])
def test_entrada_invalida_422_sem_eco(cli, mexe):
    r = cli.post("/api/simples/calcular", json={**CORPO, **mexe})
    assert r.status_code == 422 and r.json() == {"erro": "Dados inválidos."}


def test_regra_violada_422(cli):
    r = cli.post("/api/simples/calcular", json={**CORPO, "rbt12": "5000000.00"})
    assert r.status_code == 422 and "limite" in r.json()["erro"]


def test_janela(cli):
    assert cli.get("/api/simples/janela?competencia=2027-01").json() == {"janela": "12/2025 a 11/2026"}


def test_pagina_e_rodape(cli):
    html = cli.get("/ferramentas/simples-nacional").text
    assert "Ferramenta de apoio; confira a norma vigente antes de aplicar a um caso concreto." in html
    assert "planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm" in html and "18/12/2026" in html
    assert 'rel="noopener noreferrer"' in html


def test_fator_r_nao_arredonda_para_cima(cli):
    corpo = {**CORPO, "rbt12": "1000000.00", "fs12": "279999.99",
             "linhas": [{**CORPO["linhas"][0], "anexo": "III_V"}]}
    j = cli.post("/api/simples/calcular", json=corpo).json()
    assert j["linhas"][0]["anexo"] == "V" and j["fator_r"] == "0.2799"


def test_estimativa_2027(cli):
    j = cli.post("/api/simples/calcular", json={**CORPO, "competencia": "2027-01"}).json()
    assert j["estimativa"] is True and any("Estimativa" in a for a in j["avisos"])
