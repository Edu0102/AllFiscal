# Toolbox Fiscal — Fase 1 (Esqueleto) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Um `.exe` instalável que sobe a Toolbox em `127.0.0.1`, abre o navegador, fica na bandeja, mostra a página inicial (Fiscal/Utilitários, ferramentas futuras em cinza) e a tela de Configurações (pastas + lista de clientes cifrada), sobre um núcleo testado.

**Architecture:** Pacote `toolbox/` com `core/` (funções puras e serviços), `web/` (app FastAPI, segurança, rotas, templates Jinja, estáticos) e `app.py` (lançador: instância única, porta, token, bandeja, vigia de ociosidade). Front-end HTML/CSS/JS puro, sem build e sem CDN.

**Tech Stack:** Python 3.13, FastAPI + uvicorn + Jinja2, psutil, pystray + Pillow, ctypes (DPAPI, sem pywin32), pytest + httpx, PyInstaller (onedir), Inno Setup 6 (já instalado em `%LOCALAPPDATA%\Programs\Inno Setup 6`), Tesseract OCR (Apache-2.0) empacotado.

**Spec:** `docs/superpowers/specs/2026-12-17-toolbox-fiscal-design.md` + briefing `PROMPT_toolbox.md`.

## Global Constraints

- Servidor escuta **somente em `127.0.0.1`**, nunca `0.0.0.0`.
- Nenhuma chamada de rede: sem CDN, telemetria ou checagem de atualização; CSS/JS/fontes empacotados.
- Interface, mensagens e erros ao usuário em **português do Brasil**.
- **Logs sem dados sensíveis:** nada de CNPJ, CPF, nome de cliente, chave de NF-e, valores ou caminhos de pastas de cliente em log ou em mensagem de erro técnica.
- Únicos arquivos com dados de cliente no disco: exportações do usuário e a lista de clientes **cifrada com DPAPI**.
- Testes e exemplos só com dados fictícios: "EMPRESA EXEMPLO 01 LTDA", CNPJ válido fictício `11222333000181`, CNPJ alfanumérico `12ABC34501DE35`.
- Custo zero: só bibliotecas gratuitas e empacotáveis.
- Pasta de dados do app: `%LOCALAPPDATA%\ToolboxFiscal` (config, lock, lista cifrada, logs); temporários em `%LOCALAPPDATA%\ToolboxFiscal\temp`, apagada ao iniciar.
- CSS funcional e limpo; acabamento visual fica para o passe de CSS (fase 9).
- **CNPJ alfanumérico** (IN RFB 2.229/2024, vigente desde jul/2026): os 12 primeiros caracteres podem ser `A–Z0–9`, os 2 dígitos verificadores são numéricos; valor de cada caractere = `ord(c) - 48`, mesmos pesos do CNPJ numérico. Todo o core aceita os dois formatos.

## Review Focus

1. Lista de clientes colada com CNPJ formatado (`11.222.333/0001-81`), sem zeros à esquerda (`1222333000181` vindo do Sheets como número), alfanumérico em minúsculas, linha de cabeçalho e linhas em branco → tudo reconhecido ou ignorado sem quebrar; CNPJ com DV errado é aceito mas marcado `valido=False`. (Task 3)
2. Requisição vinda de outro site (Host diferente, sem cookie) tentando chamar a API → 403, sem efeito. (Task 6)
3. Navegador de pastas recebendo caminho inexistente, sem permissão ou UNC `\\servidor\pasta` inacessível → mensagem em português, sem stack trace e sem o caminho no log. (Task 7)
4. Programa aberto duas vezes → a segunda só abre o navegador na instância existente; lock deixado por um processo que travou (PID morto) → é ignorado e substituído. (Task 9)
5. Mensagem de log contendo CNPJ, CPF, chave de 44 dígitos ou valor `R$ 1.234,56` por engano → mascarada pelo filtro. (Task 4)

---

## File Structure

```
pyproject.toml
toolbox/
  __init__.py            # __version__ = "0.1.0"
  __main__.py            # from toolbox.app import main; main()
  app.py                 # lançador (Task 9)
  core/
    __init__.py
    documentos.py        # CPF/CNPJ (Task 1)
    nomes.py             # normalização (Task 1)
    config.py            # caminhos + Config (Task 2)
    dpapi.py             # proteger/desproteger (Task 3)
    clientes.py          # parse/guardar lista (Task 3)
    log.py               # logger + filtro (Task 4)
    tarefas.py           # progresso/cancelamento (Task 5)
    banco_temp.py        # SQLite temporário (Task 5)
    ocr.py               # localizar tesseract (Task 10)
  web/
    __init__.py
    servidor.py          # criar_app(), segurança, vivo, saúde (Task 6)
    rotas_api.py         # config, clientes, pastas, tarefas (Task 7)
    registro.py          # catálogo de ferramentas (Task 8)
    paginas.py           # rotas HTML (Task 8)
    templates/base.html, inicio.html, configuracoes.html, acesso_negado.html
    static/css/base.css, static/js/comum.js
tests/
  test_documentos.py test_nomes.py test_config.py test_clientes.py test_log.py
  test_tarefas.py test_banco_temp.py test_servidor.py test_rotas_api.py
  test_paginas.py test_app.py test_ocr.py
instalador/
  toolbox.spec  setup.iss  build.ps1  README.md
  tesseract/            # gitignored, preenchido manualmente (Task 10)
```

