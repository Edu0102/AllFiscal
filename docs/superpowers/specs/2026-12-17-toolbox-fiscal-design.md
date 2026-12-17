# Toolbox Fiscal — design

Data: 17/12/2026. Complementa o briefing `PROMPT_toolbox.md` (raiz do projeto), que continua valendo
em tudo que este documento não muda. Onde os dois divergem, vale este documento.

## 1. Intenção

Um único programa Windows, com interface no navegador, que junta os scripts fiscais e utilitários
do escritório de contabilidade (ver inventário no briefing, seção 6) e acrescenta ferramentas novas
(calculadora do Simples, relatórios de NF-e, checklist de emissão). Usado pelo autor e colegas, cada um
no seu PC. O objetivo de fundo é **padronizar o trabalho do escritório**: uma estrutura de pastas,
uma lista de clientes, um jeito de rodar cada rotina, sem caminhos fixos no código.

Sucesso = os colegas instalam um `.exe`, colam a lista de clientes uma vez, configuram as pastas e
usam as ferramentas no dia a dia sem abrir Python nem editar script.

### Metas
- Todas as ferramentas do inventário (briefing §6) reescritas sobre um núcleo comum.
- Ferramentas novas do briefing §7.
- Instalador que funciona num PC sem Python, com Tesseract incluso.

### Fora de escopo
- Pomodoro, Notion.
- Regimes além do Simples Nacional na estrutura de pastas (vêm depois; o formato já comporta).
- Integração com Google Planilhas (último recurso, não planejada).
- Acabamento visual: o CSS das fases 1–7 é funcional e limpo; **um passe dedicado de CSS acontece
  depois do build final** (decisão do autor).

### Anti-metas (falharia mesmo "funcionando")
- Qualquer dado de cliente ficando legível no disco fora de um arquivo que o usuário exportou.
- Mover/renomear arquivo sem prévia e confirmação.
- Qualquer tráfego de rede não iniciado por clique do usuário.
- Exigir que o colega edite JSON ou código para uso normal.

## 2. Restrições (resumo do briefing §2–§4, sem alterações)
Windows; custo zero; pt-BR; servidor só em `127.0.0.1`; sem CDN/telemetria; SQLite temporário com
escolha automática memória/arquivo invisível ao usuário e descarte (nova consulta, abertura, fechamento);
logs sem CNPJ/CPF/nomes/chaves/valores; testes só com dados fictícios; barras de progresso com
"X de Y", estimativa e Cancelar; configurações por usuário; navegador de pastas servido pelo back-end;
prévia + confirmação em tudo que move/renomeia; navegação Fiscal / Utilitários.

## 3. Decisões tomadas na conversa

