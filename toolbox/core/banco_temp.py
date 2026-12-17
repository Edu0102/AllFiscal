import sqlite3
import threading
import uuid
from pathlib import Path
from typing import Literal

import psutil

from toolbox.core import config

_trava = threading.Lock()
_con: sqlite3.Connection | None = None
_arquivo: Path | None = None


def escolher_modo(
    bytes_estimados: int, ram_livre: int, fator: int = 3, limite: float = 0.25
) -> Literal["memoria", "arquivo"]:
    return "memoria" if bytes_estimados * fator < ram_livre * limite else "arquivo"


def _descartar() -> None:
    global _con, _arquivo
    if _con is not None:
        _con.close()
    if _arquivo is not None:
        for sufixo in ("", "-journal", "-wal", "-shm"):
            Path(str(_arquivo) + sufixo).unlink(missing_ok=True)
    _con = _arquivo = None


def descartar() -> None:
    with _trava:
        _descartar()


def abrir(bytes_estimados: int) -> sqlite3.Connection:
    global _con, _arquivo
    with _trava:
        _descartar()
        modo = escolher_modo(bytes_estimados, psutil.virtual_memory().available)
        if modo == "memoria":
            destino = ":memory:"
        else:
            _arquivo = config.pasta_temp() / f"{uuid.uuid4().hex}.db"
            destino = str(_arquivo)
        _con = sqlite3.connect(destino, check_same_thread=False)
        return _con


def atual() -> sqlite3.Connection | None:
    with _trava:
        return _con
