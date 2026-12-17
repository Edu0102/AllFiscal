import logging

import pytest

from toolbox.core import log


@pytest.fixture(autouse=True)
def _fecha_handlers():
    yield
    lg = logging.getLogger("toolbox")
    for h in lg.handlers[:]:
        h.close()
        lg.removeHandler(h)


def test_mascarar():
    assert "11222333000181" not in log.mascarar("cnpj 11222333000181 lido")
    assert "11.222.333/0001-81" not in log.mascarar("x 11.222.333/0001-81")
    assert "12.ABC.345/01DE-35" not in log.mascarar("x 12.ABC.345/01DE-35")
    assert "529.982.247-25" not in log.mascarar("cpf 529.982.247-25")
    assert "1234,56" not in log.mascarar("total R$ 1.234,56")
    chave = "3" * 44
    assert chave not in log.mascarar(f"nota {chave}")
    assert log.mascarar("processados 120 de 300") == "processados 120 de 300"


def test_filtro_no_arquivo(dados):
    lg = log.configurar()
    lg.warning("falhou em %s", "11222333000181")
    for h in lg.handlers:
        h.flush()
    assert "11222333000181" not in (dados / "logs" / "toolbox.log").read_text(encoding="utf-8")


def test_excecao_mascarada(dados):
    lg = log.configurar()
    try:
        raise ValueError("11222333000181")
    except ValueError:
        lg.exception("erro")
    for h in lg.handlers:
        h.flush()
    texto = (dados / "logs" / "toolbox.log").read_text(encoding="utf-8")
    assert "ValueError" in texto
    assert "11222333000181" not in texto


def test_configurar_idempotente_e_troca_de_pasta(dados, tmp_path_factory, monkeypatch):
    assert log.configurar() is log.configurar()
    assert len(log.configurar().handlers) == 1
    outra = tmp_path_factory.mktemp("outra")
    monkeypatch.setenv("TOOLBOX_DADOS", str(outra))
    lg = log.configurar()
    assert len(lg.handlers) == 1
    lg.info("ok")
    assert (outra / "logs" / "toolbox.log").exists()