| Tema | Decisão | Por quê |
|---|---|---|
| Estrutura de pastas | `modelo_pastas.json` (Organizador_Fiscal) é a **fonte única**, e só o modelo **Simples Nacional** por enquanto | É o modelo real do escritório; os outros scripts tinham estruturas divergentes |
| Hierarquia acima da empresa | `<raiz>\<Regime>\<Situação>\<EMPRESA (CNPJ)>`, como o organizador espera | Idem |
| Destino do PGDAS | `Declarações/PG-DAS/<ano>/<mês>` (regra do modelo), não mais `Fechamento/` | Idem |
| Lista de clientes | Campo onde o usuário **cola linhas** (copiadas do Google Planilhas = separadas por TAB; aceitar também `;` e `,`). Coluna de CNPJ detectada sozinha (14 dígitos após limpar; completar zeros à esquerda se 12–13 dígitos, como o v3), nome = outra coluna de texto | Mais prático que manter um `.xlsx`; Google Sheets via API só em último caso |
| Guarda da lista | Salva no perfil do usuário **cifrada com DPAPI** (conta do Windows), botão "Apagar lista" | Uso diário sem deixar dado legível no disco. Exceção consciente ao "só exportações ficam no disco" |
| Tesseract | Incluso no instalador, com o idioma `por` | OCR precisa funcionar sem instalação manual |
| Como abre | **Navegador padrão** do usuário em `http://127.0.0.1:<porta>` + **ícone na bandeja** (Abrir / Sair) | Autor prefere abas/zoom/Ctrl+F do navegador e aceita o código extra |
| Back-end | **FastAPI** + uvicorn | Validação automática das entradas (fronteira de confiança), doc das rotas para estudo |
| Front-end | HTML/CSS/JS puro, sem build; um JS comum com componentes (progresso, navegador de pastas, tabela, rodapé legal, colar lista) | Páginas são formulários + tabelas; sem toolchain JS para manter |
| Empacotamento | PyInstaller `onedir` + Inno Setup, como `Directory_Visualizer/instalador` | Referência que já funciona; `onedir` abre mais rápido |
| Onde ficam as pastas | **Servidor de rede compartilhado** (`\\servidor\...`), vários colegas mexendo; pastas **ainda no formato antigo** | Fato informado pelo autor |
| Escopo da v1 | Só ferramentas de **um cliente / uma pasta por vez** ficam ativas. As que percorrem **todas as empresas** aparecem **em cinza, "em desenvolvimento"** (ver §8) | Decisão do autor |
| Nomenclatura | O autor pode propor mudanças de nomes de pastas; elas entram no `modelo_pastas.json` e o organizador passa a segui-las | Decisão do autor |
| Calculadora do Simples | Receita do mês em **várias linhas** (cada linha: anexo + segregação — ICMS-ST, PIS/COFINS monofásico, ISS retido etc.), partilha calculada por linha e somada | Decisão do autor; é como o PGDAS funciona |

### Decisões do construtor (pode corrigir)
- **Localizar a pasta de um cliente:** busca por CNPJ (14 dígitos, no nome da pasta) em qualquer lugar abaixo da raiz, aceitando formato antigo e novo. Pasta de cliente novo é criada em `<raiz>\Simples Nacional\Ativa`.
- **Migração do formato antigo:** feita pelo **organizador de empresa, uma empresa por vez**: ele sugere renomear pastas antigas para os nomes do modelo (ex. `DECLARACOES` → `Declarações`, `FECHAMENTOS/2025/01` → `Notas Fiscais - Fechamentos/2025/01 - Janeiro`), criar as que faltam e mover soltos. Comparação de nomes tolerante a acento/maiúsculas (como `norm()` do organizador). Sem migração em massa na v1.
- **Servidor compartilhado:** na execução, revalidar cada item da prévia (origem ainda existe, destino ainda livre); nunca sobrescrever; "desfazer" só reverte item cujo arquivo continua exatamente onde a Toolbox o deixou, e reporta os demais.
- **Importação de XML:** uma empresa por importação, escolhida da lista (ou CNPJ digitado); entrada/saída pela comparação de emitente/destinatário com esse CNPJ (não por `tpNF`).
- **Checklist:** regras por município editáveis **dentro do programa**, com exportar/importar arquivo para passar aos colegas. Tabelas legais e itens base do checklist vêm com cada versão.
- **Extrato PDF→Excel:** pedir ao autor modelos fictícios dos bancos usados ao chegar na fase 7.
- **INSS de um cliente:** lê `PG-DAS` em qualquer profundidade sob a pasta do cliente, formato antigo (`DECLARACOES`/`DECLARAÇÕES`) ou novo (`Declarações`).
- **Adiado junto com as ferramentas em cinza:** renomear ou não os PDFs ao distribuir PGDAS/Situação Fiscal; filiais com mesma raiz de CNPJ (casar por CNPJ completo).

## 4. Abordagens consideradas

- **Como abre:** (A) janela própria via pywebview — fechar = sair, limpeza garantida, menos código;
  (B) navegador padrão + bandeja + sinal de vida — abas e ferramentas do navegador, mais código.
  **Escolhida B** pelo autor, pela praticidade.
