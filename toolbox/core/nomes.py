import re
import unicodedata


def _sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))


def normalizar(nome: str) -> str:
    return " ".join(_sem_acento(nome).upper().split())


def chave(nome: str) -> str:
    return re.sub(r"[^a-z0-9]", "", _sem_acento(nome).lower())
