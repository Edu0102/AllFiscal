# Fase 2 — Calculadora do Simples Nacional + rodapé legal — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ativar a ferramenta "Calculadora do Simples Nacional": receita do mês em várias linhas (anexo + segregação), RBT12/FS12 com a janela certa pela competência, Fator R, alíquota efetiva, DAS e partilha por tributo, com rodapé legal gerado da tabela.

**Architecture:** Tabelas legais num JSON versionado por vigência (`toolbox/dados/simples_nacional.json`). Cálculo puro em `toolbox/core/simples.py` (Decimal, sem I/O além de ler o JSON). Rota `POST /api/simples/calcular` valida e chama o cálculo; página Jinja + JS monta as linhas e mostra o resultado. Rodapé legal é um template incluído, alimentado pelas `fontes` do JSON.

**Tech Stack:** Python 3.13, `decimal`, FastAPI/Pydantic, Jinja2, JS puro (helpers `api`/`el` de `comum.js`), pytest.

**Spec:** `docs/superpowers/specs/2026-12-17-toolbox-fiscal-design.md` (§6 "Tabelas legais", §8 fase 2) e `PROMPT_toolbox.md` §7.1–7.2.

## Global Constraints

- Dinheiro e percentuais sempre em `Decimal` (nunca `float`); entrada da API como string decimal (`"50000.00"`); valores em R$ arredondados com `ROUND_HALF_UP` a 2 casas por tributo; DAS da linha = soma dos tributos incluídos.
- Nada de valores, CNPJ ou nomes em log ou em mensagem de erro técnica. A rota não loga nada do corpo.
- Erro de validação → 422 `{"erro": "Dados inválidos."}` (handler já existe); erro de regra (ex.: RBT12 acima de 4,8 mi) → 422 `{"erro": "<mensagem em português sem valores>"}`.
- Nenhum recurso externo carregado pela página (sem CDN, sem `src=` externo). Links para Planalto só como `<a href="https://..." target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">` (abrem só ao clicar).
- Aviso fixo do rodapé, texto exato: `Ferramenta de apoio; confira a norma vigente antes de aplicar a um caso concreto.`
- Dados de teste fictícios apenas. Nenhum dado de cliente em disco.
- Sem dependências novas.
- Git sempre como `git -C <repo>`.

## Review Focus

1. Competência na virada 12/2026 → 01/2027: a janela do RBT12/FS12 muda (12/2026 usa 12/2025–11/2026; 01/2027 usa 12/2025–11/2026; 02/2027 usa 01/2026–12/2026). Teste na Task 1.
2. RBT12 exatamente no limite de faixa (180.000,00 é faixa 1; 180.000,01 é faixa 2) e acima de 4.800.000,00 (erro). Testes na Task 1/2.
3. ISS acima de 5% na 5ª faixa (Anexos III e IV) com centavo de diferença indo ao maior tributo. Teste na Task 2.
4. Fator R exatamente 28% → Anexo III; abaixo → V; folha zero → V. Teste na Task 2.
5. Corpo malicioso/estranho na API (receita negativa, anexo inválido, 500 linhas, texto no lugar de número) → 422 sem eco. Teste na Task 3.

---

### Task 1: Tabelas legais (JSON) e janela do RBT12

**Files:**
- Create: `toolbox/dados/simples_nacional.json`
- Create: `toolbox/core/simples.py` (só a parte de tabelas/janela nesta task)
- Modify: `pyproject.toml` (`package-data`: adicionar `"dados/*.json"`), `instalador/toolbox.spec` (`includes`: adicionar `"dados/*.json"`)
- Test: `tests/test_simples.py`

**Interfaces:**
- Produces:
  - `carregar_tabela() -> dict` (lê o JSON uma vez, cache em módulo)
  - `vigente(competencia: date) -> dict` — o bloco de `anexos` cuja vigência cobre a competência; `ValueError("Competência fora das tabelas disponíveis.")` se nenhum.
  - `janela_rbt12(competencia: date) -> tuple[date, date]` — primeiro e último mês (dia 1) da janela.
  - `faixa(anexo: dict, rbt12: Decimal) -> int` (1–6); `ValueError("Receita acima do limite do Simples Nacional.")` acima de 4.800.000,00.

