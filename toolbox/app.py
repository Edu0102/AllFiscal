import ctypes
import json
import logging
import os
import secrets
import sys
import threading
import time
import urllib.request
import webbrowser
from socket import socket

import psutil
import uvicorn

from toolbox.core import banco_temp, config, dpapi, log, tarefas
from toolbox.web.servidor import criar_app

PORTA_PADRAO = 8765
LIMITE_OCIOSO = 120


_ERROR_ALREADY_EXISTS = 183
_mutex = None  # o handle precisa viver até o fim do processo


def ja_em_execucao() -> bool:
    global _mutex
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateMutexW.restype = ctypes.c_void_p
    h = k.CreateMutexW(None, False, "Local\\ToolboxFiscal")
    existia = ctypes.get_last_error() == _ERROR_ALREADY_EXISTS
    _mutex = _mutex or h
    return existia


def escolher_porta(preferida: int = PORTA_PADRAO) -> int:
    with socket() as s:
        try:
            s.bind(("127.0.0.1", preferida))
        except OSError:
            s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def obter_token() -> str:
    arq = config.pasta_dados() / "sessao.bin"
    try:
        return dpapi.desproteger(arq.read_bytes()).decode()
    except (OSError, ValueError):
        token = secrets.token_urlsafe(32)
        arq.write_bytes(dpapi.proteger(token.encode()))
        return token


def ler_lock() -> dict | None:
    try:
        lock = json.loads((config.pasta_dados() / "instancia.json").read_text())
        pid, porta = int(lock["pid"]), int(lock["porta"])
        if not psutil.pid_exists(pid):
            return None
        urllib.request.urlopen(f"http://127.0.0.1:{porta}/saude", timeout=1).close()
        return {"pid": pid, "porta": porta}
    except Exception:
        return None


def _gravar_lock(porta: int) -> None:
    arq = config.pasta_dados() / "instancia.json"
    tmp = arq.with_suffix(".tmp")
    tmp.write_text(json.dumps({"pid": os.getpid(), "porta": porta}))
    os.replace(tmp, arq)


def deve_descartar(
    ultimo_sinal: float, agora: float, tarefa_rodando: bool, limite: int = LIMITE_OCIOSO
) -> bool:
    return not tarefa_rodando and agora - ultimo_sinal > limite


def criar_servidor(app, porta: int) -> uvicorn.Server:
    # access_log off: a query string carrega caminhos de pastas de clientes
    return uvicorn.Server(
        uvicorn.Config(
            app,
            host="127.0.0.1",
            port=porta,
            log_config=None,
            access_log=False,
            timeout_graceful_shutdown=2,
        )
    )


def _icone():
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (64, 64), "#1f4e79")
    ImageDraw.Draw(img).text((18, 24), "TF", fill="white")
    return img


_log = logging.getLogger("toolbox")


def _vigiar_uma_vez(app) -> None:
    try:
        if deve_descartar(app.state.ultimo_sinal, time.monotonic(), tarefas.alguma_rodando()):
            banco_temp.descartar()
    except Exception:
        _log.error("Falha no vigia de ociosidade.")


def _encerrar(servidor, icone=None) -> None:
    if getattr(servidor, "_encerrado", False):
        return  # idempotente
    servidor._encerrado = True
    for passo in (tarefas.cancelar_todas, banco_temp.descartar, config.limpar_temp):
        try:
            passo()
        except Exception:
            _log.error("Falha ao encerrar (limpeza).")
    try:
        (config.pasta_dados() / "instancia.json").unlink(missing_ok=True)
    except OSError:
        _log.error("Falha ao remover o lock.")
    servidor.should_exit = True
    if icone is not None:
        try:
            icone.stop()
        except Exception:
            _log.error("Falha ao parar o ícone.")


def _aguardar_inicio(servidor, thread, limite: float = 10) -> bool:
    fim = time.monotonic() + limite
    while time.monotonic() < fim and thread.is_alive():
        if servidor.started:
            return True
        time.sleep(0.05)
    return bool(servidor.started)


def main() -> None:
    import pystray

    log.configurar()
    em_execucao = ja_em_execucao()  # fecha a janela de corrida entre duas aberturas simultâneas
    token = obter_token()
    lock = ler_lock()
    if em_execucao:
        for _ in range(40):  # a outra instância ainda pode estar subindo
            if lock:
                break
            time.sleep(0.25)
            lock = ler_lock()
        if lock:
            webbrowser.open(f"http://127.0.0.1:{lock['porta']}/?t={token}")
        return
    if lock:
        webbrowser.open(f"http://127.0.0.1:{lock['porta']}/?t={token}")
        return

    config.limpar_temp()
    porta = escolher_porta()
    app = criar_app(token, porta)
    servidor = criar_servidor(app, porta)
    url = f"http://127.0.0.1:{porta}/?t={token}"
    thread = threading.Thread(target=servidor.run, daemon=True)
    thread.start()
    if not _aguardar_inicio(servidor, thread):
        servidor.should_exit = True
        ctypes.windll.user32.MessageBoxW(
            0,
            "Não foi possível iniciar a Toolbox Fiscal. Feche outras cópias e tente de novo.",
            "Toolbox Fiscal",
            0x10,
        )
        sys.exit(1)
    _gravar_lock(porta)
    webbrowser.open(url)

    def vigiar() -> None:
        while not servidor.should_exit:
            time.sleep(15)
            _vigiar_uma_vez(app)

    threading.Thread(target=vigiar, daemon=True).start()

    icone = pystray.Icon(
        "toolbox",
        _icone(),
        "Toolbox Fiscal",
        pystray.Menu(
            pystray.MenuItem("Abrir Toolbox", lambda: webbrowser.open(url), default=True),
            pystray.MenuItem("Sair", lambda: _encerrar(servidor, icone)),
        ),
    )
    try:
        icone.run()
    finally:
        _encerrar(servidor)