---

### Task 1: Projeto + documentos (CPF/CNPJ) + nomes

**Files:**
- Create: `pyproject.toml`, `toolbox/__init__.py`, `toolbox/core/__init__.py`, `toolbox/core/documentos.py`, `toolbox/core/nomes.py`
- Test: `tests/test_documentos.py`, `tests/test_nomes.py`

**Interfaces:**
- Produces:
  - `limpar(valor: str) -> str` — mantém só `0-9A-Z` (maiúsculas), descarta pontuação/espaços.
  - `validar_cpf(valor: str) -> bool`
  - `validar_cnpj(valor: str) -> bool` — numérico e alfanumérico.
  - `formatar_cpf(valor: str) -> str` → `000.000.000-00`; `formatar_cnpj(valor: str) -> str` → `XX.XXX.XXX/XXXX-XX`. Se o tamanho após `limpar` não bater, devolve a entrada sem mudar.
  - `normalizar_cnpj(valor: str | int | float) -> str` — `limpar`; float inteiro vira int; se só dígitos e tamanho 12–13, `zfill(14)`.
  - `nomes.normalizar(nome: str) -> str` — sem acento, maiúsculas, espaços colapsados, `strip`.
  - `nomes.chave(nome: str) -> str` — sem acento, minúsculas, só `[a-z0-9]` (comparação tolerante, como `norm()` do organizador).

- [ ] **Step 1: Criar `pyproject.toml`** com `name="toolbox-fiscal"`, `requires-python=">=3.12"`, dependências `fastapi`, `uvicorn`, `jinja2`, `psutil`, `pystray`, `pillow`; extra `dev`: `pytest`, `httpx`, `pyinstaller`; `[tool.setuptools.packages.find] include=["toolbox*"]`; `package-data` para `web/templates/*`, `web/static/**/*`; `[tool.pytest.ini_options] testpaths=["tests"]`. Rodar `python -m venv .venv` e `.venv\Scripts\pip install -e .[dev]`. Esperado: instalação sem erro.

- [ ] **Step 2: Escrever testes que falham**

```python
# tests/test_documentos.py
from toolbox.core import documentos as d

def test_cnpj_numerico_valido():
    assert d.validar_cnpj("11.222.333/0001-81")
    assert not d.validar_cnpj("11.222.333/0001-82")

def test_cnpj_alfanumerico():
    assert d.validar_cnpj("12.ABC.345/01DE-35")
    assert d.validar_cnpj("12abc34501de35")          # minúsculas aceitas
    assert not d.validar_cnpj("12ABC34501DE36")

def test_cnpj_repetido_e_tamanho_invalidos():
    assert not d.validar_cnpj("00000000000000")
    assert not d.validar_cnpj("1122233300018")

def test_cpf():
    assert d.validar_cpf("529.982.247-25")
    assert not d.validar_cpf("529.982.247-24")
    assert not d.validar_cpf("111.111.111-11")

def test_formatar():
    assert d.formatar_cnpj("11222333000181") == "11.222.333/0001-81"
    assert d.formatar_cnpj("12ABC34501DE35") == "12.ABC.345/01DE-35"
    assert d.formatar_cpf("52998224725") == "529.982.247-25"
    assert d.formatar_cnpj("123") == "123"

def test_normalizar_cnpj_zeros_perdidos():
    assert d.normalizar_cnpj(1222333000181.0) == "01222333000181"
    assert d.normalizar_cnpj("1222333000181") == "01222333000181"
    assert d.normalizar_cnpj("12.abc.345/01de-35") == "12ABC34501DE35"
```

```python
# tests/test_nomes.py
from toolbox.core import nomes

def test_normalizar():
    assert nomes.normalizar("  Empresa   Exemplo Ação ") == "EMPRESA EXEMPLO ACAO"

def test_chave():
    assert nomes.chave("Notas Fiscais - Fechamentos") == "notasfiscaisfechamentos"
    assert nomes.chave("DECLARAÇÕES") == nomes.chave("Declaracoes")
```

