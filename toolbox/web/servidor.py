import secrets
import time
from pathlib import Path
from urllib.parse import urlencode

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

COOKIE = "toolbox_sessao"
_BASE = Path(__file__).parent  # relativo ao módulo, não ao CWD (PyInstaller)


def criar_app(token: str, porta: int) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.state.ultimo_sinal = time.monotonic()
    templates = Jinja2Templates(directory=_BASE / "templates")
    hosts = {f"127.0.0.1:{porta}", f"localhost:{porta}"}

    @app.middleware("http")
    async def seguranca(request: Request, call_next):
        # Host fixo derrota DNS rebinding
        if request.headers.get("host") not in hosts:
            return PlainTextResponse("Acesso negado.", status_code=403)
        if request.url.path == "/saude":
            return JSONResponse({"ok": True})
        params = list(request.query_params.multi_items())
        if any(k == "t" and secrets.compare_digest(v, token) for k, v in params):
            resto = urlencode([(k, v) for k, v in params if k != "t"])
            r = RedirectResponse(request.url.path + (f"?{resto}" if resto else ""), status_code=303)
            r.set_cookie(COOKIE, token, max_age=31536000, path="/", httponly=True, samesite="strict")
            return r
        if not secrets.compare_digest(request.cookies.get(COOKIE, ""), token):
            if request.url.path.startswith("/api/"):
                return JSONResponse({"erro": "Sessão inválida."}, status_code=403)
            return templates.TemplateResponse(request, "acesso_negado.html", status_code=403)
        return await call_next(request)

    @app.post("/api/vivo", status_code=204)
    def vivo() -> Response:
        app.state.ultimo_sinal = time.monotonic()
        return Response(status_code=204)

    app.mount("/static", StaticFiles(directory=_BASE / "static"), name="static")
    # Task 7: app.include_router(rotas_api.router); Task 8: app.include_router(paginas.router)
    return app
