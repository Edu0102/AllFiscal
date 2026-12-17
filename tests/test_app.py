import socket

from toolbox import app


def test_deve_descartar():
    assert app.deve_descartar(0, 121, False)
    assert not app.deve_descartar(0, 119, False)
    assert not app.deve_descartar(0, 999, True)


def test_escolher_porta_ocupada():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    s.listen()
    ocupada = s.getsockname()[1]
    assert app.escolher_porta(ocupada) != ocupada
    s.close()


def test_lock_de_processo_morto_ignorado(dados):
    (dados / "instancia.json").write_text('{"pid": 999999, "porta": 1}')
    assert app.ler_lock() is None


def test_lock_sem_servidor_ignorado(dados):
    import os

    (dados / "instancia.json").write_text('{"pid": %d, "porta": 1}' % os.getpid())
    assert app.ler_lock() is None


def test_token_persistente(dados):
    assert app.obter_token() == app.obter_token()
    assert app.obter_token().encode() not in (dados / "sessao.bin").read_bytes()


def test_servidor_so_localhost_e_sem_access_log(dados):
    srv = app.criar_servidor(app.criar_app("tok", 8765), 8765)
    assert srv.config.host == "127.0.0.1"
    assert srv.config.access_log is False
    assert srv.config.log_config is None


def test_vigia_nao_propaga_erro(monkeypatch):
    import types

    def falha():
        raise RuntimeError("x")

    monkeypatch.setattr(app.banco_temp, "descartar", falha)
    monkeypatch.setattr(app.tarefas, "alguma_rodando", lambda: False)
    estado = types.SimpleNamespace(ultimo_sinal=-1000.0)
    app._vigiar_uma_vez(types.SimpleNamespace(state=estado))


def test_encerrar_com_falha_remove_lock_e_para(dados, monkeypatch):
    import types

    def falha():
        raise RuntimeError("x")

    monkeypatch.setattr(app.banco_temp, "descartar", falha)
    (dados / "instancia.json").write_text("{}")
    srv = types.SimpleNamespace(should_exit=False)
    parou = []
    icone = types.SimpleNamespace(stop=lambda: parou.append(1))
    app._encerrar(srv, icone)
    app._encerrar(srv, icone)
    assert not (dados / "instancia.json").exists()
    assert srv.should_exit and parou == [1]


def test_ja_em_execucao_detecta_mutex_existente():
    app.ja_em_execucao()
    assert app.ja_em_execucao() is True
