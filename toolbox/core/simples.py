"""Simples Nacional: tabelas legais versionadas por vigência (Decimal, sem float)."""
import json
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from pathlib import Path

_ARQUIVO = Path(__file__).resolve().parent.parent / "dados" / "simples_nacional.json"


@lru_cache(maxsize=1)
def carregar_tabela() -> dict:
    return json.loads(_ARQUIVO.read_text(encoding="utf-8"))


def _cobre(bloco: dict, competencia: date) -> bool:
    fim = bloco["fim"]
    return date.fromisoformat(bloco["inicio"]) <= competencia and (
        fim is None or competencia <= date.fromisoformat(fim)
    )


def vigente(competencia: date) -> dict:
    for tab in carregar_tabela()["tabelas"]:
        if _cobre(tab, competencia):
            return tab["anexos"]
    raise ValueError("Competência fora das tabelas disponíveis.")


def _somar_meses(d: date, n: int) -> date:
    m = d.year * 12 + d.month - 1 + n
    return date(m // 12, m % 12 + 1, 1)


_DESLOCAMENTO = {"12_anteriores": 0, "12_antes_do_anterior": 1}


def janela_rbt12(competencia: date) -> tuple[date, date]:
    """Primeiro e último mês (dia 1) da janela do RBT12/FS12."""
    for j in carregar_tabela()["janelas"]:
        if _cobre(j, competencia):
            if j["regra"] not in _DESLOCAMENTO:
                raise ValueError(f"Regra de janela desconhecida: {j['regra']}")
            deslocamento = _DESLOCAMENTO[j["regra"]]
            break
    else:
        raise ValueError("Competência fora das tabelas disponíveis.")
    comp = competencia.replace(day=1)
    return _somar_meses(comp, -12 - deslocamento), _somar_meses(comp, -1 - deslocamento)


def faixa(anexo: dict, rbt12: Decimal) -> int:
    for i, f in enumerate(anexo["faixas"], 1):
        if rbt12 <= Decimal(f["ate"]):
            return i
    raise ValueError("Receita acima do limite do Simples Nacional.")


@dataclass
class Linha:
    anexo: str  # "I".."V" ou "III_V"
    receita: Decimal
    icms_st: bool = False
    monofasico: bool = False
    iss_retido: bool = False


@dataclass
class Tributo:
    nome: str
    valor: Decimal
    situacao: str  # "no DAS" | "excluído" | "retido" | "fora do DAS"


@dataclass
class LinhaResultado:
    anexo: str
    faixa: int
    nominal: Decimal  # fração
    efetiva: Decimal  # fração, ex. 0.06728
    das: Decimal
    tributos: list[Tributo] = field(default_factory=list)


@dataclass
class Resultado:
    janela: tuple[date, date]
    rbt12: Decimal
    fator_r: Decimal | None
    linhas: list[LinhaResultado]
    das_total: Decimal
    avisos: list[str]
    estimativa: bool


_CENT = Decimal("0.01")
_TETO_ISS = Decimal("0.05")
_AVISO_F6 = "Faixa 6: ICMS/ISS recolhidos fora do DAS (sublimite)."
_AVISO_2027 = ("Estimativa: a partir de 2027 o DAS inclui CBS/IBS e a partilha depende "
               "de regulamentação do CGSN. Confira no PGDAS-D.")


def _r2(v: Decimal) -> Decimal:
    return v.quantize(_CENT, rounding=ROUND_HALF_UP)


def _valores(receita: Decimal, efetiva: Decimal, f: dict) -> dict[str, Decimal]:
    """Valor por tributo da faixa (tributos com percentual null não entram)."""
    pct = {k: Decimal(v) for k, v in f["partilha"].items() if v is not None}
    teto = f.get("iss_teto")
    if "ISS" in pct and efetiva * pct["ISS"] / 100 > _TETO_ISS:
        if teto:
            fed = {k: Decimal(v) for k, v in teto["federais"].items()}
        else:  # § 1º-B, I: redistribui proporcionalmente aos federais
            soma = sum(v for k, v in pct.items() if k != "ISS")
            fed = {k: v * 100 / soma for k, v in pct.items() if k != "ISS"}
        val = {k: _r2(receita * (efetiva - _TETO_ISS) * v / 100) for k, v in fed.items()}
        val["ISS"] = _r2(receita * _TETO_ISS)
        pct = fed  # ISS fica no teto; o centavo vai a um federal
    else:
        val = {k: _r2(receita * efetiva * v / 100) for k, v in pct.items()}
    dif = _r2(receita * efetiva) - sum(val.values())
    if dif:  # § 1º-B, II: centavos ao tributo de maior percentual
        maior = max(pct, key=pct.get)
        val[maior] += dif
    return val


def calcular(competencia: date, rbt12: Decimal, linhas: list[Linha],
             fs12: Decimal | None = None, meses_atividade: int | None = None) -> Resultado:
    anexos = vigente(competencia)
    if meses_atividade is None:
        if rbt12 <= 0:
            raise ValueError("Informe a receita dos últimos 12 meses.")
    elif meses_atividade == 0:
        rbt12 = sum((l.receita for l in linhas), Decimal(0)) * 12
    else:
        rbt12 = rbt12 / meses_atividade * 12
    if rbt12 <= 0:
        raise ValueError("Informe a receita dos últimos 12 meses.")

    avisos: list[str] = []
    fator_r = None
    if any(l.anexo == "III_V" for l in linhas):
        if fs12 is None:
            raise ValueError("Informe a folha dos últimos 12 meses (Fator R).")
        if meses_atividade == 0:
            fs12 = fs12 * 12
        elif meses_atividade:
            fs12 = fs12 / meses_atividade * 12
        fator_r = fs12 / rbt12

    res = []
    for l in linhas:
        nome = l.anexo
        if nome == "III_V":
            nome = "III" if fator_r >= Decimal("0.28") else "V"
        anx = anexos[nome]
        n = faixa(anx, rbt12)
        f = anx["faixas"][n - 1]
        nominal = Decimal(f["nominal"]) / 100
        efetiva = (rbt12 * nominal - Decimal(f["deduzir"])) / rbt12
        trib = []
        for k, v in _valores(l.receita, efetiva, f).items():
            if (k == "ICMS" and l.icms_st) or (k in ("PIS", "COFINS") and l.monofasico):
                trib.append(Tributo(k, Decimal("0.00"), "excluído"))
            elif k == "ISS" and l.iss_retido:
                trib.append(Tributo(k, v, "retido"))
            else:
                trib.append(Tributo(k, v, "no DAS"))
        if n == 6 and any(v is None for v in f["partilha"].values()) and _AVISO_F6 not in avisos:
            avisos.append(_AVISO_F6)
        das = sum((t.valor for t in trib if t.situacao == "no DAS"), Decimal("0.00"))
        res.append(LinhaResultado(nome, n, nominal, efetiva, das, trib))

    if any(r.anexo == "IV" for r in res):
        avisos.append("Anexo IV: a CPP não está no DAS; recolha pela GPS/DCTFWeb.")
    estimativa = competencia >= date(2027, 1, 1)
    if estimativa:
        avisos.append(_AVISO_2027)
    return Resultado(janela_rbt12(competencia), rbt12, fator_r, res,
                     sum((r.das for r in res), Decimal("0.00")), avisos, estimativa)
