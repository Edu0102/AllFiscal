# Toolbox Fiscal — briefing para o Claude Code

> Escrito em 17/12/2026. Antes de codar: leia tudo, leia os scripts citados, faça perguntas
> sobre o que estiver ambíguo e proponha um plano por fases. Só comece a implementar depois
> que eu aprovar o plano.

## 1. Objetivo

Juntar os scripts fiscais e utilitários que estão em `Business/Projects/Fiscal_Automacoes`
e `Business/Projects/Utilitarios_Python` num **único sistema** (a "Toolbox"), com interface
web local, para eu e os colegas do escritório de contabilidade usarmos no dia a dia.

Os scripts atuais são a **referência de regra de negócio**, não código a ser copiado: cada um
tem caminhos `C:/...` fixos, janelas Tkinter e lógica repetida. Reescreva usando um núcleo
compartilhado.

## 2. Decisões já tomadas

| Tema | Decisão |
|---|---|
| Interface | Web local: back-end Python (FastAPI ou Flask, você escolhe e justifica) + HTML/CSS/JS |
| Plataforma | Windows |
| Distribuição | `.exe` com instalador (PyInstaller + Inno Setup), sem exigir Python instalado. Ver `Business/Projects/Directory_Visualizer` como referência de empacotamento |
| Usuários | Eu e colegas do escritório; cada PC roda a sua própria instância |
| Custo | **Zero.** Nada de API paga, serviço na nuvem ou biblioteca com licença paga |
| Idioma | Interface e mensagens em português do Brasil |

## 3. Requisitos obrigatórios (segurança e privacidade)

1. **Tudo local.**
   - Servidor escutando **somente em `127.0.0.1`** (nunca `0.0.0.0`).
   - Nenhuma chamada de rede: sem CDN (CSS/JS/fontes vão empacotados), sem telemetria, sem checagem de atualização online.
   - Links externos (ex.: leis no Planalto) só abrem quando o usuário clica.
2. **Dados temporários.** O SQLite serve só como base de trabalho para relatórios:
   - Antes de cada consulta, o sistema escolhe sozinho entre **SQLite em memória** (`:memory:`) e **arquivo temporário**:
     estima o volume (soma do tamanho dos XMLs/PDFs selecionados × fator) e compara com a RAM livre (`psutil`).
     Ex.: memória se a estimativa for < 25% da RAM livre. **Essa escolha nunca aparece para o usuário.**
   - Os dados são descartados ao iniciar uma nova consulta, ao abrir o programa (cobre travamentos) e ao fechar.
   - No modo arquivo temporário, **apagar o arquivo inteiro** (não usar `DELETE`, que deixa restos no arquivo).
     Pasta temporária própria do app, limpa ao iniciar.
   - Nenhum banco permanente com dados de clientes.
3. **Logs sem dados sensíveis:** nada de CNPJ, CPF, nome de cliente, chave de NF-e ou valores em log ou em mensagem de erro técnica.
4. **Os únicos arquivos com dados que ficam no disco** são os que o usuário exporta de propósito (Excel/PDF), no local que ele escolher.
5. **Testes e exemplos só com dados fictícios** (ex.: "EMPRESA EXEMPLO 01 LTDA", CNPJ `00000000000001`). Nunca commitar dados reais.

## 4. Requisitos de experiência

- **Barras de progresso** em toda operação demorada (ler XMLs, OCR, gerar planilha, mover arquivos):
  "X de Y arquivos", estimativa de tempo e botão **Cancelar**.
- **Configurações por usuário:** as pastas de trabalho (ex.: raiz dos clientes, central de arquivos,
  caminhos de rede `\\servidor\...`) são definidas numa tela de configurações, não no código.
- **Escolha de pastas e arquivos:** como o servidor roda no mesmo PC, use caminho digitado + um
  navegador de pastas servido pelo back-end (sem upload de arquivos).
- **Operações que movem ou renomeiam arquivos:** mostrar uma prévia e só executar depois da confirmação do usuário.
- Navegação por categoria: **Fiscal** e **Utilitários**.

## 5. Arquitetura sugerida

- `core/`: funções compartilhadas
  - CNPJ/CPF (limpar, formatar, validar)
  - normalização de nomes
  - leitura da planilha de clientes
  - leitura de PDF (com OCR quando escaneado) e de XML de NF-e
  - banco temporário (seção 3.2)
  - progresso/cancelamento
  - configurações