- [ ] **Step 3:** `.venv\Scripts\pytest tests/test_documentos.py tests/test_nomes.py -v` → FAIL (módulo não existe).
- [ ] **Step 4: Implementar** `documentos.py` e `nomes.py` com as assinaturas acima (DV do CNPJ: pesos `5,4,3,2,9,8,7,6,5,4,3,2` e `6`+esses; resto < 2 → 0; valor do caractere `ord(c)-48`). `unicodedata.normalize("NFD")` para tirar acento.
- [ ] **Step 5:** rodar os testes → PASS.
- [ ] **Step 6: Commit** `git add pyproject.toml toolbox tests && git commit -m "core: documentos CPF/CNPJ (incl. alfanumérico) e nomes"`

---

### Task 2: Configuração e pastas do app

**Files:**
- Create: `toolbox/core/config.py`
- Test: `tests/test_config.py`

**Interfaces:**
- Produces:
  - `pasta_dados() -> Path` — `Path(os.environ["TOOLBOX_DADOS"])` se definido (usado nos testes), senão `%LOCALAPPDATA%\ToolboxFiscal`; cria se não existir.
  - `pasta_temp() -> Path` — `pasta_dados()/"temp"`, criada se preciso.
  - `limpar_temp() -> None` — apaga a pasta temp inteira (`shutil.rmtree(..., ignore_errors=True)`) e recria vazia.
  - `@dataclass Config: raiz_clientes: str = ""; central_arquivos: str = ""`
  - `carregar() -> Config` (arquivo ausente ou JSON inválido → `Config()` padrão; chaves desconhecidas ignoradas); `salvar(cfg: Config) -> None` em `pasta_dados()/"config.json"` (UTF-8, escrita atômica: grava `.tmp` e `os.replace`).

- [ ] **Step 1: Testes** (usar fixture `dados(tmp_path, monkeypatch)` que seta `TOOLBOX_DADOS`; colocar a fixture em `tests/conftest.py` para todos os testes):

```python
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
```

- [ ] **Step 2:** rodar → FAIL. **Step 3:** implementar. **Step 4:** rodar → PASS.
- [ ] **Step 5: Commit** `git commit -m "core: configuração por usuário e pasta temporária"`

---

### Task 3: DPAPI + lista de clientes

**Files:**
- Create: `toolbox/core/dpapi.py`, `toolbox/core/clientes.py`
- Test: `tests/test_clientes.py`

**Interfaces:**
- Consumes: `documentos.normalizar_cnpj`, `documentos.validar_cnpj`, `config.pasta_dados`.
- Produces:
  - `dpapi.proteger(dados: bytes) -> bytes`, `dpapi.desproteger(dados: bytes) -> bytes` — `ctypes.windll.crypt32.CryptProtectData`/`CryptUnprotectData` com `DATA_BLOB`, liberar com `kernel32.LocalFree`; falha → `OSError`.
  - `@dataclass(frozen=True) Cliente: cnpj: str; nome: str; valido: bool`
  - `clientes.interpretar(texto: str) -> list[Cliente]` — separa linhas; cada linha por TAB, senão `;`, senão `,`; o CNPJ é a primeira célula cujo `normalizar_cnpj` tem 14 caracteres e não é só letras; o nome é a primeira outra célula não vazia (vazio se não houver); linha sem CNPJ é ignorada (cobre cabeçalho e linhas em branco); CNPJ repetido mantém a primeira ocorrência; `nome` passa por `nomes.normalizar`.
  - `clientes.salvar(lista: list[Cliente]) -> None` — JSON → `dpapi.proteger` → `pasta_dados()/"clientes.bin"`.
  - `clientes.carregar() -> list[Cliente]` — ausente → `[]`; falha ao decifrar (ex.: arquivo de outro usuário) → `[]` e o arquivo é apagado.
  - `clientes.apagar() -> None`.

- [ ] **Step 1: Testes**

```python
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
```

- [ ] **Step 2:** rodar → FAIL. **Step 3:** implementar. **Step 4:** rodar → PASS.
- [ ] **Step 5: Commit** `git commit -m "core: lista de clientes colada, cifrada com DPAPI"`

---

### Task 4: Log sem dados sensíveis

**Files:**
- Create: `toolbox/core/log.py`
- Test: `tests/test_log.py`

**Interfaces:**
- Consumes: `config.pasta_dados`.
- Produces:
  - `mascarar(texto: str) -> str` — substitui por `[oculto]`: sequências de 11+ caracteres `[0-9A-Za-z]` contendo ao menos 8 dígitos (CPF, CNPJ, chave), CPF/CNPJ formatados (`\d{3}\.\d{3}\.\d{3}-\d{2}`, `[0-9A-Z]{2}\.[0-9A-Z]{3}\.[0-9A-Z]{3}/[0-9A-Z]{4}-\d{2}`) e valores `R\$\s*[\d.]+,\d{2}`.
  - `configurar() -> logging.Logger` — logger `"toolbox"`, `RotatingFileHandler` em `pasta_dados()/"logs"/"toolbox.log"` (1 MB × 3), com um `logging.Filter` que aplica `mascarar` à mensagem já formatada (`record.msg = mascarar(record.getMessage()); record.args = None`) e também ao texto de exceção. Idempotente (não duplica handlers).