**Formato do JSON** (valores exatos abaixo; percentuais como string, `null` = tributo fora do DAS na faixa):

```json
{
  "data_conferencia": "2026-12-18",
  "fontes": [
    {"rotulo": "LC 123/2006, art. 18, §§ 1º, 1º-A, 1º-B, 5º-J, 5º-K, 5º-M e 24; Anexos I a V (red. LC 155/2016)", "url": "https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm"},
    {"rotulo": "LC 214/2025, arts. 517 e 544, III (RBT12/FS12 a partir de 01/01/2027)", "url": "https://www.planalto.gov.br/ccivil_03/leis/lcp/lcp214.htm"}
  ],
  "janelas": [
    {"inicio": "2018-01-01", "fim": "2026-12-31", "regra": "12_anteriores"},
    {"inicio": "2027-01-01", "fim": null, "regra": "12_antes_do_anterior"}
  ],
  "tabelas": [
    {"inicio": "2018-01-01", "fim": null, "anexos": {
      "I": {"tributos": ["IRPJ","CSLL","COFINS","PIS","CPP","ICMS"], "faixas": [...]},
      ...
    }}
  ]
}
```

Cada faixa: `{"ate": "180000.00", "nominal": "4.00", "deduzir": "0", "partilha": {"IRPJ": "5.50", ...}}`. Anexos III e IV, faixa 5, têm também `"iss_teto": {"acima_de": "14.92537", "federais": {"IRPJ":"6.02","CSLL":"5.26","COFINS":"19.28","PIS":"4.18","CPP":"65.26"}}` (III) e `{"acima_de": "12.5", "federais": {"IRPJ":"31.33","CSLL":"32.00","COFINS":"30.13","PIS":"6.54"}}` (IV).

Limites das faixas (todos os anexos): 180000.00, 360000.00, 720000.00, 1800000.00, 3600000.00, 4800000.00.

| Anexo | nominal/deduzir f1…f6 |
|---|---|
| I | 4,00/0 · 7,30/5940 · 9,50/13860 · 10,70/22500 · 14,30/87300 · 19,00/378000 |
| II | 4,50/0 · 7,80/5940 · 10,00/13860 · 11,20/22500 · 14,70/85500 · 30,00/720000 |
| III | 6,00/0 · 11,20/9360 · 13,50/17640 · 16,00/35640 · 21,00/125640 · 33,00/648000 |
| IV | 4,50/0 · 9,00/8100 · 10,20/12420 · 14,00/39780 · 22,00/183780 · 33,00/828000 |
| V | 15,50/0 · 18,00/4500 · 19,50/9900 · 20,50/17100 · 23,00/62100 · 30,50/540000 |

Partilha (%):
- **I** (IRPJ, CSLL, COFINS, PIS, CPP, ICMS): f1–2 `5.50, 3.50, 12.74, 2.76, 41.50, 34.00`; f3–5 `5.50, 3.50, 12.74, 2.76, 42.00, 33.50`; f6 `13.50, 10.00, 28.27, 6.13, 42.10, null`.
- **II** (IRPJ, CSLL, COFINS, PIS, CPP, IPI, ICMS): f1–5 `5.50, 3.50, 11.51, 2.49, 37.50, 7.50, 32.00`; f6 `8.50, 7.50, 20.96, 4.54, 23.50, 35.00, null`.
- **III** (IRPJ, CSLL, COFINS, PIS, CPP, ISS): f1 `4.00, 3.50, 12.82, 2.78, 43.40, 33.50`; f2 `4.00, 3.50, 14.05, 3.05, 43.40, 32.00`; f3–4 `4.00, 3.50, 13.64, 2.96, 43.40, 32.50`; f5 `4.00, 3.50, 12.82, 2.78, 43.40, 33.50`; f6 `35.00, 15.00, 16.03, 3.47, 30.50, null`.
- **IV** (IRPJ, CSLL, COFINS, PIS, ISS): f1 `18.80, 15.20, 17.67, 3.83, 44.50`; f2 `19.80, 15.20, 20.55, 4.45, 40.00`; f3 `20.80, 15.20, 19.73, 4.27, 40.00`; f4 `17.80, 19.20, 18.90, 4.10, 40.00`; f5 `18.80, 19.20, 18.08, 3.92, 40.00`; f6 `53.50, 21.50, 20.55, 4.45, null`.
- **V** (IRPJ, CSLL, COFINS, PIS, CPP, ISS): f1 `25.00, 15.00, 14.10, 3.05, 28.85, 14.00`; f2 `23.00, 15.00, 14.10, 3.05, 27.85, 17.00`; f3 `24.00, 15.00, 14.92, 3.23, 23.85, 19.00`; f4 `21.00, 15.00, 15.74, 3.41, 23.85, 21.00`; f5 `23.00, 12.50, 14.10, 3.05, 23.85, 23.50`; f6 `35.00, 15.50, 16.44, 3.56, 29.50, null`.