- **Back-end:** (A) FastAPI — validação embutida; (B) Flask — mais simples, validação à mão;
  (C) `http.server` da stdlib como os scripts atuais — zero dependência, tudo à mão.
  **Escolhida A.**

## 5. Comportamento do processo (consequência de "navegador + bandeja")

- **Uma instância por PC:** ao abrir o `.exe`, se já houver uma Toolbox rodando, só abre o navegador
  nela e sai. (Arquivo de lock na pasta de dados do app com porta + PID.)
- **Porta:** tenta uma porta fixa (ex. 8765) para que o favorito do navegador funcione; se ocupada,
  usa uma livre.
- **Proteção do servidor local** (outros sites abertos no mesmo navegador podem tentar chamar
  `127.0.0.1`): rejeitar requisições cujo `Host` não seja `127.0.0.1:<porta>`/`localhost:<porta>`
  (evita *DNS rebinding*) e exigir um token de sessão: o `.exe` abre o navegador com
  `/?t=<token>`, o servidor troca por cookie `HttpOnly; SameSite=Strict`, e toda rota de API exige o
  cookie. Sem isso, qualquer página da internet aberta no navegador poderia mandar mover arquivos.
- **Sinal de vida:** cada página aberta avisa o servidor periodicamente (ex. a cada 10 s).
  Sem sinal por ~2 min **e** sem tarefa rodando → descarta os dados temporários (o programa continua
  na bandeja). "Sair" na bandeja → cancela tarefas, descarta dados, encerra.
- **Ao abrir:** apaga a pasta temporária própria do app (cobre travamentos).

## 6. Arquitetura

```
toolbox/
  app.py              # sobe uvicorn em 127.0.0.1, bandeja, lock de instância, abre navegador
  core/
    documentos.py     # CNPJ/CPF: limpar, formatar, validar
    nomes.py          # normalização (sem acento, maiúsculas, comparação tolerante)
    clientes.py       # colar/parsear lista, guardar com DPAPI, apagar
    estrutura.py      # carrega modelo_pastas.json; resolve @ano/@mes; regras de destino
    pdf.py            # texto (PyMuPDF/pdfplumber) + OCR (Tesseract empacotado) quando escaneado
    nfe.py            # parser de XML de NF-e (incl. eventos de cancelamento, IBS/CBS se houver)
    banco_temp.py     # SQLite :memory: ou arquivo temporário (briefing §3.2)
    tarefas.py        # tarefas em segundo plano: progresso, estimativa, cancelamento
    config.py         # configurações por usuário (%LOCALAPPDATA%\ToolboxFiscal)
    operacoes.py      # prévia → confirmação → execução de mover/renomear/criar; nunca sobrescreve
    exportar.py       # Excel (openpyxl) e PDF
    log.py            # logger que só registra eventos e contagens, nunca conteúdo
  tools/<ferramenta>/ # rotas.py + pagina.html (+ js próprio se preciso)
  static/             # css/js comuns, fontes locais
  data/tabelas/       # tabelas legais por vigência (JSON)
  data/checklists/    # itens de NF-e/NFS-e e regras por município
tests/
instalador/           # .spec do PyInstaller, setup.iss, Tesseract
```

- **Progresso:** a tarefa roda numa thread; a página consulta `GET /api/tarefas/<id>` a cada ~0,5 s
  (feito, total, estimativa, mensagens). Cancelar = sinal que a tarefa checa entre um arquivo e outro.
- **Operações de arquivo:** toda ferramenta que move/renomeia/cria monta uma **lista de operações**
  (prévia) que a página mostra; o usuário pode desmarcar itens; só então executa. Nome de destino já
  existente → sufixo ` (2)`, nunca sobrescreve. Registro da última operação para **desfazer**
  (o organizador e o v3 já fazem isso; manter). O registro de desfazer contém caminhos (= nomes de
  clientes) → cifrar com DPAPI como a lista, e descartar ao executar uma nova operação.
