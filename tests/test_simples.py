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


def _l(anexo, receita, **kw):
    return s.Linha(anexo, D(receita), **kw)

def test_anexo_I_faixa_3():
    r = s.calcular(date(2026, 12, 1), D("500000"), [_l("I", "50000")])
    lin = r.linhas[0]
    assert lin.faixa == 3 and lin.efetiva == D("0.06728") and lin.das == D("3364.00")
    v = {t.nome: t.valor for t in lin.tributos}
    assert v == {"IRPJ": D("185.02"), "CSLL": D("117.74"), "COFINS": D("428.57"),
                 "PIS": D("92.85"), "CPP": D("1412.88"), "ICMS": D("1126.94")}

def test_anexo_III_faixa_5_iss_teto_e_centavo():
    r = s.calcular(date(2026, 12, 1), D("3000000"), [_l("III", "100000")])
    v = {t.nome: t.valor for t in r.linhas[0].tributos}
    assert v["ISS"] == D("5000.00")
    assert v == {"IRPJ": D("711.08"), "CSLL": D("621.31"), "COFINS": D("2277.35"),
                 "PIS": D("493.74"), "CPP": D("7708.52"), "ISS": D("5000.00")}
    assert r.das_total == D("16812.00")

def test_segregacoes():
    r = s.calcular(date(2026, 12, 1), D("500000"), [_l("I", "50000", icms_st=True, monofasico=True)])
    t = {x.nome: x for x in r.linhas[0].tributos}
    assert t["ICMS"].situacao == t["PIS"].situacao == t["COFINS"].situacao == "excluído"
    assert r.linhas[0].das == D("3364.00") - D("1126.94") - D("92.85") - D("428.57")

def test_iss_retido_fora_do_das():
    r = s.calcular(date(2026, 12, 1), D("100000"), [_l("III", "10000", iss_retido=True)])
    t = {x.nome: x for x in r.linhas[0].tributos}
    assert t["ISS"].situacao == "retido" and t["ISS"].valor == D("201.00")
    assert r.linhas[0].das == D("399.00")

@pytest.mark.parametrize("fs12, anexo", [("280000", "III"), ("279999.99", "V"), ("0", "V")])
def test_fator_r(fs12, anexo):
    r = s.calcular(date(2026, 12, 1), D("1000000"), [_l("III_V", "1000")], fs12=D(fs12))
    assert r.linhas[0].anexo == anexo

def test_fator_r_exige_folha():
    with pytest.raises(ValueError):
        s.calcular(date(2026, 12, 1), D("1000000"), [_l("III_V", "1000")])

def test_inicio_de_atividade():
    r0 = s.calcular(date(2026, 12, 1), D("0"), [_l("I", "10000")], meses_atividade=0)
    assert r0.rbt12 == D("120000")
    r3 = s.calcular(date(2026, 12, 1), D("30000"), [_l("I", "10000")], meses_atividade=3)
    assert r3.rbt12 == D("120000")

def test_faixa_6_aviso():
    r = s.calcular(date(2026, 12, 1), D("4000000"), [_l("I", "1000")])
    assert "ICMS" not in {t.nome for t in r.linhas[0].tributos}
    assert r.avisos == ["Faixa 6: ICMS/ISS recolhidos fora do DAS (sublimite)."]

def test_2027_partilha_estimativa_com_aviso():
    r = s.calcular(date(2027, 1, 1), D("500000"), [_l("I", "50000")])
    assert r.linhas[0].das == D("3364.00") and len(r.linhas[0].tributos) == 6
    assert r.estimativa is True and any("Estimativa" in a for a in r.avisos)
    assert s.calcular(date(2026, 12, 1), D("500000"), [_l("I", "50000")]).estimativa is False

def test_varias_linhas_somam():
    r = s.calcular(date(2026, 12, 1), D("500000"), [_l("I", "50000"), _l("III", "10000")])
    assert r.das_total == sum(l.das for l in r.linhas)

def test_rbt12_zero_sem_inicio_erro():
    with pytest.raises(ValueError):
        s.calcular(date(2026, 12, 1), D("0"), [_l("I", "1000")])


def test_fator_r_inicio_de_atividade_anualiza_folha():
    r3 = s.calcular(date(2026, 12, 1), D("30000"), [_l("III_V", "10000")],
                    fs12=D("9000"), meses_atividade=3)
    assert r3.linhas[0].anexo == "III" and r3.fator_r == D("0.3")
    r0 = s.calcular(date(2026, 12, 1), D("0"), [_l("III_V", "10000")],
                    fs12=D("2800"), meses_atividade=0)
    assert r0.linhas[0].anexo == "III" and r0.fator_r == D("0.28")


def test_anexo_iv_aviso_cpp():
    r = s.calcular(date(2026, 12, 1), D("500000"), [_l("IV", "10000")])
    assert "Anexo IV: a CPP não está no DAS; recolha pela GPS/DCTFWeb." in r.avisos


def test_iss_teto_federais_somam_100():
    achou = 0
    for tab in s.carregar_tabela()["tabelas"]:
        for anx in tab["anexos"].values():
            for f in anx["faixas"]:
                if f.get("iss_teto"):
                    achou += 1
                    assert sum(D(v) for v in f["iss_teto"]["federais"].values()) == D("100")
    assert achou


def test_vigente_depois_de_2027():
    assert s.vigente(date(2030, 6, 1)) is s.vigente(date(2026, 12, 1))


def test_janela_rbt12_antes_de_2018_erro():
    with pytest.raises(ValueError):
        s.janela_rbt12(date(2017, 12, 1))


def test_janela_regra_desconhecida_erro(monkeypatch):
    tab = {"janelas": [{"inicio": "2018-01-01", "fim": None, "regra": "outra"}]}
    monkeypatch.setattr(s, "carregar_tabela", lambda: tab)
    with pytest.raises(ValueError, match="desconhecida"):
        s.janela_rbt12(date(2026, 12, 1))


def test_iss_excedente_rateio_proporcional_sem_tabela():
    # sem iss_teto: § 1º-B, I redistribui o excedente na proporção dos federais
    f = {"partilha": {"IRPJ": "10", "CPP": "30", "ISS": "60"}}
    v = s._valores(D("1000"), D("0.10"), f)
    assert v == {"IRPJ": D("12.50"), "CPP": D("37.50"), "ISS": D("50.00")}
    assert sum(v.values()) == D("100.00")