- [ ] **Step 1: Write the failing tests**

```python
from datetime import date
from decimal import Decimal as D
import pytest
from toolbox.core import simples as s

def test_partilha_faixas_1_a_5_soma_100():
    for tab in s.carregar_tabela()["tabelas"]:
        for nome, anx in tab["anexos"].items():
            for f in anx["faixas"][:5]:
                assert sum(D(v) for v in f["partilha"].values()) == D("100"), (nome, f["ate"])

def test_faixa_6_federais_somam_100():
    anx = s.vigente(date(2026, 12, 1))
    for nome in ("I", "II", "III", "IV", "V"):
        p = anx[nome]["faixas"][5]["partilha"]
        assert sum(D(v) for v in p.values() if v is not None) == D("100")

@pytest.mark.parametrize("comp, ini, fim", [
    (date(2026, 12, 1), date(2025, 12, 1), date(2026, 11, 1)),
    (date(2027, 1, 1), date(2025, 12, 1), date(2026, 11, 1)),
    (date(2027, 2, 1), date(2026, 1, 1), date(2026, 12, 1)),
])
def test_janela_rbt12_vira_em_2027(comp, ini, fim):
    assert s.janela_rbt12(comp) == (ini, fim)

def test_faixa_limites():
    anx = s.vigente(date(2026, 12, 1))["I"]
    assert s.faixa(anx, D("180000.00")) == 1
    assert s.faixa(anx, D("180000.01")) == 2
    assert s.faixa(anx, D("4800000.00")) == 6
    with pytest.raises(ValueError):
        s.faixa(anx, D("4800000.01"))

def test_competencia_antes_de_2018_erro():
    with pytest.raises(ValueError):
        s.vigente(date(2017, 12, 1))
```



- [ ] **Step 2:** `.venv\Scripts\pytest tests/test_simples.py -v` → FAIL (módulo não existe).
- [ ] **Step 3:** Criar o JSON com os valores acima e as funções do bloco Interfaces. `vigente` devolve `tabela["anexos"]`; `janela_rbt12` escolhe a regra em `janelas` pela competência (`12_anteriores`: comp−12 … comp−1; `12_antes_do_anterior`: comp−13 … comp−2).
- [ ] **Step 4:** Testes → PASS; suíte inteira → PASS.
- [ ] **Step 5:** Commit `feat(simples): tabelas legais versionadas e janela do RBT12`.

---

### Task 2: Cálculo (faixa, alíquota efetiva, partilha, segregação, Fator R)

**Files:**
- Modify: `toolbox/core/simples.py`
- Test: `tests/test_simples.py`

**Interfaces:**
- Consumes: Task 1.
- Produces:
  - `@dataclass Linha: anexo: str  # "I".."V" ou "III_V"; receita: Decimal; icms_st: bool = False; monofasico: bool = False; iss_retido: bool = False`
  - `@dataclass Tributo: nome: str; valor: Decimal; situacao: str  # "no DAS" | "excluído" | "retido" | "fora do DAS"`
  - `@dataclass LinhaResultado: anexo: str; faixa: int; nominal: Decimal; efetiva: Decimal  # fração, ex. 0.06728; das: Decimal; tributos: list[Tributo]`
  - `@dataclass Resultado: janela: tuple[date, date]; rbt12: Decimal; fator_r: Decimal | None; linhas: list[LinhaResultado]; das_total: Decimal; avisos: list[str]; estimativa: bool`
  - `calcular(competencia: date, rbt12: Decimal, linhas: list[Linha], fs12: Decimal | None = None, meses_atividade: int | None = None) -> Resultado`

