from datetime import date
from decimal import ROUND_DOWN, Decimal
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from toolbox.core import simples

router = APIRouter(prefix="/api/simples")
_COMP = r"^\d{4}-(0[1-9]|1[0-2])$"
Valor = Annotated[Decimal, Field(ge=0, max_digits=15, decimal_places=2, allow_inf_nan=False)]


class LinhaIn(BaseModel):
    anexo: Literal["I", "II", "III", "IV", "V", "III_V"]
    receita: Valor
    icms_st: bool = False
    monofasico: bool = False
    iss_retido: bool = False


class CalculoIn(BaseModel):
    competencia: str = Field(pattern=_COMP)
    rbt12: Valor
    fs12: Valor | None = None
    meses_atividade: int | None = Field(default=None, ge=0, le=11)
    linhas: list[LinhaIn] = Field(min_length=1, max_length=20)


def _data(competencia: str) -> date:
    return date(int(competencia[:4]), int(competencia[5:]), 1)


def _janela(competencia: str) -> str:
    ini, fim = simples.janela_rbt12(_data(competencia))
    return f"{ini:%m/%Y} a {fim:%m/%Y}"


def _pct(v: Decimal, casas: int) -> str:
    return f"{v * 100:.{casas}f}"


@router.get("/janela")
def janela(competencia: str = Query(pattern=_COMP)) -> dict:
    return {"janela": _janela(competencia)}


@router.post("/calcular")
def calcular(c: CalculoIn):
    try:
        r = simples.calcular(
            _data(c.competencia), c.rbt12, [simples.Linha(**l.model_dump()) for l in c.linhas],
            fs12=c.fs12, meses_atividade=c.meses_atividade,
        )
    except ValueError as e:
        return JSONResponse({"erro": str(e)}, status_code=422)
    return {
        "janela": _janela(c.competencia),
        "rbt12": f"{r.rbt12:.2f}",
        "fator_r": None if r.fator_r is None else f"{r.fator_r.quantize(Decimal('0.0001'), rounding=ROUND_DOWN)}",
        "das_total": f"{r.das_total:.2f}",
        "estimativa": r.estimativa,
        "avisos": r.avisos,
        "linhas": [
            {
                "anexo": l.anexo, "faixa": l.faixa, "nominal": _pct(l.nominal, 2),
                "efetiva": _pct(l.efetiva, 4), "das": f"{l.das:.2f}",
                "tributos": [{"nome": t.nome, "valor": f"{t.valor:.2f}", "situacao": t.situacao} for t in l.tributos],
            }
            for l in r.linhas
        ],
    }
