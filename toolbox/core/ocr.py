import shutil
import sys
from pathlib import Path

_PADRAO = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


def caminho_tesseract() -> Path | None:
    if getattr(sys, "frozen", False):
        # Empacotado: só vale o Tesseract instalado junto do programa.
        p = Path(sys.executable).parent / "tesseract" / "tesseract.exe"
        return p if p.is_file() else None
    achado = shutil.which("tesseract")
    if achado:
        return Path(achado)
    return _PADRAO if _PADRAO.is_file() else None
