import ctypes
from ctypes import wintypes

_UI_FORBIDDEN = 0x1


class _Blob(ctypes.Structure):
    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


class FalhaDecifrar(OSError):
    pass


def _chamar(funcao: str, dados: bytes) -> bytes:
    crypt32, kernel32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    entrada = _Blob(len(dados), ctypes.cast(ctypes.c_char_p(dados), ctypes.POINTER(ctypes.c_char)))
    saida = _Blob()
    # escopo do usuário atual: sem CRYPTPROTECT_LOCAL_MACHINE
    ok = getattr(crypt32, funcao)(ctypes.byref(entrada), None, None, None, None,
                                  _UI_FORBIDDEN, ctypes.byref(saida))
    if not ok:
        raise (FalhaDecifrar if funcao == "CryptUnprotectData" else OSError)(
            "Falha na proteção de dados do Windows.")
    try:
        return ctypes.string_at(saida.pbData, saida.cbData)
    finally:
        kernel32.LocalFree(saida.pbData)


def proteger(dados: bytes) -> bytes:
    return _chamar("CryptProtectData", dados)


def desproteger(dados: bytes) -> bytes:
    return _chamar("CryptUnprotectData", dados)