**Regras (decisões deste plano):**
- `efetiva = (rbt12 × nominal − deduzir) / rbt12` (faixa 1: `nominal`).
- Início de atividade (`meses_atividade` 0–11, art. 18 § 2º): `0` → RBT12 = soma das receitas das linhas × 12; `n` ≥ 1 → RBT12 = `rbt12` ÷ n × 12. A RBT12 usada aparece em `Resultado.rbt12`. `None` = empresa com 12+ meses; aí `rbt12` ≤ 0 → `ValueError("Informe a receita dos últimos 12 meses.")`.
- `"III_V"`: exige `fs12` (senão `ValueError("Informe a folha dos últimos 12 meses (Fator R).")`); `fator_r = fs12 / rbt12`; ≥ 0,28 → III, senão V.
- Valor de cada tributo = `receita × efetiva × pct/100`, arredondado por tributo.
- ISS acima de 5% (`efetiva × pct_ISS > 5%`): ISS = `receita × 5%`; federais = `receita × (efetiva − 5%) × pct/100` usando `iss_teto.federais` quando a faixa tem, senão redistribui proporcionalmente aos federais da faixa (§ 1º-B, I). Diferença de centavo entre a soma e `round(receita × efetiva, 2)` vai ao tributo de maior percentual (§ 1º-B, II).
- Segregação: `icms_st` → ICMS "excluído" (valor 0); `monofasico` → PIS e COFINS "excluído"; `iss_retido` → ISS "retido" (valor calculado, fora do DAS). Faixa 6: ICMS/ISS com `null` não aparecem e entra o aviso `"Faixa 6: ICMS/ISS recolhidos fora do DAS (sublimite)."`.
- Competência ≥ 01/2027 (decisão do usuário: mostrar estimativa): tudo calculado igual, com a partilha atual; `Resultado.estimativa = True` (senão `False`) e aviso `"Estimativa: a partir de 2027 o DAS inclui CBS/IBS e a partilha depende de regulamentação do CGSN. Confira no PGDAS-D."`. Tabelas futuras entram por atualização do JSON.

- [ ] **Step 1: Write the failing tests** (valores conferidos à mão)

```python
def _l(anexo, receita, **kw):
    return s.Linha(anexo, D(receita), **kw)

def test_anexo_I_faixa_3():
    r = s.calcular(date(2026, 12, 1), D("500000"), [_l("I", "50000")])
    lin = r.linhas[0]
    assert lin.faixa == 3 and lin.efetiva == D("0.06728") and lin.das == D("3364.00")
    v = {t.nome: t.valor for t in lin.tributos}
    assert v == {"IRPJ": D("185.02"), "CSLL": D("117.74"), "COFINS": D("428.57"),
                 "PIS": D("92.85"), "CPP": D("1412.88"), "ICMS": D("1126.94")}

def test_anexo_III_faixa_5_iss_teto_e_centavo():
    r = s.calcular(date(2026, 12, 1), D("3000000"), [_l("III", "100000")])
    v = {t.nome: t.valor for t in r.linhas[0].tributos}
    assert v["ISS"] == D("5000.00")
    assert v == {"IRPJ": D("711.08"), "CSLL": D("621.31"), "COFINS": D("2277.35"),
                 "PIS": D("493.74"), "CPP": D("7708.52"), "ISS": D("5000.00")}
    assert r.das_total == D("16812.00")

def test_segregacoes():
    r = s.calcular(date(2026, 12, 1), D("500000"), [_l("I", "50000", icms_st=True, monofasico=True)])
    t = {x.nome: x for x in r.linhas[0].tributos}
    assert t["ICMS"].situacao == t["PIS"].situacao == t["COFINS"].situacao == "excluído"
    assert r.linhas[0].das == D("3364.00") - D("1126.94") - D("92.85") - D("428.57")

def test_iss_retido_fora_do_das():
    r = s.calcular(date(2026, 12, 1), D("100000"), [_l("III", "10000", iss_retido=True)])
    t = {x.nome: x for x in r.linhas[0].tributos}
    assert t["ISS"].situacao == "retido" and t["ISS"].valor == D("201.00")
    assert r.linhas[0].das == D("399.00")

@pytest.mark.parametrize("fs12, anexo", [("280000", "III"), ("279999.99", "V"), ("0", "V")])
def test_fator_r(fs12, anexo):
    r = s.calcular(date(2026, 12, 1), D("1000000"), [_l("III_V", "1000")], fs12=D(fs12))
    assert r.linhas[0].anexo == anexo

def test_inicio_de_atividade():
    r0 = s.calcular(date(2026, 12, 1), D("0"), [_l("I", "10000")], meses_atividade=0)
    assert r0.rbt12 == D("120000")
    r3 = s.calcular(date(2026, 12, 1), D("30000"), [_l("I", "10000")], meses_atividade=3)
    assert r3.rbt12 == D("120000")

def test_faixa_6_aviso():
    r = s.calcular(date(2026, 12, 1), D("4000000"), [_l("I", "1000")])
    assert "ICMS" not in {t.nome for t in r.linhas[0].tributos} and r.avisos

def test_2027_partilha_estimativa_com_aviso():
    r = s.calcular(date(2027, 1, 1), D("500000"), [_l("I", "50000")])
    assert r.linhas[0].das == D("3364.00") and len(r.linhas[0].tributos) == 6
    assert r.estimativa is True and any("Estimativa" in a for a in r.avisos)
    assert s.calcular(date(2026, 12, 1), D("500000"), [_l("I", "50000")]).estimativa is False

def test_varias_linhas_somam():
    r = s.calcular(date(2026, 12, 1), D("500000"), [_l("I", "50000"), _l("III", "10000")])
    assert r.das_total == sum(l.das for l in r.linhas)

def test_rbt12_zero_sem_inicio_erro():
    with pytest.raises(ValueError):
        s.calcular(date(2026, 12, 1), D("0"), [_l("I", "1000")])
```

