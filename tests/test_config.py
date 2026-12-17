from toolbox.core import config


def test_padrao_quando_ausente(dados):
    assert config.carregar() == config.Config()


def test_salvar_e_carregar(dados):
    config.salvar(config.Config(raiz_clientes=r"\\servidor\fiscal"))
    assert config.carregar().raiz_clientes == r"\\servidor\fiscal"


def test_json_invalido_volta_ao_padrao(dados):
    (dados / "config.json").write_text("{quebrado", encoding="utf-8")
    assert config.carregar() == config.Config()


def test_limpar_temp(dados):
    (config.pasta_temp() / "x.db").write_bytes(b"1")
    config.limpar_temp()
    assert list(config.pasta_temp().iterdir()) == []
