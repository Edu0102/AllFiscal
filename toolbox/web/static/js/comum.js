(function () {
  "use strict";

  async function api(caminho, opcoes) {
    const o = opcoes || {};
    const init = { method: o.method || "GET", credentials: "same-origin", headers: {} };
    if (o.corpo !== undefined) {
      init.headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(o.corpo);
    }
    let r;
    try {
      r = await fetch(caminho, init);
    } catch (e) {
      throw new Error("Não foi possível falar com a Toolbox. Ela ainda está aberta?");
    }
    let dados = null;
    if (r.status !== 204) {
      try { dados = await r.json(); } catch (e) { /* corpo vazio ou não JSON */ }
    }
    if (!r.ok) throw new Error((dados && dados.erro) || "Algo deu errado. Tente novamente.");
    return dados;
  }

  function el(tag, texto, classe) {
    const e = document.createElement(tag);
    if (texto !== undefined) e.textContent = texto;
    if (classe) e.className = classe;
    return e;
  }

  // Modal de navegação de pastas; preenche inputEl ao confirmar.
  function escolherPasta(inputEl, opcoes) {
    const o = opcoes || {};
    const arquivos = !!o.arquivos, ext = o.ext || "";
    let atual = inputEl.value || "", pai = null;

    const fundo = el("div", undefined, "fundo");
    const modal = el("div", undefined, "modal");
    modal.setAttribute("role", "dialog");
    modal.setAttribute("aria-modal", "true");
    const campo = el("input");
    campo.type = "text";
    campo.setAttribute("aria-label", "Caminho da pasta");
    const msg = el("div", "", "erro");
    msg.setAttribute("role", "alert");
    const lista = el("ul");
    const acoes = el("div", undefined, "acoes");
    const subir = el("button", "Subir um nível"); subir.type = "button";
    const ir = el("button", "Ir"); ir.type = "button";
    const usar = el("button", "Usar esta pasta"); usar.type = "button";
    const cancelar = el("button", "Cancelar"); cancelar.type = "button";
    acoes.append(subir, ir, usar, cancelar);
    modal.append(el("h3", "Escolher pasta"), campo, msg, lista, acoes);
    fundo.append(modal);
    document.body.append(fundo);

    function fechar() { fundo.remove(); }

    async function abrir(caminho) {
      msg.textContent = "";
      try {
        const r = await api("/api/pastas?caminho=" + encodeURIComponent(caminho) +
          "&arquivos=" + arquivos + "&ext=" + encodeURIComponent(ext));
        atual = r.caminho; pai = r.pai; campo.value = atual;
        subir.disabled = pai === null;
        usar.disabled = atual === "";
        lista.replaceChildren();
        for (const i of r.itens) {
          const li = el("li", (i.tipo === "pasta" ? "\u{1F4C1} " : "") + i.nome);
          li.onclick = () => (i.tipo === "pasta" ? abrir(i.caminho) : (inputEl.value = i.caminho, fechar()));
          lista.append(li);
        }
      } catch (e) {
        msg.textContent = e.message; // mantém a lista anterior
      }
    }

    subir.onclick = () => abrir(pai || "");
    ir.onclick = () => abrir(campo.value.trim());
    campo.onkeydown = (ev) => { if (ev.key === "Enter") abrir(campo.value.trim()); };
    usar.onclick = async () => {
      const digitado = campo.value.trim();
      if (digitado !== atual) {
        await abrir(digitado);
        if (msg.textContent) return; // caminho inválido: mostra o erro e não usa
      }
      inputEl.value = atual; fechar();
    };
    cancelar.onclick = fechar;
    fundo.onkeydown = (ev) => { if (ev.key === "Escape") fechar(); };
    abrir(atual).then(() => { if (msg.textContent) abrir(""); campo.focus(); });
  }

  const vivo = () => fetch("/api/vivo", { method: "POST", credentials: "same-origin" }).catch(() => {});
  vivo();
  setInterval(vivo, 10000);

  window.Toolbox = { api, escolherPasta, el };
})();