- Regra de uso para todas as fases: logar só eventos e contagens com texto fixo (`log.info("importação concluída: %d arquivos", n)`); o filtro é rede de segurança.

- [ ] **Step 1: Testes**

```python
def test_mascarar():
    assert "11222333000181" not in log.mascarar("cnpj 11222333000181 lido")
    assert "11.222.333/0001-81" not in log.mascarar("x 11.222.333/0001-81")
    assert "12.ABC.345/01DE-35" not in log.mascarar("x 12.ABC.345/01DE-35")
    assert "529.982.247-25" not in log.mascarar("cpf 529.982.247-25")
    assert "1234,56" not in log.mascarar("total R$ 1.234,56")
    chave = "3" * 44
    assert chave not in log.mascarar(f"nota {chave}")
    assert log.mascarar("processados 120 de 300") == "processados 120 de 300"

def test_filtro_no_arquivo(dados):
    lg = log.configurar()
    lg.warning("falhou em %s", "11222333000181")
    for h in lg.handlers: h.flush()
    assert "11222333000181" not in (dados / "logs" / "toolbox.log").read_text(encoding="utf-8")
```

- [ ] **Step 2:** FAIL. **Step 3:** implementar. **Step 4:** PASS.
- [ ] **Step 5: Commit** `git commit -m "core: log com máscara de dados sensíveis"`

---

### Task 5: Tarefas com progresso + banco temporário

**Files:**
- Create: `toolbox/core/tarefas.py`, `toolbox/core/banco_temp.py`
- Test: `tests/test_tarefas.py`, `tests/test_banco_temp.py`

**Interfaces:**
- Consumes: `config.pasta_temp`, `log`.
- Produces (`tarefas.py`):
  - `class Cancelada(Exception)`
  - `class Tarefa`: atributos `id: str`, `total: int`, `feito: int`, `status: Literal["rodando","concluida","cancelada","erro"]`, `mensagem: str`, `resultado: Any`; métodos `avancar(n: int = 1, mensagem: str = "") -> None` (levanta `Cancelada` se cancelamento pedido), `checar() -> None` (idem, sem avançar), `cancelar() -> None`, `estado() -> dict` com chaves `id,total,feito,status,mensagem,segundos_restantes` (`segundos_restantes` = `None` até `feito>0`, depois média por item × restantes, inteiro).
  - `iniciar(funcao: Callable[[Tarefa], Any], total: int) -> Tarefa` — roda em `threading.Thread(daemon=True)`; retorno vira `resultado` + status `concluida`; `Cancelada` → `cancelada`; outra exceção → `erro`, `mensagem="Ocorreu um erro inesperado. Veja o log."`, e `log.exception` com texto fixo.
  - `obter(id: str) -> Tarefa | None`; `alguma_rodando() -> bool`; `cancelar_todas() -> None`.
- Produces (`banco_temp.py`):
  - `escolher_modo(bytes_estimados: int, ram_livre: int, fator: int = 3, limite: float = 0.25) -> Literal["memoria","arquivo"]` — `"memoria"` se `bytes_estimados * fator < ram_livre * limite`.
  - `abrir(bytes_estimados: int) -> sqlite3.Connection` — descarta o banco anterior; consulta `psutil.virtual_memory().available`; `:memory:` ou arquivo `pasta_temp()/f"{uuid4().hex}.db"`; `check_same_thread=False`. O modo nunca vai para a interface nem para o log.
  - `descartar() -> None` — fecha a conexão atual e, se for arquivo, apaga o `.db` e os `-journal`/`-wal`.
  - `atual() -> sqlite3.Connection | None`.

- [ ] **Step 1: Testes**

```python
# tests/test_tarefas.py
import time
def esperar(t):
    for _ in range(100):
        if t.status != "rodando": return
        time.sleep(0.02)

def test_conclui_com_progresso():
    t = tarefas.iniciar(lambda t: [t.avancar() for _ in range(3)] and "ok", total=3)
    esperar(t)
    assert t.status == "concluida" and t.feito == 3 and t.resultado == "ok"

def test_cancelar():
    def lenta(t):
        while True:
            time.sleep(0.01); t.avancar()
    t = tarefas.iniciar(lenta, total=10**6)
    t.cancelar(); esperar(t)
    assert t.status == "cancelada"

def test_erro_nao_vaza_detalhe():
    def quebra(t): raise ValueError("11222333000181")
    t = tarefas.iniciar(quebra, total=1); esperar(t)
    assert t.status == "erro" and "11222333000181" not in t.mensagem
```

