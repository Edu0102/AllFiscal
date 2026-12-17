import re

_PESOS_CNPJ = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)


def limpar(valor: str) -> str:
    return re.sub(r"[^0-9A-Z]", "", valor.upper())


def _dv_cnpj(base: str, pesos: tuple[int, ...]) -> int:
    resto = sum((ord(c) - 48) * p for c, p in zip(base, pesos)) % 11
    return 0 if resto < 2 else 11 - resto


def validar_cnpj(valor: str) -> bool:
    c = limpar(valor)
    if len(c) != 14 or not re.fullmatch(r"[0-9A-Z]{12}[0-9]{2}", c) or c == c[0] * 14:
        return False
    d1 = _dv_cnpj(c[:12], _PESOS_CNPJ)
    d2 = _dv_cnpj(c[:12] + str(d1), (6,) + _PESOS_CNPJ)
    return c[12:] == f"{d1}{d2}"


def validar_cpf(valor: str) -> bool:
    c = limpar(valor)
    if len(c) != 11 or not c.isdigit() or c == c[0] * 11:
        return False
    for n in (9, 10):
        resto = sum(int(c[i]) * (n + 1 - i) for i in range(n)) * 10 % 11
        if int(c[n]) != resto % 10:
            return False
    return True


def formatar_cpf(valor: str) -> str:
    c = limpar(valor)
    if len(c) != 11:
        return valor
    return f"{c[:3]}.{c[3:6]}.{c[6:9]}-{c[9:]}"


def formatar_cnpj(valor: str) -> str:
    c = limpar(valor)
    if len(c) != 14:
        return valor
    return f"{c[:2]}.{c[2:5]}.{c[5:8]}/{c[8:12]}-{c[12:]}"


def normalizar_cnpj(valor: str | int | float) -> str:
    if isinstance(valor, float) and valor.is_integer():
        valor = int(valor)
    c = limpar(str(valor))
    return c.zfill(14) if c.isdigit() and len(c) in (12, 13) else c
