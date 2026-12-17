import json
import os
import secrets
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


def main() -> None:
    import pystray

    log.configurar()
    token = obter_token()
    lock = ler_lock()
    if lock:
        webbrowser.open(f"http://127.0.0.1:{lock['porta']}/?t={token}")
        return

    config.limpar_temp()
    porta = escolher_porta()
    app = criar_app(token, porta)
    servidor = criar_servidor(app, porta)
    url = f"http://127.0.0.1:{porta}/?t={token}"
    _gravar_lock(porta)
    threading.Thread(target=servidor.run, daemon=True).start()
    webbrowser.open(url)

    def vigiar() -> None:
        while not servidor.should_exit:
            time.sleep(15)
            if deve_descartar(app.state.ultimo_sinal, time.monotonic(), tarefas.alguma_rodando()):
                banco_temp.descartar()

    threading.Thread(target=vigiar, daemon=True).start()

    encerrado = threading.Lock()

    def sair(icone, _item=None) -> None:
        if not encerrado.acquire(blocking=False):
            return  # idempotente
        tarefas.cancelar_todas()
        banco_temp.descartar()
        config.limpar_temp()
        (config.pasta_dados() / "instancia.json").unlink(missing_ok=True)
        servidor.should_exit = True
        icone.stop()

    pystray.Icon(
        "toolbox",
        _icone(),
        "Toolbox Fiscal",
        pystray.Menu(
            pystray.MenuItem("Abrir Toolbox", lambda: webbrowser.open(url), default=True),
            pystray.MenuItem("Sair", sair),
        ),
    ).run()
