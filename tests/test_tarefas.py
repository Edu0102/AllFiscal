import time

from toolbox.core import tarefas


def esperar(t):
    for _ in range(100):
        if t.status != "rodando":
            return
        time.sleep(0.02)


def test_conclui_com_progresso():
    t = tarefas.iniciar(lambda t: [t.avancar() for _ in range(3)] and "ok", total=3)
    esperar(t)
    assert t.status == "concluida" and t.feito == 3 and t.resultado == "ok"
    assert tarefas.obter(t.id) is t and tarefas.obter("x") is None


def test_cancelar():
    def lenta(t):
        while True:
            time.sleep(0.01)
            t.avancar()

    t = tarefas.iniciar(lenta, total=10**6)
    t.cancelar()
    esperar(t)
    assert t.status == "cancelada"


def test_erro_nao_vaza_detalhe():
    def quebra(t):
        raise ValueError("11222333000181")

    t = tarefas.iniciar(quebra, total=1)
    esperar(t)
    assert t.status == "erro" and "11222333000181" not in t.mensagem


def test_estado_segundos_restantes():
    t = tarefas.Tarefa(4)
    assert t.estado()["segundos_restantes"] is None
    t.avancar()
    assert isinstance(t.estado()["segundos_restantes"], int)