- `tools/<ferramenta>/`: cada ferramenta usa o core e expõe suas rotas e sua página.
- `data/tabelas/`: tabelas legais versionadas por vigência (seção 7).
- Testes automatizados para os parsers de PDF/XML e para as calculadoras.
- Repositório git próprio, `.gitignore` cobrindo dados, saídas e `.venv`.

## 6. Inventário: ferramentas existentes → módulos

Caminhos relativos a `Business/Projects/`.

### Fiscal: pastas de clientes
| Script de referência | O que faz |
|---|---|
| `Fiscal_Automacoes/Simples_Nacional_Pastas/criar_pastas_clientes.py` | Cria as pastas de cada cliente a partir da planilha (`Nome (CNPJ)`) |
| `.../criar_pastas_clientes_com_meses.py` | O mesmo, mais as pastas de ano/mês e um arquivo com a árvore de pastas |
| `.../mover_pgdas_para_clientes.py` | Distribui os PDFs de PGDAS da "Central de Arquivos" para a pasta de cada cliente |
| `.../mover_situacao_fiscal_para_clientes.py` | Distribui os relatórios de situação fiscal para a pasta de cada cliente |
| `Fiscal_Automacoes/Organizador_PGDAS/organizar_pgdas_por_cliente.py` | Variante antiga da mesma ideia; **unificar** com o anterior |
| `Fiscal_Automacoes/Organizador_Fiscal/organizar_pastas_fiscais.py` + `modelo_pastas.json` | Compara a pasta de uma empresa com o modelo, sugere criar pastas e mover arquivos soltos. **O `modelo_pastas.json` deve virar a configuração central de estrutura de pastas** para todas as ferramentas acima |

Exemplos fictícios: `clientes.xlsx` e `estrutura_clientes_EXEMPLO.txt` na mesma pasta.

### Fiscal: XML / NF-e → **módulo de relatórios**
| Script de referência | O que faz |
|---|---|
| `Fiscal_Automacoes/Ferramentas_XML_NFe/resumir_nfe_por_mes_uf_cfop.py` | Resumo por mês, UF e CFOP, separando entrada e saída |
| `.../apurar_icms_st_e_pis_cofins_monofasico.py` | Apuração de ICMS-ST e PIS/COFINS monofásico (**tem erro de indentação na linha 14 desde o original**) |
| `.../buscar_produtos_em_xml.py` e `..._v2_janela.py` | Busca de produtos nos XMLs |
| `.../conferir_chaves_nfe_txt_x_pasta.py` | Cruza uma lista de chaves (.txt) com os arquivos de uma pasta |
| `.../renomear_pdf_nfe_pela_chave.py` | Renomeia DANFEs pela chave de 44 dígitos e exporta a lista de chaves |

**Isto deve ser muito aperfeiçoado:**
- Em vez de um script por relatório, uma **etapa de importação** lê os XMLs uma vez para o banco temporário
  (nota, emitente, destinatário, datas, itens, NCM, CFOP, CST/CSOSN, bases e valores de ICMS/ST/PIS/COFINS/IPI,
  e campos de IBS/CBS quando existirem).
- Os relatórios viram **consultas com filtros** (empresa, período, entrada/saída, UF, CFOP, NCM, produto),
  com exportação para Excel e PDF.
- Deve ser fácil criar relatórios novos.
- **Relatórios a definir comigo.** Sugestões iniciais:
  - faturamento por mês
  - compras x vendas
  - produtos mais vendidos
  - ICMS-ST por produto
  - notas canceladas
  - sequência de numeração com notas faltando
- Integração futura possível: `Business/Projects/Xml Downloader` alimenta essa importação.

### Fiscal: PDFs e INSS
| Script de referência | O que faz |
|---|---|
| `Fiscal_Automacoes/Identificar_Clientes_em_PDFs/identificar_clientes_em_pdfs_v2.py` / `_v3.py` | Lê PDFs (OCR nos escaneados), descobre quais CNPJs da lista de clientes aparecem em cada um e mostra um painel com prévia. **Partir da v3** (tem classificação manual). Já tem painel HTML aproveitável |
| `Fiscal_Automacoes/Planilha_INSS_Simples_Nacional/gerar_planilha_inss_pgdas.py` / `_v2.py` | Gera uma planilha com o INSS (cód. 1006) de cada cliente a partir das guias DAS. **Partir da v2** |