- **Relatórios de NF-e:** etapa de importação lê os XMLs uma vez para o banco temporário
  (campos do briefing §6); cada relatório é **uma consulta SQL + definição de filtros/colunas**
  num arquivo por relatório, para que criar um novo seja escrever só isso.
- **Tabelas legais:** JSON com `inicio_vigencia`/`fim_vigencia`, fonte (dispositivo + link) e
  `data_conferencia`. O rodapé legal (briefing §7.2) é gerado a partir disso.

## 7. Bugs/variações nos scripts de referência a não copiar
- `apurar_icms_st...py`: erro de indentação (linha 14) e classificação de ST só por CST/CSOSN
  `10/60/70/500` — revisar a lista de CST/CSOSN ao reescrever (ex. 201/202/203 também envolvem ST).
- `resumir_nfe...py`: ignora silenciosamente XMLs com erro; não trata canceladas. Na Toolbox, contar
  e mostrar os ignorados (sem expor conteúdo).
- PGDAS: `organizar_pgdas_por_cliente.py` e `mover_pgdas_para_clientes.py` viram uma ferramenta só.

## 8. Fases (ordem do briefing §8, ajustada)

1. **Esqueleto:** `app.py` (servidor, bandeja, instância única, token, sinal de vida, limpeza),
   página inicial Fiscal/Utilitários, Configurações, core (documentos, nomes, clientes+DPAPI,
   tarefas, banco_temp, config, log), componente de navegador de pastas, **`.exe` + instalador
   mínimo funcionando** (já com Tesseract).
2. **Calculadora do Simples + rodapé legal** (briefing §7.1–7.2), com receita em várias linhas
   (anexo + segregação por linha; Fator R decide III/V nas linhas sujeitas a ele). Antes de codar, conferir o texto
   vigente da LC 123/2006 e da LC 214/2025 quanto ao período do RBT12/FS12 a partir de 01/01/2027 e
   registrar a fonte na tabela.
3. **Pastas de um cliente:** organizador de empresa (comparar com modelo, sugerir renomear/criar/mover
   — é também a migração do formato antigo) e criar pasta de cliente novo. Prévia, confirmação, desfazer.
   **Em cinza:** criar pastas de todos os clientes; distribuir PGDAS e Situação Fiscal da Central de Arquivos.
4. **Importação de XML + relatórios** de uma empresa (sugestões do briefing como primeira leva);
   renomear DANFE pela chave, conferir chaves txt × pasta e buscar produtos entram aqui como
   ferramentas de pasta.
5. **INSS de um cliente** (base: v2). **Em cinza:** INSS de todas as empresas; identificar clientes
   em PDFs (base: v3, cruza com a lista inteira). O core de PDF/OCR é feito aqui mesmo assim, pois o
   INSS e o extrato usam.
6. **Checklist NF-e/NFS-e** com export PDF, sem guardar dados.
7. **Utilitários:** validador CPF/CNPJ, extrato PDF→Excel, cronômetro (JS), contador de cliques/teclas.
8. **Instalador final.**
9. **Passe de CSS** dedicado.

Cada fase termina com testes rodando e mostrados ao autor.

Ferramentas "em cinza": aparecem no menu com o selo "em desenvolvimento", sem rota funcional; a
ativação de cada uma é um trabalho futuro que reabre as perguntas adiadas (§3).

## 9. Deixado para o construtor
- Bibliotecas específicas (PyMuPDF vs pdfplumber por tarefa, pystray para bandeja, `pywin32`/`ctypes`
  para DPAPI, gerador de PDF), desde que gratuitas e empacotáveis.
- Fator e limiar exatos da escolha memória/arquivo do SQLite (ponto de partida do briefing: < 25% da RAM livre).
- Intervalos exatos de sinal de vida e de consulta de progresso.
- Layout das páginas (funcional até o passe de CSS).
