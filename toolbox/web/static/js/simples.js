(function () {
  "use strict";
  const { api, el } = window.Toolbox;
  const $ = (id) => document.getElementById(id);
  const ANEXOS = ["I", "II", "III", "IV", "V", "III_V"];
  const corpo = $("linhas").tBodies[0];

  function celula(...filhos) { const td = el("td"); td.append(...filhos); return td; }

  function novaLinha() {
    const tr = el("tr");
    const sel = el("select");
    for (const a of ANEXOS) { const o = el("option", a === "III_V" ? "III ou V (Fator R)" : a); o.value = a; sel.append(o); }
    sel.onchange = atualizarFs12;
    const rec = el("input"); rec.type = "text"; rec.inputMode = "decimal"; rec.setAttribute("aria-label", "Receita do mês");
    const cks = [0, 1, 2].map(() => { const c = el("input"); c.type = "checkbox"; return c; });
    ["ICMS-ST", "Monofásico", "ISS retido"].forEach((t, i) => cks[i].setAttribute("aria-label", t));
    const rem = el("button", "Remover"); rem.type = "button";
    rem.onclick = () => { if (corpo.rows.length > 1) { tr.remove(); atualizarFs12(); } };
    tr.append(celula(sel), celula(rec), ...cks.map((c) => celula(c)), celula(rem));
    tr._v = { sel, rec, cks };
    corpo.append(tr);
    atualizarFs12();
  }

  function atualizarFs12() {
    $("rotulo-fs12").hidden = ![...corpo.rows].some((r) => r._v.sel.value === "III_V");
  }

  async function mostrarJanela() {
    const c = $("competencia").value;
    janelaTexto = "";
    if (c) try {
      const r = await api("/api/simples/janela?competencia=" + encodeURIComponent(c));
      janelaTexto = "Some a receita dos meses de " + r.janela + " para obter o RBT12.";
    } catch (e) { /* sem dica */ }
    ajustarInicio();
  }

  let janelaTexto = "";
  const mesesAtiv = () => parseInt($("meses").value, 10) || 0;

  // início de atividade: o que RBT12/FS12 significam muda (o core proporcionaliza)
  function ajustarInicio() {
    const ini = $("inicio").checked, m = mesesAtiv();
    $("rotulo-meses").hidden = !ini;
    $("rotulo-rbt12").hidden = ini && m === 0;
    $("rotulo-rbt12").firstElementChild.textContent =
      ini && m >= 1 ? "Receita dos meses de atividade anteriores (soma) (R$)" : "RBT12 (R$)";
    $("txt-fs12").textContent = !ini ? "FS12 - folha dos 12 meses (R$)"
      : m === 0 ? "Folha do mês (R$)" : "Folha dos meses de atividade (soma) (R$)";
    $("janela").textContent = !ini ? janelaTexto
      : m >= 1 ? "Em início de atividade o app proporcionaliza a receita para 12 meses." : "";
  }

  // vírgula => formato BR; sem vírgula, só "1.234.567" é milhar; senão o ponto é decimal
  function valor(s) {
    s = s.trim();
    if (s.includes(",")) return s.replace(/\./g, "").replace(",", ".");
    if (/^[1-9]\d{0,2}(\.\d{3})+$/.test(s)) return s.replace(/\./g, ""); // "0.500" é decimal
    return s || null;
  }

  // "1234.5" -> "1.234,5": só texto, sem float
  function br(v) {
    const [i, d] = String(v).split(".");
    return i.replace(/\B(?=(\d{3})+$)/g, ".") + (d !== undefined ? "," + d : "");
  }

  function tabela(cabecalho, linhas) {
    const t = el("table"), th = el("tr");
    for (const c of cabecalho) th.append(el("th", c));
    const hd = el("thead"); hd.append(th); t.append(hd);
    const tb = el("tbody");
    for (const l of linhas) { const tr = el("tr"); for (const c of l) tr.append(el("td", c)); tb.append(tr); }
    t.append(tb);
    return t;
  }

  function mostrar(r) {
    const sec = $("resultado");
    sec.replaceChildren();
    sec.append(el("p", "RBT12 considerado: R$ " + br(r.rbt12) + " (janela " + r.janela + ")"));
    if (r.fator_r) sec.append(el("p", "Fator R: " + br(r.fator_r)));
    r.linhas.forEach((l, i) => {
      sec.append(el("h3", "Linha " + (i + 1) + " - Anexo " + l.anexo + ", faixa " + l.faixa + " (alíquota nominal " + br(l.nominal) + "%, efetiva " + br(l.efetiva) + "%)"));
      sec.append(el("h4", "Partilha por tributo" + (r.estimativa ? " (estimativa)" : "")));
      sec.append(tabela(["Tributo", "Valor (R$)", "Situação"], [...l.tributos.map((t) => [t.nome, br(t.valor), t.situacao]), ["DAS da linha", br(l.das), ""]]));
    });
    sec.append(el("h3", "DAS total: R$ " + br(r.das_total)));
    if (r.avisos.length) { const ul = el("ul"); for (const a of r.avisos) ul.append(el("li", a)); sec.append(ul); }
  }

  async function calcular() {
    $("erro").textContent = "";
    if (!$("competencia").value) { $("erro").textContent = "Informe a competência."; return; }
    const corpoReq = {
      competencia: $("competencia").value,
      rbt12: $("rotulo-rbt12").hidden ? "0" : valor($("rbt12").value),
      fs12: $("rotulo-fs12").hidden ? null : valor($("fs12").value),
      meses_atividade: $("inicio").checked ? mesesAtiv() : null,
      linhas: [...corpo.rows].map((r) => ({
        anexo: r._v.sel.value, receita: valor(r._v.rec.value) || "0",
        icms_st: r._v.cks[0].checked, monofasico: r._v.cks[1].checked, iss_retido: r._v.cks[2].checked,
      })),
    };
    try { mostrar(await api("/api/simples/calcular", { method: "POST", corpo: corpoReq })); }
    catch (e) { $("resultado").replaceChildren(); $("erro").textContent = e.message; }
  }

  $("competencia").onchange = mostrarJanela;
  $("inicio").onchange = ajustarInicio;
  $("meses").oninput = ajustarInicio;
  $("form").onsubmit = (e) => { e.preventDefault(); calcular(); };
  $("adicionar").onclick = () => { if (corpo.rows.length < 20) novaLinha(); };
  $("calcular").onclick = calcular;
  novaLinha();
})();
