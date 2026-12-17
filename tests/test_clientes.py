from toolbox.core import clientes

TEXTO = ("Nome\tCNPJ\n"
         "Empresa Exemplo 01 Ltda\t11.222.333/0001-81\n"
         "\n"
         "EMPRESA EXEMPLO 02 LTDA\t1222333000181\n"
         "empresa exemplo 03\t12.abc.345/01de-35\n"
         "Empresa Exemplo 01 Ltda\t11222333000181\n")


def test_interpretar():
    lista = clientes.interpretar(TEXTO)
    assert [c.cnpj for c in lista] == ["11222333000181", "01222333000181", "12ABC34501DE35"]
    assert lista[0].nome == "EMPRESA EXEMPLO 01 LTDA"
    assert lista[0].valido and lista[2].valido
    assert not lista[1].valido        # DV não confere, mas fica na lista


def test_ponto_e_virgula_e_cnpj_na_primeira_coluna():
    assert clientes.interpretar("11222333000181;Empresa Exemplo 01")[0].nome == "EMPRESA EXEMPLO 01"


def test_ciclo_cifrado(dados):
    clientes.salvar(clientes.interpretar(TEXTO))
    bruto = (dados / "clientes.bin").read_bytes()
    assert b"EXEMPLO" not in bruto and b"11222333000181" not in bruto
    assert len(clientes.carregar()) == 3
    clientes.apagar()
    assert clientes.carregar() == []


def test_arquivo_corrompido_vira_lista_vazia(dados):
    (dados / "clientes.bin").write_bytes(b"lixo")
    assert clientes.carregar() == []
    assert not (dados / "clientes.bin").exists()


def test_erro_de_leitura_nao_apaga(dados, monkeypatch):
    from pathlib import Path

    clientes.salvar(clientes.interpretar(TEXTO))

    def falha(self):
        raise OSError("rede")

    with monkeypatch.context() as m:
        m.setattr(Path, "read_bytes", falha)
        assert clientes.carregar() == []
    assert len(clientes.carregar()) == 3


def test_chave_desconhecida_ou_ausente_nao_apaga(dados):
    import json

    from toolbox.core import dpapi

    bruto = json.dumps([{"cnpj": "11222333000181", "nome": "X", "valido": True, "novo": 1},
                        {"cnpj": "12ABC34501DE35"}]).encode()
    (dados / "clientes.bin").write_bytes(dpapi.proteger(bruto))
    lista = clientes.carregar()
    assert [c.cnpj for c in lista] == ["11222333000181", "12ABC34501DE35"]
    assert (dados / "clientes.bin").exists()


def test_json_invalido_apos_decifrar_nao_apaga(dados):
    from toolbox.core import dpapi

    (dados / "clientes.bin").write_bytes(dpapi.proteger(b"nao e json"))
    assert clientes.carregar() == []
    assert (dados / "clientes.bin").exists()
