import secrets
import time
from pathlib import Path
from urllib.parse import quote, urlencode

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from toolbox.web import paginas, rotas_api, rotas_simples

COOKIE = "toolbox_sessao"
_BASE = Path(__file__).parent  # relativo ao módulo, não ao CWD (PyInstaller)


def criar_app(token: str, porta: int) -> FastAPI:
    if not token:
        raise ValueError("token vazio")
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.ultimo_sinal = time.monotonic()
    templates = Jinja2Templates(directory=_BASE / "templates")
    hosts = {f"127.0.0.1:{porta}", f"localhost:{porta}"}
    origens = {f"http://{h}" for h in hosts}
    tok = token.encode()

    @app.middleware("http")
    async def seguranca(request: Request, call_next):
        # Host fixo derrota DNS rebinding
        if request.headers.get("host") not in hosts:
            return PlainTextResponse("Acesso negado.", status_code=403)
        if request.url.path == "/saude" and request.method in ("GET", "HEAD"):
            return JSONResponse({"ok": True})
        # SameSite ignora portas: outro serviço local não pode usar o cookie
        if request.method not in ("GET", "HEAD", "OPTIONS") and (
            request.headers.get("origin", next(iter(origens))) not in origens
            or request.headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none")
        ):
            return JSONResponse({"erro": "Origem inválida."}, status_code=403)
        params = list(request.query_params.multi_items())
        if any(k == "t" and secrets.compare_digest(v.encode(), tok) for k, v in params):
            resto = urlencode([(k, v) for k, v in params if k != "t"])
            # sem "//" ou "/\\" no início: evita redirecionamento para outro site
            destino = "/" + quote(request.url.path.lstrip("/\\")) + (f"?{resto}" if resto else "")
            r = RedirectResponse(destino, status_code=303)
            r.set_cookie(COOKIE, token, max_age=31536000, path="/", httponly=True, samesite="strict")
            return r
        if not secrets.compare_digest(request.cookies.get(COOKIE, "").encode(), tok):
            if request.url.path.startswith("/api/"):
                return JSONResponse({"erro": "Sessão inválida."}, status_code=403)
            return templates.TemplateResponse(request, "acesso_negado.html", status_code=403)
        return await call_next(request)

    @app.middleware("http")
    async def sem_cache(request: Request, call_next):
        r = await call_next(request)
        if not request.url.path.startswith("/static"):
            r.headers["Cache-Control"] = "no-store"  # o navegador não grava dados de clientes em disco
        return r

    @app.exception_handler(RequestValidationError)
    async def invalido(request: Request, exc: RequestValidationError):
        return JSONResponse({"erro": "Dados inválidos."}, status_code=422)  # nunca ecoa a entrada

    @app.post("/api/vivo", status_code=204)
    def vivo() -> Response:
        app.state.ultimo_sinal = time.monotonic()
        return Response(status_code=204)

    app.mount("/static", StaticFiles(directory=_BASE / "static"), name="static")
    app.include_router(rotas_api.router)
    app.include_router(rotas_simples.router)
    app.include_router(paginas.router)
    return app