(Conferência `test_iss_retido`: RBT12 100.000 → III f1, efetiva 6%, receita 10.000 → 600,00; ISS 33,5% = 201,00; DAS = 399,00.)

- [ ] **Step 2:** Rodar → FAIL.
- [ ] **Step 3:** Implementar `calcular` e as dataclasses com as regras acima.
- [ ] **Step 4:** Testes → PASS; suíte inteira → PASS.
- [ ] **Step 5:** Commit `feat(simples): cálculo do DAS com partilha, segregação e Fator R`.

---

### Task 3: API, página, rodapé legal e ativação da ferramenta

**Files:**
- Create: `toolbox/web/rotas_simples.py`, `toolbox/web/templates/simples.html`, `toolbox/web/templates/_rodape_legal.html`, `toolbox/web/static/js/simples.js`
- Modify: `toolbox/web/servidor.py` (incluir o router), `toolbox/web/paginas.py` (rota `GET /ferramentas/simples-nacional`), `toolbox/web/registro.py` (`simples-nacional` → `status="ativa"`), `toolbox/web/static/css/base.css` (só o mínimo: tabela e rodapé), `tests/test_paginas.py`
- Test: `tests/test_rotas_simples.py`

**Interfaces:**
- Consumes: `simples.calcular`, `simples.janela_rbt12`, `simples.carregar_tabela`.
- Produces:
  - `POST /api/simples/calcular`, corpo: `{"competencia": "2026-12", "rbt12": "500000.00", "fs12": null, "meses_atividade": null, "linhas": [{"anexo": "I", "receita": "50000.00", "icms_st": false, "monofasico": false, "iss_retido": false}]}`. Pydantic: `competencia` regex `^\d{4}-(0[1-9]|1[0-2])$`; valores `Decimal` `ge=0`, `max_digits=15`, `decimal_places=2`; `anexo` `Literal["I","II","III","IV","V","III_V"]`; `linhas` 1–20; `meses_atividade` 0–11 ou null. `ValueError` do cálculo → 422 `{"erro": str(e)}` (mensagens do core não têm valores).
  - Resposta: `{"janela": "12/2025 a 11/2026", "rbt12": "...", "fator_r": "0.2800"|null, "das_total": "...", "estimativa": false, "avisos": [...], "linhas": [{"anexo", "faixa", "nominal": "9.50", "efetiva": "6.7280", "das", "tributos": [{"nome","valor","situacao"}]}]}` — números como string; `efetiva` em % com 4 casas.
  - `GET /api/simples/janela?competencia=2026-12` → `{"janela": "12/2025 a 11/2026"}` (a página mostra quais meses somar).
  - `_rodape_legal.html`: recebe `fontes` e `data_conferencia` (formatada `18/12/2026`), lista cada fonte com link (atributos da Global Constraints) e o aviso fixo.
