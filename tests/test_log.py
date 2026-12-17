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
    assert log.mascarar("cnpj 11222333000181 lido") == "cnpj [oculto] lido"
    assert log.mascarar("x 11.222.333/0001-81") == "x [oculto]"
    assert log.mascarar("x 12.ABC.345/01DE-35") == "x [oculto]"
    assert log.mascarar("x 12.abc.345/01de-35") == "x [oculto]"
    assert log.mascarar("cpf 529.982.247-25") == "cpf [oculto]"
    assert log.mascarar("total R$ 1.234,56") == "total [oculto]"
    assert log.mascarar("nota " + "3" * 44) == "nota [oculto]"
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


def test_excecao_sem_mensagem(dados):
    lg = log.configurar()
    try:
        caminho = "\\\\servidor\\fiscal\\EMPRESA " + "EXEMPLO 01 LTDA (11222333000181)\\a.pdf"  # fora do texto do frame
        raise OSError(2, "x", caminho)
    except OSError:
        lg.exception("erro")
    for h in lg.handlers:
        h.flush()
    texto = (dados / "logs" / "toolbox.log").read_text(encoding="utf-8")
    assert "EMPRESA EXEMPLO" not in texto
    assert "FileNotFoundError" in texto
    assert lg.propagate is False
