import json
import os
import re
from dataclasses import asdict, dataclass

from toolbox.core import dpapi, nomes
from toolbox.core.config import pasta_dados
from toolbox.core.documentos import normalizar_cnpj, validar_cnpj

_CNPJ = re.compile(r"[0-9A-Z]{12}[0-9]{2}")


@dataclass(frozen=True)
class Cliente:
    cnpj: str
    nome: str
    valido: bool


def _arquivo():
    return pasta_dados() / "clientes.bin"


def _cnpj_da_celula(celula: str) -> str | None:
    c = normalizar_cnpj(celula)
    return c if _CNPJ.fullmatch(c) and not c.isalpha() else None


def interpretar(texto: str) -> list[Cliente]:
    vistos: dict[str, Cliente] = {}
    for linha in texto.splitlines():
        sep = next((s for s in ("\t", ";", ",") if s in linha), "\t")
        celulas = [c.strip() for c in linha.split(sep)]
        for i, cel in enumerate(celulas):
            cnpj = _cnpj_da_celula(cel)
            if cnpj:
                break
        else:
            continue
        nome = next((c for j, c in enumerate(celulas) if j != i and c), "")
        vistos.setdefault(cnpj, Cliente(cnpj, nomes.normalizar(nome), validar_cnpj(cnpj)))
    return list(vistos.values())


def salvar(lista: list[Cliente]) -> None:
    destino = _arquivo()
    tmp = destino.with_suffix(".tmp")
    tmp.write_bytes(dpapi.proteger(json.dumps([asdict(c) for c in lista]).encode("utf-8")))
    os.replace(tmp, destino)


def carregar() -> list[Cliente]:
    arq = _arquivo()
    if not arq.exists():
        return []
    try:
        return [Cliente(**d) for d in json.loads(dpapi.desproteger(arq.read_bytes()))]
    except (OSError, ValueError, TypeError):
        apagar()
        return []


def apagar() -> None:
    _arquivo().unlink(missing_ok=True)
