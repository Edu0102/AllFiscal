def test_config_ida_e_volta(cli, dados):
    r = cli.put("/api/config", json={"raiz_clientes": r"\\servidor\fiscal", "central_arquivos": ""})
    assert r.json()["raiz_clientes"] == r"\\servidor\fiscal"
    assert cli.get("/api/config").json()["raiz_clientes"] == r"\\servidor\fiscal"


def test_config_tipo_invalido(cli):
    assert cli.put("/api/config", json={"raiz_clientes": 1, "central_arquivos": ""}).status_code == 422


def test_clientes(cli, dados):
    r = cli.post("/api/clientes", json={"texto": "Empresa Exemplo 01\t11222333000181"})
    assert r.json()["clientes"][0]["cnpj"] == "11.222.333/0001-81"
    assert cli.delete("/api/clientes").status_code == 204
    assert cli.get("/api/clientes").json()["total"] == 0


def test_clientes_invalidos_e_limite(cli):
    r = cli.post("/api/clientes", json={"texto": "X\t11222333000182"}).json()
    assert (r["total"], r["invalidos"]) == (1, 1)
    assert cli.post("/api/clientes", json={"texto": "x" * 2_000_001}).status_code == 422


def test_pastas_lista_e_filtra(cli, tmp_path):
    (tmp_path / "b").mkdir(); (tmp_path / "a.pdf").write_bytes(b""); (tmp_path / "c.txt").write_bytes(b"")
    (tmp_path / "desktop.ini").write_bytes(b"")
    r = cli.get("/api/pastas", params={"caminho": str(tmp_path), "arquivos": True, "ext": "pdf"}).json()
    assert [i["nome"] for i in r["itens"]] == ["b", "a.pdf"]
    assert r["pai"] == str(tmp_path.parent)
    r = cli.get("/api/pastas", params={"caminho": str(tmp_path)}).json()
    assert [i["nome"] for i in r["itens"]] == ["b"]


def test_pastas_ordem_sem_acento(cli, tmp_path):
    for n in ("Zeta", "árvore", "Beta"):
        (tmp_path / n).mkdir()
    r = cli.get("/api/pastas", params={"caminho": str(tmp_path)}).json()
    assert [i["nome"] for i in r["itens"]] == ["árvore", "Beta", "Zeta"]


def test_pasta_inexistente(cli, tmp_path):
    r = cli.get("/api/pastas", params={"caminho": str(tmp_path / "nao")})
    assert r.status_code == 404 and r.json()["erro"] == "Pasta não encontrada."


def test_pasta_sem_permissao(cli, tmp_path, monkeypatch):
    import os

    def nega(_):
        raise PermissionError

    monkeypatch.setattr(os, "scandir", nega)
    r = cli.get("/api/pastas", params={"caminho": str(tmp_path)})
    assert r.status_code == 403 and r.json()["erro"] == "Sem permissão para abrir esta pasta."


def test_pasta_rede_fora(cli, tmp_path, monkeypatch):
    import os

    def falha(_):
        raise OSError(53, "rede")

    monkeypatch.setattr(os, "scandir", falha)
    r = cli.get("/api/pastas", params={"caminho": str(tmp_path)})
    assert r.status_code == 503 and "rede" in r.json()["erro"]


def test_raiz_lista_unidades(cli):
    assert any(i["caminho"].startswith("C:") for i in cli.get("/api/pastas").json()["itens"])


def test_raiz_inclui_configuradas(cli, tmp_path):
    cli.put("/api/config", json={"raiz_clientes": str(tmp_path), "central_arquivos": ""})
    assert any(i["caminho"] == str(tmp_path) for i in cli.get("/api/pastas").json()["itens"])


def test_tarefa_inexistente(cli):
    assert cli.get("/api/tarefas/xyz").status_code == 404
    assert cli.post("/api/tarefas/xyz/cancelar").status_code == 204


def test_pai_da_raiz_de_unidade_e_vazio(cli):
    r = cli.get("/api/pastas", params={"caminho": "C:\\"}).json()
    assert r["pai"] == ""
    assert cli.get("/api/pastas").json()["pai"] is None


def test_clientes_sem_cnpj_nao_apaga_lista(cli):
    cli.post("/api/clientes", json={"texto": "Empresa Exemplo 01\t11222333000181"})
    r = cli.post("/api/clientes", json={"texto": "texto sem cnpj"})
    assert r.status_code == 422
    assert r.json() == {"erro": "Nenhum CNPJ encontrado no texto colado."}
    assert cli.get("/api/clientes").json()["total"] == 1


def test_raiz_lista_unidades_pelo_bitmask(cli, monkeypatch):
    from toolbox.web import rotas_api

    monkeypatch.setattr(rotas_api, "_mascara_unidades", lambda: 0b11111)  # A B C D E
    nomes_ = [i["nome"] for i in cli.get("/api/pastas").json()["itens"]]
    assert nomes_ == ["C:\\", "D:\\", "E:\\"]