```python
# tests/test_banco_temp.py
def test_escolher_modo():
    assert banco_temp.escolher_modo(100, 10_000) == "memoria"
    assert banco_temp.escolher_modo(1_000, 10_000) == "arquivo"

def test_arquivo_e_descartado(dados, monkeypatch):
    monkeypatch.setattr(banco_temp, "escolher_modo", lambda *a, **k: "arquivo")
    con = banco_temp.abrir(1)
    con.execute("create table t(x)")
    assert any(config.pasta_temp().glob("*.db"))
    banco_temp.descartar()
    assert not any(config.pasta_temp().iterdir())
    assert banco_temp.atual() is None

def test_abrir_descarta_anterior(dados, monkeypatch):
    monkeypatch.setattr(banco_temp, "escolher_modo", lambda *a, **k: "arquivo")
    banco_temp.abrir(1); banco_temp.abrir(1)
    assert len(list(config.pasta_temp().glob("*.db"))) == 1
```

- [ ] **Step 2:** FAIL. **Step 3:** implementar. **Step 4:** PASS.
- [ ] **Step 5: Commit** `git commit -m "core: tarefas com progresso/cancelamento e banco temporário"`

---

### Task 6: Servidor FastAPI com segurança local

**Files:**
- Create: `toolbox/web/__init__.py`, `toolbox/web/servidor.py`, `toolbox/web/templates/acesso_negado.html`
- Test: `tests/test_servidor.py`

**Interfaces:**
- Consumes: `log`.
- Produces:
  - `COOKIE = "toolbox_sessao"`
  - `criar_app(token: str, porta: int) -> FastAPI` — inclui os routers de `rotas_api` e `paginas` (Tasks 7–8; nesta task, só os definidos aqui) e monta `/static`.
  - Middleware (ordem): (1) `Host` precisa ser `127.0.0.1:{porta}` ou `localhost:{porta}`, senão 403 texto "Acesso negado."; (2) `GET /saude` livre → `{"ok": true}`; (3) se a query tem `t == token`: resposta 303 para o mesmo caminho sem `t`, com `Set-Cookie` `toolbox_sessao=<token>; HttpOnly; SameSite=Strict; Path=/; Max-Age=31536000`; (4) sem cookie válido (`secrets.compare_digest`): `/api/*` → 403 JSON `{"erro": "Sessão inválida."}`, páginas → 403 com `acesso_negado.html` ("Abra a Toolbox pelo atalho ou pelo ícone perto do relógio.").
  - `POST /api/vivo` → 204; grava `app.state.ultimo_sinal = time.monotonic()`.
  - `app.state.ultimo_sinal: float` (inicializado na criação).

- [ ] **Step 1: Testes** (`TestClient(app, base_url="http://127.0.0.1:8765")`):

```python
TOKEN = "tok"
def cliente(): return TestClient(criar_app(TOKEN, 8765), base_url="http://127.0.0.1:8765")

def test_saude_livre():
    assert cliente().get("/saude").json() == {"ok": True}

def test_host_estranho_bloqueado():
    c = cliente()
    assert c.get("/saude", headers={"host": "evil.com:8765"}).status_code == 403

def test_api_sem_cookie_bloqueada():
    assert cliente().post("/api/vivo").status_code == 403

def test_token_vira_cookie_e_libera():
    c = cliente()
    r = c.get("/?t=tok", follow_redirects=False)
    assert r.status_code == 303 and "t=" not in r.headers["location"]
    assert "httponly" in r.headers["set-cookie"].lower()
    assert "samesite=strict" in r.headers["set-cookie"].lower()
    assert c.post("/api/vivo").status_code == 204

def test_token_errado():
    c = cliente()
    c.get("/?t=outro", follow_redirects=False)
    assert c.post("/api/vivo").status_code == 403
```

- [ ] **Step 2:** FAIL. **Step 3:** implementar. **Step 4:** PASS.
- [ ] **Step 5: Commit** `git commit -m "web: servidor local com host fixo, token de sessão e sinal de vida"`

---

### Task 7: API de configurações, clientes, pastas e tarefas

**Files:**
- Create: `toolbox/web/rotas_api.py`
- Modify: `toolbox/web/servidor.py` (incluir router)
- Test: `tests/test_rotas_api.py` (fixture `cli` já autenticada via `/?t=`)

