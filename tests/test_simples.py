from datetime import date
from decimal import Decimal as D
import pytest
from toolbox.core import simples as s

def test_partilha_faixas_1_a_5_soma_100():
    for tab in s.carregar_tabela()["tabelas"]:
        for nome, anx in tab["anexos"].items():
            for f in anx["faixas"][:5]:
                assert sum(D(v) for v in f["partilha"].values()) == D("100"), (nome, f["ate"])

def test_faixa_6_federais_somam_100():
    anx = s.vigente(date(2026, 12, 1))
    for nome in ("I", "II", "III", "IV", "V"):
        p = anx[nome]["faixas"][5]["partilha"]
        assert sum(D(v) for v in p.values() if v is not None) == D("100")

@pytest.mark.parametrize("comp, ini, fim", [
    (date(2026, 12, 1), date(2025, 12, 1), date(2026, 11, 1)),
    (date(2027, 1, 1), date(2025, 12, 1), date(2026, 11, 1)),
    (date(2027, 2, 1), date(2026, 1, 1), date(2026, 12, 1)),
])
def test_janela_rbt12_vira_em_2027(comp, ini, fim):
    assert s.janela_rbt12(comp) == (ini, fim)

def test_faixa_limites():
    anx = s.vigente(date(2026, 12, 1))["I"]
    assert s.faixa(anx, D("180000.00")) == 1
    assert s.faixa(anx, D("180000.01")) == 2
    assert s.faixa(anx, D("4800000.00")) == 6
    with pytest.raises(ValueError):
        s.faixa(anx, D("4800000.01"))

def test_competencia_antes_de_2018_erro():
    with pytest.raises(ValueError):
        s.vigente(date(2017, 12, 1))
