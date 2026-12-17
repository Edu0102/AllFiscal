from toolbox.core import nomes

def test_normalizar():
    assert nomes.normalizar("  Empresa   Exemplo Ação ") == "EMPRESA EXEMPLO ACAO"

def test_chave():
    assert nomes.chave("Notas Fiscais - Fechamentos") == "notasfiscaisfechamentos"
    assert nomes.chave("DECLARAÇÕES") == nomes.chave("Declaracoes")