- Página: campos competência (`<input type="month">`), RBT12, FS12 (visível quando alguma linha é `III_V`), checkbox "Início de atividade" + meses; linhas com anexo, receita e os três checkboxes; botões "Adicionar linha" / "Calcular"; resultado em tabela por linha + DAS total + avisos; com `estimativa` true, o título da partilha ganha o rótulo "(estimativa)". JS usa `api()` e `el()` de `comum.js`; só `textContent`, nunca `innerHTML` com dado.

- [ ] **Step 1: Write the failing tests**

```python
CORPO = {"competencia": "2026-12", "rbt12": "500000.00", "fs12": None, "meses_atividade": None,
         "linhas": [{"anexo": "I", "receita": "50000.00", "icms_st": False, "monofasico": False, "iss_retido": False}]}

def test_calcular_ok(cli):
    r = cli.post("/api/simples/calcular", json=CORPO)
    assert r.status_code == 200
    j = r.json()
    assert j["das_total"] == "3364.00" and j["janela"] == "12/2025 a 11/2026"
    assert j["linhas"][0]["efetiva"] == "6.7280"

@pytest.mark.parametrize("mexe", [
    {"rbt12": "-1"}, {"competencia": "2026-13"}, {"linhas": []},
    {"linhas": [{"anexo": "VI", "receita": "1"}]}, {"rbt12": "abc"},
    {"linhas": [CORPO["linhas"][0]] * 21},
])
def test_entrada_invalida_422_sem_eco(cli, mexe):
    r = cli.post("/api/simples/calcular", json={**CORPO, **mexe})
    assert r.status_code == 422 and r.json() == {"erro": "Dados inválidos."}

def test_regra_violada_422(cli):
    r = cli.post("/api/simples/calcular", json={**CORPO, "rbt12": "5000000.00"})
    assert r.status_code == 422 and "limite" in r.json()["erro"]

def test_janela(cli):
    assert cli.get("/api/simples/janela?competencia=2027-01").json() == {"janela": "12/2025 a 11/2026"}

def test_pagina_e_rodape(cli):
    html = cli.get("/ferramentas/simples-nacional").text
    assert "Ferramenta de apoio; confira a norma vigente antes de aplicar a um caso concreto." in html
    assert "planalto.gov.br/ccivil_03/leis/lcp/lcp123.htm" in html and "18/12/2026" in html
    assert 'rel="noopener noreferrer"' in html
```

Em `tests/test_paginas.py`:
- `test_inicio_tem_categorias_e_cinzas`: `html.count("em desenvolvimento") == len([f for f in registro.FERRAMENTAS if f.status != "ativa"])` e `'href="/ferramentas/simples-nacional"' in html`.
- `test_sem_recurso_externo`: incluir `/ferramentas/simples-nacional`; trocar a checagem por: nenhum `src="http` nem `<link` com `http`; todo `href="https` está num `<a` com `target="_blank" rel="noopener noreferrer"` (regex simples sobre o HTML).

- [ ] **Step 2:** Rodar → FAIL.
- [ ] **Step 3:** Implementar rota, página, rodapé, JS, registro e CSS mínimo.
- [ ] **Step 4:** Testes → PASS; suíte inteira → PASS.
- [ ] **Step 5:** Verificação manual pelo controlador: subir `python -m toolbox`, abrir a calculadora, calcular o caso do teste do Anexo I e conferir 3.364,00 na tela.
- [ ] **Step 6:** Commit `feat(simples): página da calculadora com rodapé legal`.

---

## Decisão (18/12/2026)

Competências a partir de 01/2027: a LC 214/2025 coloca CBS/IBS no DAS, mas não traz novas tabelas de partilha (fica para o CGSN). O usuário decidiu mostrar a partilha atual marcada como estimativa; a tabela nova entra depois por atualização ou por um painel de configuração (fora desta fase).
