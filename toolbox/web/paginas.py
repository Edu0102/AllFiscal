from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates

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
