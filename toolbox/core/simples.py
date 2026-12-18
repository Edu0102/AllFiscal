"""Simples Nacional: tabelas legais versionadas por vigência (Decimal, sem float)."""
import json
from datetime import date
from decimal import Decimal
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


def janela_rbt12(competencia: date) -> tuple[date, date]:
    """Primeiro e último mês (dia 1) da janela do RBT12/FS12."""
    for j in carregar_tabela()["janelas"]:
        if _cobre(j, competencia):
            deslocamento = 0 if j["regra"] == "12_anteriores" else 1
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
