import ctypes
import os
import string
from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from toolbox.core import clientes, config, nomes, tarefas
from toolbox.core.documentos import formatar_cnpj

router = APIRouter(prefix="/api")
_IGNORAR = {"desktop.ini", "thumbs.db"}
_OCULTO = 0x2  # FILE_ATTRIBUTE_HIDDEN


class ConfigIn(BaseModel):
    raiz_clientes: str
    central_arquivos: str


class ClientesIn(BaseModel):
    texto: str = Field(max_length=2_000_000)


@router.get("/config")
def ler_config() -> dict:
    return asdict(config.carregar())


@router.put("/config")
def gravar_config(c: ConfigIn) -> dict:
    cfg = config.Config(**c.model_dump())
    config.salvar(cfg)
    return asdict(cfg)


def _resumo() -> dict:
    lista = clientes.carregar()
    return {
        "total": len(lista),
        "invalidos": sum(not c.valido for c in lista),
        "clientes": [{"cnpj": formatar_cnpj(c.cnpj), "nome": c.nome, "valido": c.valido} for c in lista],
    }


@router.get("/clientes")
def ler_clientes() -> dict:
    return _resumo()


@router.post("/clientes")
def gravar_clientes(c: ClientesIn):
    lista = clientes.interpretar(c.texto)
    if not lista:
        return JSONResponse({"erro": "Nenhum CNPJ encontrado no texto colado."}, status_code=422)
    clientes.salvar(lista)
    return _resumo()


@router.delete("/clientes", status_code=204)
def apagar_clientes() -> Response:
    clientes.apagar()
    return Response(status_code=204)


def _mascara_unidades() -> int:
    return ctypes.windll.kernel32.GetLogicalDrives()  # sem I/O: não trava em unidade de rede desconectada


def _raiz() -> dict:
    m = _mascara_unidades()
    itens = [f"{l}:\\" for i, l in enumerate(string.ascii_uppercase) if i >= 2 and m >> i & 1]
    cfg = config.carregar()
    itens += [p for p in (cfg.raiz_clientes, cfg.central_arquivos) if p]
    return {"caminho": "", "pai": None, "itens": [{"nome": p, "caminho": p, "tipo": "pasta"} for p in itens]}


def _oculto(e: os.DirEntry) -> bool:
    try:
        return bool(getattr(e.stat(), "st_file_attributes", 0) & _OCULTO)
    except OSError:
        return True


@router.get("/pastas")
def listar_pastas(caminho: str = "", arquivos: bool = False, ext: str = ""):
    if not caminho.strip():
        return _raiz()
    exts = {"." + e.strip().lower().lstrip(".") for e in ext.split(",") if e.strip()}
    pastas, files = [], []
    try:
        with os.scandir(caminho) as it:
            for e in it:
                if e.name.lower() in _IGNORAR or _oculto(e):
                    continue
                if e.is_dir():
                    pastas.append(e)
                elif arquivos and (not exts or Path(e.name).suffix.lower() in exts):
                    files.append(e)
    except PermissionError:
        return JSONResponse({"erro": "Sem permissão para abrir esta pasta."}, status_code=403)
    except (FileNotFoundError, NotADirectoryError):
        return JSONResponse({"erro": "Pasta não encontrada."}, status_code=404)
    except OSError:
        return JSONResponse({"erro": "Não foi possível acessar esta pasta. Verifique a rede."}, status_code=503)
    ordem = lambda e: (nomes.chave(e.name), e.name.lower())  # noqa: E731
    itens = [
        {"nome": e.name, "caminho": e.path, "tipo": t}
        for t, grupo in (("pasta", pastas), ("arquivo", files))
        for e in sorted(grupo, key=ordem)
    ]
    p = Path(caminho)
    # pai "" (lista virtual de unidades) na raiz de unidade/compartilhamento UNC
    return {"caminho": caminho, "pai": str(p.parent) if p.parent != p else "", "itens": itens}


@router.get("/tarefas/{id}")
def estado_tarefa(id: str):
    t = tarefas.obter(id)
    if t is None:
        return JSONResponse({"erro": "Tarefa não encontrada."}, status_code=404)
    return t.estado()


@router.post("/tarefas/{id}/cancelar", status_code=204)
def cancelar_tarefa(id: str) -> Response:
    t = tarefas.obter(id)
    if t:
        t.cancelar()
    return Response(status_code=204)
