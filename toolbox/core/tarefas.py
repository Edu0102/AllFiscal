import logging
import threading
import time
import uuid
from typing import Any, Callable, Literal

_log = logging.getLogger("toolbox")
_tarefas: dict[str, "Tarefa"] = {}
_trava = threading.Lock()


class Cancelada(Exception):
    pass


class Tarefa:
    def __init__(self, total: int):
        self.id = uuid.uuid4().hex
        self.total = total
        self.feito = 0
        self.status: Literal["rodando", "concluida", "cancelada", "erro"] = "rodando"
        self.mensagem = ""
        self.resultado: Any = None
        self._cancelar = threading.Event()
        self._inicio = time.monotonic()

    def checar(self) -> None:
        if self._cancelar.is_set():
            raise Cancelada()

    def avancar(self, n: int = 1, mensagem: str = "") -> None:
        self.checar()
        self.feito += n
        if mensagem:
            self.mensagem = mensagem

    def cancelar(self) -> None:
        self._cancelar.set()

    def estado(self) -> dict:
        restantes = None
        if self.feito > 0:
            media = (time.monotonic() - self._inicio) / self.feito
            restantes = int(media * max(self.total - self.feito, 0))
        return {
            "id": self.id,
            "total": self.total,
            "feito": self.feito,
            "status": self.status,
            "mensagem": self.mensagem,
            "segundos_restantes": restantes,
        }


def _executar(t: Tarefa, funcao: Callable[[Tarefa], Any]) -> None:
    try:
        t.resultado = funcao(t)
        t.status = "concluida"
    except Cancelada:
        t.status = "cancelada"
    except Exception:
        _log.exception("tarefa falhou")
        t.mensagem = "Ocorreu um erro inesperado. Veja o log."
        t.status = "erro"


def iniciar(funcao: Callable[[Tarefa], Any], total: int) -> Tarefa:
    t = Tarefa(total)
    with _trava:
        _tarefas[t.id] = t
    threading.Thread(target=_executar, args=(t, funcao), daemon=True).start()
    return t


def obter(id: str) -> Tarefa | None:
    with _trava:
        return _tarefas.get(id)


def alguma_rodando() -> bool:
    with _trava:
        return any(t.status == "rodando" for t in _tarefas.values())


def cancelar_todas() -> None:
    with _trava:
        for t in _tarefas.values():
            t.cancelar()
