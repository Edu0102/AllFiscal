from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Ferramenta:
    id: str
    nome: str
    categoria: Literal["Fiscal", "Utilitários"]
    descricao: str
    status: Literal["ativa", "em_desenvolvimento"] = "em_desenvolvimento"


_F, _U = "Fiscal", "Utilitários"
FERRAMENTAS: list[Ferramenta] = [
    Ferramenta("simples-nacional", "Calculadora do Simples Nacional", _F, "Calcula o imposto do Simples Nacional.", "ativa"),
    Ferramenta("organizador-empresa", "Organizador de empresa", _F, "Organiza os arquivos de uma empresa."),
    Ferramenta("pasta-cliente-novo", "Criar pasta de cliente novo", _F, "Cria a estrutura de pastas de um cliente novo."),
    Ferramenta("importacao-xml", "Importação de XML e relatórios", _F, "Importa XMLs e gera relatórios."),
    Ferramenta("renomear-danfe", "Renomear DANFE pela chave", _F, "Renomeia os PDFs de DANFE pela chave de acesso."),
    Ferramenta("conferir-chaves", "Conferir chaves × pasta", _F, "Confere uma lista de chaves com os arquivos da pasta."),
    Ferramenta("buscar-produtos-xml", "Buscar produtos em XML", _F, "Procura produtos dentro de XMLs."),
    Ferramenta("inss-cliente", "Planilha de INSS (um cliente)", _F, "Monta a planilha de INSS de um cliente."),
    Ferramenta("checklist-nfe-nfse", "Checklist NF-e/NFS-e", _F, "Confere as notas emitidas no período."),
    Ferramenta("pastas-todos-clientes", "Criar pastas de todos os clientes", _F, "Cria as pastas do período para todos os clientes."),
    Ferramenta("distribuir-pgdas", "Distribuir PGDAS e Situação Fiscal", _F, "Distribui os PDFs na pasta de cada cliente."),
    Ferramenta("identificar-clientes-pdf", "Identificar clientes em PDFs", _F, "Descobre a qual cliente pertence cada PDF."),
    Ferramenta("inss-todas", "Planilha de INSS (todas as empresas)", _F, "Monta a planilha de INSS de todas as empresas."),
    Ferramenta("validador-cpf-cnpj", "Validador CPF/CNPJ", _U, "Confere se um CPF ou CNPJ é válido."),
    Ferramenta("extrato-pdf-excel", "Extrato PDF → Excel", _U, "Converte extratos em PDF para Excel."),
    Ferramenta("cronometro", "Cronômetro", _U, "Mede o tempo de uma tarefa."),
    Ferramenta("contador-cliques-teclas", "Contador de cliques e teclas", _U, "Conta cliques e teclas digitadas."),
]