**Interfaces:**
- Consumes: `config`, `clientes`, `tarefas`, `documentos.formatar_cnpj`.
- Produces (todas sob `/api`, corpo/retorno JSON, modelos Pydantic):
  - `GET /config` → `Config` como dict; `PUT /config` corpo `{raiz_clientes, central_arquivos}` → salva, devolve o salvo.
  - `GET /clientes` → `{"total": int, "invalidos": int, "clientes": [{"cnpj": formatado, "nome", "valido"}]}`; `POST /clientes` corpo `{"texto": str}` (máx. 2 MB) → interpreta, salva, devolve o mesmo formato; `DELETE /clientes` → 204.
  - `GET /pastas?caminho=<str>&arquivos=<bool>&ext=<str csv>` → `{"caminho": str, "pai": str|None, "itens": [{"nome","caminho","tipo": "pasta"|"arquivo"}]}`; `caminho` vazio → unidades existentes (`C:\` …) + `raiz_clientes`/`central_arquivos` configurados, se houver; pastas antes de arquivos, ordem alfabética sem acento; arquivos só se `arquivos=true`, filtrados por `ext`; ocultos/`desktop.ini`/`thumbs.db` fora. Erros: inexistente → 404 `{"erro": "Pasta não encontrada."}`; `PermissionError` → 403 `{"erro": "Sem permissão para abrir esta pasta."}`; `OSError` (rede fora) → 503 `{"erro": "Não foi possível acessar esta pasta. Verifique a rede."}`. O caminho nunca vai para o log.
  - `GET /tarefas/{id}` → `Tarefa.estado()` ou 404; `POST /tarefas/{id}/cancelar` → 204.

- [ ] **Step 1: Testes**

```python
def test_config_ida_e_volta(cli, dados):
    r = cli.put("/api/config", json={"raiz_clientes": r"\\servidor\fiscal", "central_arquivos": ""})
    assert r.json()["raiz_clientes"] == r"\\servidor\fiscal"
    assert cli.get("/api/config").json()["raiz_clientes"] == r"\\servidor\fiscal"

def test_clientes(cli, dados):
    r = cli.post("/api/clientes", json={"texto": "Empresa Exemplo 01\t11222333000181"})
    assert r.json()["clientes"][0]["cnpj"] == "11.222.333/0001-81"
    assert cli.delete("/api/clientes").status_code == 204
    assert cli.get("/api/clientes").json()["total"] == 0

def test_pastas_lista_e_filtra(cli, tmp_path):
    (tmp_path / "b").mkdir(); (tmp_path / "a.pdf").write_bytes(b""); (tmp_path / "c.txt").write_bytes(b"")
    r = cli.get("/api/pastas", params={"caminho": str(tmp_path), "arquivos": True, "ext": "pdf"}).json()
    assert [i["nome"] for i in r["itens"]] == ["b", "a.pdf"]

def test_pasta_inexistente(cli, tmp_path):
    r = cli.get("/api/pastas", params={"caminho": str(tmp_path / "nao")})
    assert r.status_code == 404 and r.json()["erro"] == "Pasta não encontrada."

def test_raiz_lista_unidades(cli):
    assert any(i["caminho"].startswith("C:") for i in cli.get("/api/pastas").json()["itens"])

def test_tarefa_inexistente(cli):
    assert cli.get("/api/tarefas/xyz").status_code == 404
```

- [ ] **Step 2:** FAIL. **Step 3:** implementar. **Step 4:** PASS.
- [ ] **Step 5: Commit** `git commit -m "web: API de configurações, clientes, navegador de pastas e tarefas"`

---

### Task 8: Páginas — início e configurações

**Files:**
- Create: `toolbox/web/registro.py`, `toolbox/web/paginas.py`, `toolbox/web/templates/base.html`, `inicio.html`, `configuracoes.html`, `toolbox/web/static/css/base.css`, `toolbox/web/static/js/comum.js`
- Modify: `toolbox/web/servidor.py` (incluir router de páginas)
- Test: `tests/test_paginas.py`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) Ferramenta: id: str; nome: str; categoria: Literal["Fiscal","Utilitários"]; descricao: str; status: Literal["ativa","em_desenvolvimento"]`
  - `FERRAMENTAS: list[Ferramenta]` — nesta fase **todas** `em_desenvolvimento` (cada fase futura vira as suas para `ativa`). Itens: Calculadora do Simples Nacional; Organizador de empresa; Criar pasta de cliente novo; Importação de XML e relatórios; Renomear DANFE pela chave; Conferir chaves × pasta; Buscar produtos em XML; Planilha de INSS (um cliente); Checklist NF-e/NFS-e; Criar pastas de todos os clientes; Distribuir PGDAS e Situação Fiscal; Identificar clientes em PDFs; Planilha de INSS (todas as empresas) — categoria Fiscal. Validador CPF/CNPJ; Extrato PDF → Excel; Cronômetro; Contador de cliques e teclas — Utilitários. URL de cada uma: `/ferramentas/{id}`.
  - `GET /` → `inicio.html`: duas seções (Fiscal, Utilitários) com cartões; `em_desenvolvimento` = cartão cinza, sem link, selo "em desenvolvimento".
  - `GET /configuracoes` → formulário: Raiz dos clientes, Central de Arquivos (campo de texto + botão "Procurar…" que abre o navegador de pastas); área "Lista de clientes": `<textarea>` "Cole aqui as linhas copiadas da planilha (nome e CNPJ)", botões Salvar lista / Apagar lista, resumo "N clientes, M com CNPJ inválido" e tabela.
  - `comum.js` exporta no `window.Toolbox`: `api(caminho, {method, corpo}) -> Promise<any>` (lança `Error` com `erro` do JSON), `escolherPasta(inputEl, {arquivos=false, ext=""})` (modal que navega via `/api/pastas`, botão "Usar esta pasta"), e inicia o sinal de vida: `POST /api/vivo` a cada 10 s.
  - `base.html`: cabeçalho "Toolbox Fiscal" com links Início / Configurações, `<main>`, CSS/JS só de `/static`.

- [ ] **Step 1: Testes**

```python
def test_inicio_tem_categorias_e_cinzas(cli):
    html = cli.get("/").text
    assert "Fiscal" in html and "Utilitários" in html
    assert html.count("em desenvolvimento") == len(registro.FERRAMENTAS)

def test_configuracoes(cli):
    html = cli.get("/configuracoes").text
    assert "Raiz dos clientes" in html and "Cole aqui" in html

def test_sem_recurso_externo(cli):
    for url in ("/", "/configuracoes"):
        assert "http://" not in cli.get(url).text and "https://" not in cli.get(url).text

def test_estaticos(cli):
    assert cli.get("/static/js/comum.js").status_code == 200
```

- [ ] **Step 2:** FAIL. **Step 3:** implementar (Jinja2Templates; CSS funcional: grade de cartões, cartão cinza `opacity:.5; cursor:not-allowed`). **Step 4:** PASS.
- [ ] **Step 5: Verificação manual:** `.venv\Scripts\python -c "import uvicorn; from toolbox.web.servidor import criar_app; uvicorn.run(criar_app('t',8765), host='127.0.0.1', port=8765)"` e abrir `http://127.0.0.1:8765/?t=t`. Esperado: início com cartões cinza; Configurações salva pastas (escolhidas pelo "Procurar…") e lista colada sobrevive a recarregar a página.
- [ ] **Step 6: Commit** `git commit -m "web: página inicial por categoria e configurações"`

---

### Task 9: Lançador — instância única, porta, bandeja, vigia

**Files:**
- Create: `toolbox/app.py`, `toolbox/__main__.py`
- Test: `tests/test_app.py`

**Interfaces:**
- Consumes: `criar_app`, `config`, `clientes`, `banco_temp`, `tarefas`, `log`.
- Produces:
  - `PORTA_PADRAO = 8765`; `LIMITE_OCIOSO = 120` (segundos).
  - `escolher_porta(preferida: int = PORTA_PADRAO) -> int` — tenta `bind(("127.0.0.1", preferida))`; ocupada → porta 0 (livre).
  - `obter_token() -> str` — lê `pasta_dados()/"sessao.bin"` (DPAPI); ausente/ilegível → gera `secrets.token_urlsafe(32)`, salva cifrado. Persistente para que o favorito do navegador continue valendo.
  - `ler_lock() -> dict | None` — `pasta_dados()/"instancia.json"` `{"pid","porta"}`; devolve `None` se o PID não está vivo (`psutil.pid_exists`) ou se `GET http://127.0.0.1:{porta}/saude` falha (timeout 1 s, `urllib`, só localhost).
  - `deve_descartar(ultimo_sinal: float, agora: float, tarefa_rodando: bool, limite: int = LIMITE_OCIOSO) -> bool`
  - `main() -> None`: `log.configurar()`; se `ler_lock()` válido → `webbrowser.open(f"http://127.0.0.1:{porta}/?t={token}")` e sai; senão `config.limpar_temp()`, `escolher_porta`, grava lock, sobe uvicorn (`host="127.0.0.1"`, `log_config=None`) em thread, abre navegador, vigia em thread (a cada 15 s: `deve_descartar` → `banco_temp.descartar()`), `pystray.Icon` com menu "Abrir Toolbox" / "Sair". Sair = `tarefas.cancelar_todas()`, `banco_temp.descartar()`, `config.limpar_temp()`, apagar lock, parar uvicorn (`server.should_exit = True`), parar ícone. Ícone: imagem desenhada com Pillow (quadrado com "TF"), sem arquivo externo.

- [ ] **Step 1: Testes**

```python
def test_deve_descartar():
    assert app.deve_descartar(0, 121, False)
    assert not app.deve_descartar(0, 119, False)
    assert not app.deve_descartar(0, 999, True)

def test_escolher_porta_ocupada():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen()
    ocupada = s.getsockname()[1]
    assert app.escolher_porta(ocupada) != ocupada
    s.close()

def test_lock_de_processo_morto_ignorado(dados):
    (dados / "instancia.json").write_text('{"pid": 999999, "porta": 1}')
    assert app.ler_lock() is None

def test_token_persistente(dados):
    assert app.obter_token() == app.obter_token()
    assert app.obter_token().encode() not in (dados / "sessao.bin").read_bytes()
```

- [ ] **Step 2:** FAIL. **Step 3:** implementar. **Step 4:** PASS.
- [ ] **Step 5: Verificação manual:** `.venv\Scripts\python -m toolbox` → navegador abre logado; ícone aparece na bandeja; rodar de novo → só abre outra aba; `netstat -ano | findstr 8765` mostra só `127.0.0.1:8765`; "Sair" encerra o processo e o lock some.
- [ ] **Step 6: Commit** `git commit -m "app: lançador com instância única, bandeja e descarte por ociosidade"`

---

### Task 10: Empacotamento `.exe` + instalador com Tesseract

**Files:**
- Create: `toolbox/core/ocr.py`, `instalador/toolbox.spec`, `instalador/setup.iss`, `instalador/build.ps1`, `instalador/README.md`
- Modify: `.gitignore` (adicionar `instalador/tesseract/`)
- Test: `tests/test_ocr.py`

**Interfaces:**
- Produces: `ocr.caminho_tesseract() -> Path | None` — se `sys.frozen`: `Path(sys.executable).parent / "tesseract" / "tesseract.exe"`; senão `shutil.which("tesseract")` ou `C:\Program Files\Tesseract-OCR\tesseract.exe`; `None` se nada existir. (Fase 5 usa.)

- [ ] **Step 1: Teste** — `monkeypatch` de `sys.frozen=True` e `sys.executable=tmp_path/"Toolbox.exe"` com `tmp_path/"tesseract"/"tesseract.exe"` criado → devolve esse caminho; sem o arquivo → `None` (com `shutil.which` monkeypatched para `None`). FAIL → implementar → PASS.
- [ ] **Step 2: Tesseract (manual, uma vez):** baixar o instalador do Tesseract para Windows (build UB Mannheim, Apache-2.0), instalar em pasta temporária com o idioma Portuguese, copiar o conteúdo para `instalador/tesseract/` (deve conter `tesseract.exe` e `tessdata/por.traineddata`). Documentar a versão no README.
- [ ] **Step 3: `toolbox.spec`** no padrão de `Directory_Visualizer/instalador/organizador.spec`: entrada `toolbox/__main__.py`, `datas` = `collect_data_files("toolbox", includes=["web/templates/*", "web/static/**/*"])`, `hiddenimports` de uvicorn (`collect_submodules("uvicorn")`) e `pystray._win32`, `console=False`, `name="ToolboxFiscal"`, onedir.
- [ ] **Step 4: `setup.iss`** no padrão do Directory_Visualizer (por usuário, `PrivilegesRequired=lowest`, pt-BR, atalho no menu e desktop opcional), `AppName=Toolbox Fiscal`, `AppVersion` = `toolbox.__version__`, novo `AppId` GUID; `[Files]` com `dist\ToolboxFiscal\*` → `{app}` e `instalador\tesseract\*` → `{app}\tesseract`; **sem** nenhum download na instalação; desinstalação apaga `{localappdata}\ToolboxFiscal\temp`.
- [ ] **Step 5: `build.ps1`:** rodar `pytest`, depois `pyinstaller instalador\toolbox.spec --noconfirm`, depois `ISCC.exe` (procura em `%LOCALAPPDATA%\Programs\Inno Setup 6` e `Program Files (x86)`), parando no primeiro erro.
- [ ] **Step 6: Verificar:** `.\instalador\build.ps1` → `Output\ToolboxFiscal-Setup.exe`. Instalar, abrir pelo atalho: navegador abre na página inicial, Configurações funciona, `{app}\tesseract\tesseract.exe --list-langs` lista `por`. Desinstalar sem erro.
- [ ] **Step 7: Commit** `git commit -m "instalador: exe onedir + Inno Setup com Tesseract"`

---

## Fim da fase 1

Rodar `.venv\Scripts\pytest -v` e mostrar a saída ao autor, junto com o instalador gerado. Próximo plano: **fase 2 (calculadora do Simples + rodapé legal)**, começando pela conferência da LC 123/2006 e da LC 214/2025 quanto ao RBT12/FS12 a partir de 01/01/2027.
