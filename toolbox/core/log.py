import logging
import re
import traceback
from logging.handlers import RotatingFileHandler

from toolbox.core.config import pasta_dados

OCULTO = "[oculto]"
_FORMATADOS = re.compile(
    r"\d{3}\.\d{3}\.\d{3}-\d{2}|[0-9A-Z]{2}\.[0-9A-Z]{3}\.[0-9A-Z]{3}/[0-9A-Z]{4}-\d{2}"
    r"|R\$\s*[\d.]+,\d{2}",
    re.IGNORECASE,
)
_LONGAS = re.compile(r"(?<![0-9A-Za-z])[0-9A-Za-z]{11,}(?![0-9A-Za-z])")


def mascarar(texto: str) -> str:
    texto = _FORMATADOS.sub(OCULTO, texto)
    return _LONGAS.sub(
        lambda m: OCULTO if sum(c.isdigit() for c in m.group()) >= 8 else m.group(), texto
    )


class _Filtro(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = mascarar(record.getMessage())
        record.args = None
        return True


class _Formatador(logging.Formatter):
    # só frames + nome do tipo: a mensagem da exceção pode ter caminhos com nomes de clientes
    def formatException(self, ei) -> str:
        tipo, _, tb = ei
        return "Traceback:\n" + "".join(traceback.format_tb(tb)) + tipo.__name__

    def format(self, record: logging.LogRecord) -> str:
        return mascarar(super().format(record))


def configurar() -> logging.Logger:
    lg = logging.getLogger("toolbox")
    lg.setLevel(logging.INFO)
    lg.propagate = False
    pasta = pasta_dados() / "logs"
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = str(pasta / "toolbox.log")
    atuais = [h for h in lg.handlers if isinstance(h, RotatingFileHandler)]
    if any(h.baseFilename == arquivo for h in atuais) and len(atuais) == len(lg.handlers):
        return lg
    for h in lg.handlers[:]:
        h.close()
        lg.removeHandler(h)
    h = RotatingFileHandler(arquivo, maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    h.addFilter(_Filtro())
    h.setFormatter(_Formatador("%(asctime)s %(levelname)s %(message)s"))
    lg.addHandler(h)
    return lg