### Utilitários
| Script de referência | Observação |
|---|---|
| `Utilitarios_Python/Validador_CPF/validar_cpf.py` | Virar validador de CPF **e CNPJ** (reaproveitar o core) |
| `Utilitarios_Python/Extrato_PDF_para_Excel/converter_extrato_pdf_para_excel.py` | Extrato bancário em PDF para planilha |
| `Utilitarios_Python/Cronometro/cronometro.py` | Reescrever 100% no navegador (JS) |
| `Utilitarios_Python/Contador_Cliques_e_Teclas/*.py` | Usa `pynput` no back-end (funciona porque o servidor é local); só conta enquanto a toolbox está aberta |

**Fora do escopo:** Pomodoro, integração com Notion.

## 7. Ferramentas novas

### 7.1 Calculadora de alíquota efetiva do Simples Nacional
- **Fórmula** (LC 123/2006, art. 18, § 1º-A, incluído pela LC 155/2016): `[(RBT12 × alíquota nominal) − parcela a deduzir] ÷ RBT12`.
- **Entradas:** competência (mês/ano), anexo (I a V), RBT12 (ou os 12 meses de receita para o app somar) e receita do mês.
- **Saídas:** faixa, alíquota nominal, alíquota efetiva, valor do DAS e **partilha por tributo** conforme o anexo
  (cuidado com as regras da 5ª/6ª faixa e o ISS limitado).
- **Fator R** (art. 18, § 24): folha de 12 meses (com pró-labore e encargos) ÷ receita de 12 meses;
  ≥ 28% → Anexo III, senão Anexo V, para as atividades sujeitas a isso.
- **Mudança de 2027:** a LC 214/2025 altera o período do RBT12 e do FS12 a partir de 01/01/2027
  (passam a considerar os 12 meses antes do mês anterior ao período de apuração).
  A calculadora deve aplicar a regra certa **de acordo com a competência informada**. Confira o texto vigente antes de implementar.
- Tabelas dos anexos em `data/tabelas/` com **data de início e fim de vigência**. Cálculos de competências antigas usam a tabela da época.

### 7.2 Base legal no rodapé (vale para toda página de cálculo)
Rodapé com:
- os dispositivos legais usados (lei, artigo, parágrafo)
- o link para o texto oficial (Planalto/Receita), que só abre ao clicar
- a data em que as tabelas foram conferidas
- o aviso: "Ferramenta de apoio; confira a norma vigente antes de aplicar a um caso concreto."

### 7.3 Checklist de emissão de NF-e e NFS-e
- **NF-e:** checklist completo, por ser um padrão nacional:
  - destinatário/IE
  - natureza da operação
  - CFOP coerente com UF e operação
  - NCM
  - CST/CSOSN conforme o regime
  - ICMS-ST/DIFAL quando aplicável
  - informações complementares
  - campos de IBS/CBS da reforma tributária (conferir o leiaute vigente)
- **NFS-e:** itens comuns (código do serviço/LC 116, local de incidência do ISS, retenções, tomador)
  e **regras por município cadastráveis** por mim.
- Itens configuráveis (arquivo de dados), com a base legal de cada item quando houver.
- **Não guarda dados de clientes.** Opção de exportar PDF do checklist preenchido.

## 8. Ordem sugerida (ajuste no plano)

1. **Esqueleto:**
   - servidor local, página inicial com as categorias
   - configurações
   - core (CNPJ/CPF, planilha de clientes, progresso, banco temporário)
   - empacotamento `.exe` funcionando desde cedo
2. Calculadora do Simples + rodapé legal (pequena e muito útil; valida o padrão das páginas).
3. Ferramentas de pastas de clientes (com prévia e confirmação).
4. Importação de XML + relatórios.
5. PDFs/INSS.
6. Checklist NF-e/NFS-e.
7. Utilitários.
8. Instalador final.

## 9. Como trabalhar comigo

- Sou júnior em contabilidade e estou me formando em Gestão de TI: explique as decisões técnicas.
- Pergunte antes de decisões que mudam o escopo.
- Antes de dizer que algo está pronto, rode os testes e mostre o resultado.
