(function () {
  "use strict";
  const { api, escolherPasta, el } = window.Toolbox;
  const $ = (id) => document.getElementById(id);

  function aviso(id, texto, erro) {
    const e = $(id);
    e.textContent = texto;
    e.className = erro ? "erro" : "";
  }

  function mostrarLista(r) {
    $("resumo").textContent = r.total + " clientes, " + r.invalidos + " com CNPJ inválido";
    const corpo = $("tabela").tBodies[0];
    corpo.replaceChildren();
    for (const c of r.clientes) {
      const tr = el("tr");
      tr.append(el("td", c.nome), el("td", c.cnpj), el("td", c.valido ? "OK" : "CNPJ inválido", c.valido ? "" : "invalido"));
      corpo.append(tr);
    }
    $("tabela").hidden = r.total === 0;
  }

  document.querySelectorAll("[data-procurar]").forEach((b) => {
    b.onclick = () => escolherPasta($(b.dataset.procurar));
  });

  $("form-pastas").onsubmit = async (ev) => {
    ev.preventDefault();
    try {
      await api("/api/config", { method: "PUT", corpo: { raiz_clientes: $("raiz").value.trim(), central_arquivos: $("central").value.trim() } });
      aviso("msg-pastas", "Pastas salvas.");
    } catch (e) { aviso("msg-pastas", e.message, true); }
  };

  $("salvar-lista").onclick = async () => {
    try {
      mostrarLista(await api("/api/clientes", { method: "POST", corpo: { texto: $("texto").value } }));
      $("texto").value = "";
      aviso("msg-lista", "Lista salva.");
    } catch (e) { aviso("msg-lista", e.message, true); }
  };

  $("apagar-lista").onclick = async () => {
    if (!confirm("Apagar a lista de clientes?")) return;
    try {
      await api("/api/clientes", { method: "DELETE" });
      mostrarLista({ total: 0, invalidos: 0, clientes: [] });
      aviso("msg-lista", "Lista apagada.");
    } catch (e) { aviso("msg-lista", e.message, true); }
  };

  (async () => {
    try {
      const c = await api("/api/config");
      $("raiz").value = c.raiz_clientes; $("central").value = c.central_arquivos;
      mostrarLista(await api("/api/clientes"));
    } catch (e) { aviso("msg-lista", e.message, true); }
  })();
})();
