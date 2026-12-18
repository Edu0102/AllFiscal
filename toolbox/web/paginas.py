from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

from toolbox.core import simples
from toolbox.web.registro import FERRAMENTAS

router = APIRouter()
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")


@router.get("/")
def inicio(request: Request):
    categorias = [(c, [f for f in FERRAMENTAS if f.categoria == c]) for c in ("Fiscal", "Utilitários")]
    return templates.TemplateResponse(request, "inicio.html", {"categorias": categorias})


@router.get("/configuracoes")
def configuracoes(request: Request):
    return templates.TemplateResponse(request, "configuracoes.html")


@router.get("/ferramentas/simples-nacional")
def simples_nacional(request: Request):
    t = simples.carregar_tabela()
    ano, mes, dia = t["data_conferencia"].split("-")
    ctx = {"fontes": t["fontes"], "data_conferencia": f"{dia}/{mes}/{ano}"}
    return templates.TemplateResponse(request, "simples.html", ctx)
