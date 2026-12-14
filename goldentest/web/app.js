// GoldenTest — interface. Conversa com a API local (mesma origem), com o token da sessão.
"use strict";

// ---------- token: vem na URL (?t=...) e fica guardado na sessão ----------
const url = new URL(location.href);
if (url.searchParams.get("t")) {
  sessionStorage.setItem("gt_token", url.searchParams.get("t"));
  history.replaceState(null, "", location.pathname);
}
const TOKEN = sessionStorage.getItem("gt_token") || "";

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const comToken = (u) => u + (u.includes("?") ? "&" : "?") + "t=" + encodeURIComponent(TOKEN);

async function api(caminho, opcoes = {}) {
  const r = await fetch(caminho, { ...opcoes, headers: { "X-Token": TOKEN, ...(opcoes.headers || {}) } });
  const dados = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(dados.detail || dados.erro || `Erro ${r.status}`);
  return dados;
}

let toastTimer;
function toast(msg, erro = false) {
  const t = $("#toast");
  t.textContent = msg; t.className = "toast" + (erro ? " erro" : "");
  clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.add("oculto"), erro ? 6000 : 3000);
}

// Ícones Material (Google, Apache 2.0), 24×24. No HTML: <button data-ic="nome">; no JS: ic("nome").
const ICONES = {
  check: "M9 16.17 4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z",
  aprovado: "M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z",
  reprovado: "M12 2C6.47 2 2 6.47 2 12s4.47 10 10 10 10-4.47 10-10S17.53 2 12 2zm5 13.59L15.59 17 12 13.41 8.41 17 7 15.59 10.59 12 7 8.41 8.41 7 12 10.59 15.59 7 17 8.41 13.41 12 17 15.59z",
  busca: "M15.5 14h-.79l-.28-.27C15.41 12.59 16 11.11 16 9.5 16 5.91 13.09 3 9.5 3S3 5.91 3 9.5 5.91 16 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z",
  expandir: "M16.59 8.59 12 13.17 7.41 8.59 6 10l6 6 6-6z",
  fechar: "M19 6.41 17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z",
  esq: "M15.41 7.41 14 6l-6 6 6 6 1.41-1.41L10.83 12z",
  dir: "M10 6 8.59 7.41 13.17 12l-4.58 4.59L10 18l6-6z",
  mais: "M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6v2z",
  menos: "M19 13H5v-2h14v2z",
  ajustar: "M17 4h3c1.1 0 2 .9 2 2v2h-2V6h-3V4zM4 8V6h3V4H4c-1.1 0-2 .9-2 2v2h2zm16 8v2h-3v2h3c1.1 0 2-.9 2-2v-2h-2zM7 18H4v-2H2v2c0 1.1.9 2 2 2h3v-2zM18 8H6v8h12V8z",
  regiao: "M3 5v4h2V5h4V3H5c-1.1 0-2 .9-2 2zm2 10H3v4c0 1.1.9 2 2 2h4v-2H5v-4zm14 4h-4v2h4c1.1 0 2-.9 2-2v-4h-2v4zm0-16h-4v2h4v4h2V5c0-1.1-.9-2-2-2z",
  dinamica: "M12 4V1L8 5l4 4V6c3.31 0 6 2.69 6 6 0 1.01-.25 1.97-.7 2.8l1.46 1.46C19.54 15.03 20 13.57 20 12c0-4.42-3.58-8-8-8zm0 14c-3.31 0-6-2.69-6-6 0-1.01.25-1.97.7-2.8L5.24 7.74C4.46 8.97 4 10.43 4 12c0 4.42 3.58 8 8 8v3l4-4-4-4v3z",
  baixar: "M5 20h14v-2H5v2zM19 9h-4V3H9v6H5l7 7 7-7z",
  importar: "M9 16h6v-6h4l-7-7-7 7h4zm-4 2h14v2H5z",
  exemplo: "M10 16.5l6-4.5-6-4.5v9zM12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8z",
  comparar: "M9.01 14H2v2h7.01v3L13 15l-3.99-4v3zm5.98-1v-3H22V8h-7.01V5L11 9l3.99 4z",
  doc: "M14 2H6c-1.1 0-1.99.9-1.99 2L4 20c0 1.1.89 2 1.99 2H18c1.1 0 2-.9 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z",
  codigo: "M9.4 16.6 4.8 12l4.6-4.6L8 6l-6 6 6 6 1.4-1.4zm5.2 0 4.6-4.6-4.6-4.6L16 6l6 6-6 6-1.4-1.4z",
  pasta: "M10 4H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2h-8l-2-2z",
  tempo: "M11.99 2C6.47 2 2 6.48 2 12s4.47 10 9.99 10C17.52 22 22 17.52 22 12S17.52 2 11.99 2zM12 20c-4.42 0-8-3.58-8-8s3.58-8 8-8 8 3.58 8 8-3.58 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-4.5-2.67z",
};
const ic = (nome, tam = 18) => `<svg class="ic" viewBox="0 0 24 24" width="${tam}" height="${tam}" aria-hidden="true"><path d="${ICONES[nome]}"/></svg>`;
$$("[data-ic]").forEach((el) => el.insertAdjacentHTML("afterbegin", ic(el.dataset.ic, +el.dataset.tam || 18)));

// Mesma paleta do relatório (relatorio.py, CORES_HEX)
const CORES = { removido: "#DC2626", novo: "#7C3AED", deslocado: "#EA580C", secao_deslocada: "#CA8A04", tamanho: "#2563EB",
                cor: "#DB2777", conteudo: "#63991D", texto: "#45556C", estilo: "#0D9488", estrutura: "#9D174D",
                dado: "#8394AC" };
const ROTULOS = { removido: "Removido", novo: "Novo", deslocado: "Deslocado", secao_deslocada: "Seção deslocada",
                  tamanho: "Tamanho", cor: "Cor", conteudo: "Conteúdo", texto: "Texto", estilo: "Estilo do dado",
                  estrutura: "Estrutura da lista", dado: "Dado do cenário" };
const CHIP = { erro: "reprova", aviso: "aviso", info: "dado" };

// ---------- abas ----------
$$(".aba").forEach((b) => b.addEventListener("click", () => abrirAba(b.dataset.aba)));
function abrirAba(nome) {
  $$(".aba").forEach((b) => b.classList.toggle("ativa", b.dataset.aba === nome));
  $$(".aba-conteudo").forEach((m) => m.classList.toggle("oculto", m.id !== "aba-" + nome));
  if (nome === "visualizar") { ajustar(); atualizarSeletor(atual?.id); }
  if (nome === "config") carregarConfig();
}

// ---------- estado dos modelos (primeira execução: download) ----------
let pronto = false;
async function verificarEstado() {
  try {
    const s = await api("/api/status");
    $("#versao").textContent = "v" + s.versao;
    $("#sobre").innerHTML = `GoldenTest ${esc(s.versao)} · modelos ${esc(s.versao_modelos)} em <code>${esc(s.pasta_modelos)}</code><br>
      Detecção de componentes: YOLO11s treinado (V5). Leitura de texto: EasyOCR (português e inglês).`;
    const m = s.modelos, el = $("#estado");
    if (s.prontos) {
      el.className = "estado pronto"; $("#estado-texto").textContent = "Pronto";
      $("#preparo").classList.add("oculto");
      if (!pronto) { pronto = true; aoFicarPronto(); }
      return;
    }
    const mb = (b) => (b / 1048576).toFixed(1);
    $("#preparo").classList.remove("oculto");
    if (m.fase === "erro") {
      el.className = "estado erro"; $("#estado-texto").textContent = "Erro no download";
      $("#preparo-texto").textContent = "Não consegui baixar os modelos: " + m.erro;
      $("#preparo-tentar").classList.remove("oculto");
      return;
    }
    el.className = "estado baixando"; $("#estado-texto").textContent = "Baixando modelos…";
    $("#preparo-barra").style.width = (100 * m.baixado / m.total).toFixed(1) + "%";
    $("#preparo-num").textContent = `${mb(m.baixado)} de ${mb(m.total)} MB ${m.arquivo ? "· " + m.arquivo : ""}`;
  } catch (e) {
    $("#estado").className = "estado erro"; $("#estado-texto").textContent = "Sem conexão com o programa";
  }
  setTimeout(verificarEstado, 700);
}
$("#preparo-tentar").addEventListener("click", async () => {
  $("#preparo-tentar").classList.add("oculto");
  $("#preparo-texto").textContent = "Baixando os modelos de detecção e leitura de texto (só na primeira vez).";
  await api("/api/modelos/baixar", { method: "POST" }).catch(() => {});
  verificarEstado();
});

function aoFicarPronto() {
  atualizarBotao(); desenharLote(); atualizarSeletor();
  if (!localStorage.getItem("gt_visto")) {          // primeira vez: mostra o software funcionando
    localStorage.setItem("gt_visto", "1");
    verExemplo();
  }
}

// ---------- escolha dos arquivos ----------
const escolhidos = { figma: null, app: null };
$$(".slot").forEach((slot) => {
  const lado = slot.dataset.lado, input = $("input", slot);
  input.addEventListener("change", () => input.files[0] && escolher(lado, input.files[0]));
  slot.addEventListener("dragover", (e) => { e.preventDefault(); slot.classList.add("sobre"); });
  slot.addEventListener("dragleave", () => slot.classList.remove("sobre"));
  slot.addEventListener("drop", (e) => {
    e.preventDefault(); slot.classList.remove("sobre");
    const imgs = [...e.dataTransfer.files].filter((f) => f.type.startsWith("image/"));
    if (imgs.length >= 2) {                         // soltou os dois de uma vez: tenta adivinhar pelo nome
      const f = imgs.find((x) => /figma/i.test(x.name)) || imgs[0];
      escolher("figma", f); escolher("app", imgs.find((x) => x !== f));
    } else if (imgs[0]) escolher(lado, imgs[0]);
  });
});
function escolher(lado, arquivo) {
  escolhidos[lado] = arquivo;
  const slot = $("#slot-" + lado);
  slot.classList.add("cheio");
  $(".slot-texto span", slot).textContent = arquivo.name;
  $(".slot-miniatura", slot).style.backgroundImage = `url(${URL.createObjectURL(arquivo)})`;
  atualizarBotao();
}
function atualizarBotao() { $("#btn-comparar").disabled = !(pronto && escolhidos.figma && escolhidos.app); }

$("#btn-comparar").addEventListener("click", async () => {
  const fd = new FormData();
  fd.append("figma", escolhidos.figma); fd.append("app", escolhidos.app);
  $("#aviso-exemplo").classList.add("oculto");
  abrirAba("visualizar");
  await rodar(() => api("/api/comparar", { method: "POST", body: fd }));
});
$("#btn-ir-importar").addEventListener("click", () => abrirAba("importar"));
$("#btn-vazio-importar").addEventListener("click", () => abrirAba("importar"));
$("#btn-exemplo").addEventListener("click", () => verExemplo());
async function verExemplo() {
  abrirAba("visualizar");
  $("#aviso-exemplo").classList.remove("oculto");
  await rodar(() => api("/api/exemplo"), "Comparando o par de exemplo…");
}

async function rodar(chamada, texto = "Comparando…") {
  $("#carregando-texto").textContent = texto;
  $("#carregando").classList.remove("oculto");
  try { mostrar(await chamada()); }
  catch (e) { toast(e.message, true); }
  finally { $("#carregando").classList.add("oculto"); }
}

// ---------- faixa de telas: as já analisadas (uma a uma ou em lote), as mais novas primeiro ----------
let analises = [];
const semSufixo = (n) => String(n || "").replace(/\.[^.\s]+(?=\s|$)/, "").replace(/_figma(?=\s|$)/i, "");
async function atualizarSeletor(idAtual) {
  try { analises = await api("/api/resultados"); } catch { return; }
  const faixa = $("#faixa");
  faixa.innerHTML = analises.length ? analises.map((a) => {
    const nome = semSufixo(a.nome_figma);
    const situacao = a.aprovado ? "aprovada" : `${a.erros} erro(s)${a.avisos ? ` · ${a.avisos} aviso(s)` : ""}`;
    return `<button class="cartao-tela ${a.aprovado ? "ok" : "nok"}" data-id="${a.id}" title="${esc(a.nome_figma)} × ${esc(a.nome_app)}">
      <img src="${comToken(`/api/imagem/${a.id}/app?altura=96`)}" alt="" loading="lazy">
      <span class="ct-texto"><b>${esc(nome)}</b><small>${ic(a.aprovado ? "aprovado" : "reprovado", 13)} ${situacao}</small></span></button>`;
  }).join("") : '<span class="faixa-vazia">Nenhuma tela analisada ainda</span>';
  $$(".cartao-tela", faixa).forEach((c) => c.addEventListener("click", () => abrirAnalise(c.dataset.id)));
  marcarPosicao(idAtual ?? atual?.id);
  $("#exp-todas").title = `Relatório de todas as ${analises.length} tela(s) analisada(s)`;
}
function marcarPosicao(id) {
  $$("#faixa .cartao-tela").forEach((c) => c.classList.toggle("atual", c.dataset.id === id));
  const c = $(`#faixa .cartao-tela[data-id="${id}"]`);
  c && c.scrollIntoView({ inline: "nearest", block: "nearest", behavior: "smooth" });
  const i = analises.findIndex((a) => a.id === id);
  $("#sel-ant").disabled = i <= 0; $("#sel-prox").disabled = i < 0 || i >= analises.length - 1;
}
async function abrirAnalise(id) {
  if (!id || (atual && atual.id === id)) return;
  $("#aviso-exemplo").classList.add("oculto");
  marcarPosicao(id);
  await rodar(() => api(`/api/comparar/${id}`), "Abrindo…");
}
// roda do mouse na faixa: rola para os lados
$("#faixa").addEventListener("wheel", (e) => {
  if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) { e.preventDefault(); $("#faixa").scrollLeft += e.deltaY; }
}, { passive: false });
for (const [bt, passo] of [["#sel-ant", -1], ["#sel-prox", 1]])
  $(bt).addEventListener("click", () => {
    const i = analises.findIndex((a) => a.id === atual?.id) + passo;
    if (analises[i]) abrirAnalise(analises[i].id);
  });

// ---------- resultado ----------
let atual = null, selecionado = null, focado = null;   // focado: item em que a lupa deu zoom
const visao = { z: 1, u: 0.5, v: 0 };              // zoom (1 = largura do painel) e centro, em frações da largura da imagem
const paineis = { figma: $("#painel-figma"), app: $("#painel-app") };

function mostrar(r) {
  atual = r; selecionado = null; focado = null;
  atualizarSeletor(r.id);
  regioes = r.ignorar.map((x) => [...x]); dinamicas = (r.dinamicas || []).map((x) => [...x]); regioesMudaram = false;
  $("#vazio").classList.add("oculto");
  $("#visores").classList.remove("oculto"); $("#lateral").classList.remove("oculto");

  const v = $("#veredito");
  v.className = "veredito " + (r.aprovado ? "ok" : "nok");
  // o nome da tela é o principal; os arquivos só aparecem se os dois nomes não baterem (NOME_figma × NOME_app)
  const nome = semSufixo(r.figma.nome), nomeApp = semSufixo(r.app.nome).replace(/_app(?=\s|$)/i, "");
  const tag = (n, um, varios, cls = "") => `<span class="tag ${n ? cls : "zero"}">${n} ${n === 1 ? um : varios}</span>`;
  v.innerHTML = `<div class="titulo" title="${esc(r.figma.nome)} × ${esc(r.app.nome)}">${esc(nome)}</div>
    ${nome !== nomeApp ? `<div class="arquivos">${esc(r.figma.nome)} × ${esc(r.app.nome)}</div>` : ""}
    <div class="tags">
      <span class="tag grande">${ic(r.aprovado ? "aprovado" : "reprovado", 16)}${r.aprovado ? "Aprovado" : "Reprovado"}</span>
      ${tag(r.erros, "erro", "erros", "erro")}${tag(r.avisos, "aviso", "avisos", "aviso")}${tag(r.dados ?? 0, "dado do cenário", "dados do cenário")}
      <span class="tag" title="Tempo de análise">${ic("tempo", 13)}${r.info.tempo_s ?? "?"} s</span>
    </div>`;

  const item = (d) => {
    const cor = CORES[d.tipo] || "#666", det = { titulo: d.titulo ?? d.descricao, linhas: d.linhas ?? [] };
    const linhas = det.linhas.map((l) => l.k
      ? `<div class="det-k">${esc(l.k)}</div><div class="det-v">${esc(l.v)}</div>`
      : `<div class="det-v inteira">${esc(l.v)}</div>`).join("");
    return `
    <li data-n="${d.numero}">
      <div class="item-cab">
        <span class="num" style="background:${cor}">${d.numero}</span>
        <span class="item-tipo" style="color:${cor}">${ROTULOS[d.tipo] || d.tipo}</span>
        <span class="chip ${d.severidade}">${CHIP[d.severidade] || d.severidade}</span>
        <button class="item-btn lupa" title="Ir até o item na tela" aria-label="Ir até o item na tela">${ic("busca", 16)}</button>
        <button class="item-btn seta" title="Mostrar detalhes" aria-label="Mostrar detalhes" aria-expanded="false">${ic("expandir", 18)}</button>
      </div>
      <div class="item-resumo">${esc(det.titulo)}<span class="resumo-resto">${esc(String(d.descricao).slice(det.titulo.length))}</span></div>
      <div class="item-det">${linhas}</div>
    </li>`;
  };
  const problemas = r.divergencias.filter((d) => d.severidade !== "info"), dados = r.divergencias.filter((d) => d.severidade === "info");
  $("#lista").innerHTML = problemas.length ? problemas.map(item).join("")
    : `<li class="vazia">Nenhum erro: a tela do app segue o Figma${dados.length ? " (só mudaram dados do cenário)" : ""}.</li>`;
  $("#lista-dados").innerHTML = dados.length ? dados.map(item).join("")
    : '<li class="vazia">Nenhum dado do cenário mudou nesta tela.</li>';
  $("#cont-erros").textContent = problemas.length; $("#cont-dados").textContent = dados.length;
  trocarLista("erros");
  $$("#lista li[data-n], #lista-dados li[data-n]").forEach((li) => {
    const n = +li.dataset.n;
    $(".lupa", li).addEventListener("click", (e) => {
      e.stopPropagation();
      if (focado === n) { ajustar(true); marcarSelecao(); return; }          // segunda vez: tira o zoom
      abrirItem(li, true); selecionar(n, true);
    });
    li.addEventListener("click", () => {
      const abrir = !li.classList.contains("aberto");
      abrirItem(li, abrir);
      if (abrir) { selecionado = n; marcarSelecao(); }
    });
  });

  $("#exp-atual").title = `Relatório da tela aberta (${semSufixo(r.figma.nome)})`;

  let carregadas = 0;
  for (const lado of ["figma", "app"]) {
    const img = $("img", paineis[lado]);
    img.onload = () => { if (++carregadas === 2) { ajustar(); desenhar(); } };
    img.src = comToken(`/api/imagem/${r.id}/${lado}`);
  }
  desenharRegioes();
}

function abrirItem(li, abrir) {
  li.classList.toggle("aberto", abrir);
  $(".seta", li).setAttribute("aria-expanded", String(abrir));
}

function caixaDe(d, lado) {
  if (lado === "figma" && d.tipo === "novo") return null;
  if (lado === "app" && d.tipo === "removido") return null;
  return lado === "figma" ? d.caixa_figma : d.caixa_app;
}

function desenhar() {
  if (!atual) return;
  for (const lado of ["figma", "app"]) {
    const W = atual[lado].largura, H = atual[lado].altura, svg = $("svg", paineis[lado]);
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.setAttribute("width", W); svg.setAttribute("height", H);
    const tam = Math.max(16, W / 26);
    let s = `<defs><pattern id="hachura" width="10" height="10" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
      <rect width="10" height="10" fill="#6b728024"/><line x1="0" y1="0" x2="0" y2="10" stroke="#4b556366" stroke-width="3"/></pattern></defs>`;
    if (lado === "figma") s += `<g id="camada-regioes"></g>`;
    for (const d of atual.divergencias) {
      const c = caixaDe(d, lado); if (!c) continue;
      const [x, y, w, h] = c, cor = CORES[d.tipo] || "#666";
      const ty = y - tam - 2 > 0 ? y - tam - 2 : y + h + 2;
      const largEt = tam * (0.75 + 0.55 * String(d.numero).length);
      s += `<g class="grupo-div" data-n="${d.numero}">
        <rect class="caixa ${d.severidade}" x="${x}" y="${y}" width="${w}" height="${h}" rx="3" stroke="${cor}"><title>${esc(d.descricao)}</title></rect>
        <g class="etiqueta"><rect x="${x}" y="${ty}" width="${largEt}" height="${tam}" rx="${tam / 5}" fill="${cor}"/>
        <text x="${x + largEt / 2}" y="${ty + tam * 0.74}" font-size="${tam * 0.72}" font-weight="700" fill="#fff" text-anchor="middle"
          font-family="Segoe UI, system-ui, sans-serif">${d.numero}</text></g></g>`;
    }
    svg.innerHTML = s;
    $$(".grupo-div", svg).forEach((g) => g.addEventListener("click", (e) => { e.stopPropagation(); selecionar(+g.dataset.n, false); }));
  }
  desenharRegioes();
  marcarSelecao();
}

// abas da lateral: "erros" (erros e avisos) ou "dados" (dados do cenário)
function trocarLista(qual) {
  $$(".aba-lista").forEach((b) => { const sim = b.dataset.lista === qual; b.classList.toggle("ativa", sim); b.setAttribute("aria-selected", sim); });
  $("#lista").classList.toggle("oculto", qual !== "erros");
  $("#lista-dados").classList.toggle("oculto", qual !== "dados");
}
$$(".aba-lista").forEach((b) => b.addEventListener("click", () => trocarLista(b.dataset.lista)));

function selecionar(n, focar) {
  selecionado = selecionado === n && !focar ? null : n;
  marcarSelecao();
  if (selecionado == null) return;
  const li = $(`li[data-n="${n}"]`);
  if (li) trocarLista(li.closest("#lista-dados") ? "dados" : "erros");   // caixa clicada na imagem: abre a aba certa
  if (li) { abrirItem(li, true); li.scrollIntoView({ block: "nearest", behavior: "smooth" }); }
  if (focar) {
    const d = atual.divergencias.find((x) => x.numero === n);
    const lado = caixaDe(d, "figma") ? "figma" : "app", [x, y, w, h] = caixaDe(d, lado), W = atual[lado].largura;
    visao.z = Math.min(5, Math.max(1.4, 0.45 / Math.max(w / W, 0.02)));
    visao.u = (x + w / 2) / W; visao.v = (y + h / 2) / W;
    focado = n;
    marcarSelecao();
    aplicar(true);
  }
}
function marcarSelecao() {
  $$("#lista li[data-n], #lista-dados li[data-n]").forEach((li) => {
    li.classList.toggle("sel", +li.dataset.n === selecionado);
    const lupa = $(".lupa", li), ligada = +li.dataset.n === focado;
    lupa.classList.toggle("ligado", ligada);
    lupa.title = ligada ? "Tirar o zoom" : "Ir até o item na tela";
  });
  for (const lado of ["figma", "app"]) {
    const svg = $("svg", paineis[lado]);
    svg.classList.toggle("foco", selecionado != null);
    $$(".grupo-div", svg).forEach((g) => { g.classList.toggle("sel", +g.dataset.n === selecionado); $(".caixa", g).classList.toggle("sel", +g.dataset.n === selecionado); });
  }
}

// ---------- zoom e movimento (sincronizados nos dois painéis) ----------
function escalaBase(lado) { return paineis[lado].clientWidth / (atual ? atual[lado].largura : 1); }
function aplicar(animar = false) {
  if (!atual) return;
  for (const lado of ["figma", "app"]) {
    const p = paineis[lado], palco = $(".palco", p), W = atual[lado].largura;
    const s = escalaBase(lado) * visao.z;
    const tx = p.clientWidth / 2 - visao.u * W * s, ty = p.clientHeight / 2 - visao.v * W * s;
    palco.style.transition = animar ? "transform .25s ease" : "none";
    palco.style.transform = `translate(${tx}px, ${ty}px) scale(${s})`;
  }
  $("#zoom-valor").textContent = Math.round(visao.z * 100) + "%";
}
function ajustar(animar = false) {                  // a tela inteira cabe no painel
  if (!atual) return;
  focado = null;
  const p = paineis.figma, W = atual.figma.largura, H = atual.figma.altura;
  const margem = 0.94;
  visao.z = Math.min(1, (p.clientHeight * margem) / (H * escalaBase("figma")));
  visao.u = 0.5; visao.v = H / (2 * W);
  aplicar(animar);
}
function zoomEm(fator, px, py, painel) {
  const W = atual.figma.largura, lado = painel === paineis.app ? "app" : "figma";
  const s = escalaBase(lado) * visao.z, Wl = atual[lado].largura;
  const pu = visao.u + (px - painel.clientWidth / 2) / (Wl * s), pv = visao.v + (py - painel.clientHeight / 2) / (Wl * s);
  const novo = Math.min(8, Math.max(0.3, visao.z * fator));
  const s2 = escalaBase(lado) * novo;
  visao.u = pu - (px - painel.clientWidth / 2) / (Wl * s2);
  visao.v = pv - (py - painel.clientHeight / 2) / (Wl * s2);
  visao.z = novo; aplicar();
}
$("#zoom-mais").addEventListener("click", () => zoomEm(1.25, paineis.figma.clientWidth / 2, paineis.figma.clientHeight / 2, paineis.figma));
$("#zoom-menos").addEventListener("click", () => zoomEm(0.8, paineis.figma.clientWidth / 2, paineis.figma.clientHeight / 2, paineis.figma));
$("#zoom-ajustar").addEventListener("click", () => { ajustar(true); marcarSelecao(); });
window.addEventListener("resize", () => aplicar());

for (const [lado, p] of Object.entries(paineis)) {
  p.addEventListener("wheel", (e) => {
    if (!atual) return;
    e.preventDefault();
    const r = p.getBoundingClientRect();
    if (e.ctrlKey || e.metaKey) zoomEm(e.deltaY < 0 ? 1.15 : 1 / 1.15, e.clientX - r.left, e.clientY - r.top, p);
    else {
      const s = escalaBase(lado) * visao.z, W = atual[lado].largura;
      visao.v += e.deltaY / (W * s); visao.u += e.deltaX / (W * s); aplicar();
    }
  }, { passive: false });

  p.addEventListener("mousedown", (e) => {
    if (!atual || e.button !== 0) return;
    if (modoRegiao && lado === "figma") return iniciarRegiao(e, modoRegiao === "dinamica" ? dinamicas : regioes);
    const x0 = e.clientX, y0 = e.clientY, u0 = visao.u, v0 = visao.v;
    const s = escalaBase(lado) * visao.z, W = atual[lado].largura;
    let moveu = false;
    p.classList.add("arrastando");
    const mover = (ev) => {
      if (Math.abs(ev.clientX - x0) + Math.abs(ev.clientY - y0) > 3) moveu = true;
      visao.u = u0 - (ev.clientX - x0) / (W * s); visao.v = v0 - (ev.clientY - y0) / (W * s); aplicar();
    };
    const soltar = () => {
      p.classList.remove("arrastando"); removeEventListener("mousemove", mover); removeEventListener("mouseup", soltar);
      if (!moveu && !e.target.closest(".grupo-div")) { selecionado = null; marcarSelecao(); }
    };
    addEventListener("mousemove", mover); addEventListener("mouseup", soltar);
  });
}

// ---------- regiões desenhadas na tela do Figma ----------
// "ignorar": nada ali é comparado. "dinamica": o conteúdo é dado do cenário (pode mudar), mas cor e posição contam.
let modoRegiao = null, regioes = [], dinamicas = [], regioesMudaram = false;
function trocarModo(modo) {
  modoRegiao = modoRegiao === modo ? null : modo;
  $("#btn-regiao").classList.toggle("ligado", modoRegiao === "ignorar");
  $("#btn-dinamica").classList.toggle("ligado", modoRegiao === "dinamica");
  $("#btn-dinamica").classList.toggle("azul", modoRegiao === "dinamica");
  paineis.figma.classList.toggle("desenhar", !!modoRegiao);
  if (modoRegiao === "ignorar") toast("Arraste na tela do Figma para marcar a área a ignorar");
  if (modoRegiao === "dinamica") toast("Arraste na tela do Figma sobre o conteúdo que muda com os dados (nome, saldo, lista…)");
}
$("#btn-regiao").addEventListener("click", () => trocarModo("ignorar"));
$("#btn-dinamica").addEventListener("click", () => trocarModo("dinamica"));
function pontoImagem(e) {
  const p = paineis.figma, r = p.getBoundingClientRect(), W = atual.figma.largura, s = escalaBase("figma") * visao.z;
  return [visao.u * W + (e.clientX - r.left - p.clientWidth / 2) / s, visao.v * W + (e.clientY - r.top - p.clientHeight / 2) / s];
}
function iniciarRegiao(e, alvo) {
  const [x0, y0] = pontoImagem(e);
  const nova = [x0, y0, 0, 0];
  alvo.push(nova);
  const mover = (ev) => {
    const [x, y] = pontoImagem(ev);
    nova[0] = Math.min(x, x0); nova[1] = Math.min(y, y0); nova[2] = Math.abs(x - x0); nova[3] = Math.abs(y - y0);
    desenharRegioes();
  };
  const soltar = (ev) => {
    mover(ev);                                       // a posição em que o botão foi solto também conta
    removeEventListener("mousemove", mover); removeEventListener("mouseup", soltar);
    if (nova[2] < 6 || nova[3] < 6) alvo.pop();
    else { for (let i = 0; i < 4; i++) nova[i] = Math.round(nova[i]); regioesMudaram = true; }
    desenharRegioes();
  };
  addEventListener("mousemove", mover); addEventListener("mouseup", soltar);
}
function desenharRegioes() {
  const camada = $("#camada-regioes");
  const ret = (cls) => ([x, y, w, h]) => `<rect class="${cls}" x="${x}" y="${y}" width="${w}" height="${h}"/>`;
  if (camada) camada.innerHTML = regioes.map(ret("regiao")).join("") + dinamicas.map(ret("regiao dinamica")).join("");
  const caixa = $("#regioes");
  caixa.classList.toggle("oculto", !regioes.length && !dinamicas.length && !regioesMudaram);
  const linha = (tipo, nome) => (r, i) =>
    `<li class="${tipo}"><span>${nome} ${i + 1}: ${r[2]}×${r[3]} px em (${r[0]}, ${r[1]})</span><button data-t="${tipo}" data-i="${i}" title="Remover">${ic("fechar", 14)}</button></li>`;
  $("#regioes-lista").innerHTML = regioes.map(linha("ign", "Ignorada")).join("") + dinamicas.map(linha("din", "Dinâmica")).join("");
  $$("#regioes-lista button").forEach((b) => b.addEventListener("click", () => {
    (b.dataset.t === "din" ? dinamicas : regioes).splice(+b.dataset.i, 1); regioesMudaram = true; desenharRegioes(); }));
  $("#btn-refazer").disabled = !regioesMudaram;
}
$("#btn-refazer").addEventListener("click", async () => {
  const id = atual.id;
  await rodar(() => api(`/api/comparar/${id}/refazer`, { method: "POST", headers: { "Content-Type": "application/json" },
                                                         body: JSON.stringify({ ignorar: regioes, dinamicas }) }), "Recomparando…");
});
$("#btn-regioes-padrao").addEventListener("click", async () => {
  try {
    const c = await api("/api/config");
    await api("/api/config", { method: "PUT", headers: { "Content-Type": "application/json" },
                               body: JSON.stringify({ ...c.atual, ignorar_regioes: regioes, regioes_dinamicas: dinamicas }) });
    toast("Regiões salvas: valem para todas as comparações");
  } catch (e) { toast(e.message, true); }
});

// ---------- exportar: Atual ou Todas, e uma janela para escolher o formato ----------
const FORMATOS = {
  atual: [["html", "doc", "Página HTML", "Relatório para abrir no navegador ou imprimir"],
          ["json", "codigo", "JSON", "Resultado em dados, para outros programas ou a esteira de CI"],
          ["zip", "pasta", "Pacote ZIP", "Relatório, JSON e as duas telas marcadas em PNG"]],
  todas: [["html", "doc", "Página HTML", "Um relatório só: resumo no topo e uma seção por tela"],
          ["zip", "pasta", "Pacote ZIP", "O relatório geral e uma pasta por tela (relatório, JSON e PNGs)"]],
};
function abrirExportar(qual) {
  if (!atual) return;
  const base = qual === "atual" ? `/api/relatorio/${atual.id}` : "/api/relatorio/geral";
  $("#modal-titulo").textContent = qual === "atual" ? "Exportar relatório desta tela" : "Exportar relatório de todas as telas";
  $("#modal-sub").textContent = qual === "atual" ? semSufixo(atual.figma.nome) : `${analises.length} tela(s) analisada(s)`;
  $("#modal-opcoes").innerHTML = FORMATOS[qual].map(([fmt, icone, nome, desc]) => `
    <a class="opcao" href="${comToken(`${base}.${fmt}`)}" download>
      <span class="opcao-ic">${ic(icone, 22)}</span>
      <span class="opcao-texto"><b>${nome}</b><small>${desc}</small></span>
      <span class="opcao-ext">.${fmt}</span>
    </a>`).join("");
  $$("#modal-opcoes .opcao").forEach((a) => a.addEventListener("click", () => setTimeout(fecharExportar, 150)));
  $("#modal-exp").classList.remove("oculto");
  $("#modal-opcoes .opcao").focus();
}
function fecharExportar() { $("#modal-exp").classList.add("oculto"); }
$("#exp-atual").addEventListener("click", () => abrirExportar("atual"));
$("#exp-todas").addEventListener("click", () => abrirExportar("todas"));
$("#modal-fechar").addEventListener("click", fecharExportar);
$("#modal-exp").addEventListener("click", (e) => { if (e.target.id === "modal-exp") fecharExportar(); });
addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("#modal-exp").classList.contains("oculto")) fecharExportar(); });

// ---------- lote ----------
// Os arquivos se acumulam a cada importação (o mesmo nome substitui o anterior) e cada linha pode ser removida.
// O pareamento repete o da API (_parear): NOME_figma.* com NOME_app.*, sufixo sem diferença de maiúsculas,
// NOME igual letra por letra. Os pares aparecem antes de rodar, porque errar o nome de um arquivo é comum.
const lote = { arquivos: new Map(), resultados: {} };     // nome do arquivo → File; nome do par → resultado
let loteRodando = false;
const ladoDe = (nome) => {
  const base = nome.replace(/\.[^.]+$/, ""), lado = /_figma$/i.test(base) ? "figma" : /_app$/i.test(base) ? "app" : null;
  return lado ? { lado, chave: base.slice(0, -(lado.length + 1)) } : null;
};
function parear() {
  const mapa = new Map(), soltos = [];
  for (const f of lote.arquivos.values()) {
    const l = ladoDe(f.name);
    if (!l) { soltos.push({ nome: f.name, motivo: "o nome não termina em _figma nem em _app" }); continue; }
    mapa.set(l.chave, { ...(mapa.get(l.chave) || {}), [l.lado]: f });
  }
  const pares = [...mapa.entries()].sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0)).map(([nome, p]) => ({ nome, ...p }));
  return { pares, soltos };
}
function receberLote(lista) {
  const imagens = [...lista].filter((f) => /\.(png|jpe?g|webp)$/i.test(f.name));
  let trocados = 0;
  for (const f of imagens) {
    if (lote.arquivos.has(f.name)) trocados++;
    lote.arquivos.set(f.name, f);
    const l = ladoDe(f.name); if (l) delete lote.resultados[l.chave];   // arquivo novo: o resultado antigo não vale mais
  }
  if (trocados) toast(`${trocados} arquivo(s) com o mesmo nome substituído(s)`);
  desenharLote();
}
function removerPar(chave) {
  for (const [nome] of lote.arquivos) if (ladoDe(nome)?.chave === chave) lote.arquivos.delete(nome);
  delete lote.resultados[chave];
  desenharLote();
}
const completo = (p) => p.figma && p.app;
const pendente = (p) => completo(p) && lote.resultados[p.nome]?.estado !== "ok";
const BOTAO_X = `<button class="item-btn remover" title="Remover" aria-label="Remover">${ic("fechar", 15)}</button>`;
function desenharLote() {
  const { pares, soltos } = parear(), total = lote.arquivos.size;
  const ok = pares.filter(completo), inc = pares.filter((p) => !completo(p)), pend = pares.filter(pendente);
  $("#lote-pares").classList.toggle("oculto", !total);
  $("#btn-lote-limpar").classList.toggle("oculto", !total || loteRodando);
  $("#lote-contadores").innerHTML = `
    <div class="contador"><b>${total}</b><span>imagem(ns)</span></div>
    <div class="contador ok"><b>${ok.length}</b><span>par(es) formado(s)</span></div>
    <div class="contador ${inc.length ? "nok" : ""}"><b>${inc.length}</b><span>sem par</span></div>
    <div class="contador ${soltos.length ? "nok" : ""}"><b>${soltos.length}</b><span>fora do padrão</span></div>`;
  const arquivo = (f, lado) => f ? `<span class="arq" title="${esc(f.name)}">${esc(f.name)}</span>`
                                 : `<span class="falta">falta o ${lado}</span>`;
  $("#lote-linhas").innerHTML = pares.map((p) => {
    const r = lote.resultados[p.nome];
    const situacao = !completo(p) ? '<span class="selo aviso">não será comparada</span>'
      : !r ? '<span class="selo pronto">par formado</span>'
      : r.estado === "rodando" ? '<span class="selo rodando">comparando…</span>'
      : r.estado === "ok" ? `<span class="selo ${r.aprovado ? "ok" : "nok"}">${r.aprovado ? "APROVADO" : "REPROVADO"}</span>`
      : `<span class="selo nok" title="${esc(r.erro)}">erro</span>`;
    return `<tr class="${completo(p) ? "" : "incompleto"}" data-chave="${esc(p.nome)}">
      <td><b>${esc(p.nome)}</b></td><td>${arquivo(p.figma, "Figma")}</td><td>${arquivo(p.app, "app")}</td>
      <td>${situacao}</td><td>${r?.erros ?? ""}</td><td>${r?.avisos ?? ""}</td><td>${r?.dados ?? ""}</td>
      <td class="acoes">${r?.id ? `<button class="btn fantasma pequeno" data-id="${r.id}">Abrir</button>` : ""}
        ${r?.estado === "rodando" ? "" : BOTAO_X}</td></tr>`;
  }).join("");
  $$("#lote-linhas button[data-id]").forEach((b) => b.addEventListener("click", () => { abrirAba("visualizar"); abrirAnalise(b.dataset.id); }));
  $$("#lote-linhas .remover").forEach((b) => b.addEventListener("click", () => removerPar(b.closest("tr").dataset.chave)));
  $("#lote-soltos").innerHTML = soltos.length ? `<div class="soltos"><b>Arquivos que ficaram de fora</b>
    <ul>${soltos.map((x) => `<li data-nome="${esc(x.nome)}"><code>${esc(x.nome)}</code> — ${esc(x.motivo)} ${BOTAO_X}</li>`).join("")}</ul></div>` : "";
  $$("#lote-soltos .remover").forEach((b) => b.addEventListener("click", () => { lote.arquivos.delete(b.closest("li").dataset.nome); desenharLote(); }));

  // roda só o que ainda não tem resultado; se tudo já rodou, roda tudo de novo
  const alvo = pend.length ? pend : ok;
  $("#btn-lote").disabled = !(pronto && alvo.length) || loteRodando;
  $("#btn-lote").textContent = loteRodando ? "Comparando…" : !alvo.length ? "Rodar lote"
    : `${pend.length ? "Rodar lote" : "Rodar de novo"} (${alvo.length} par${alvo.length > 1 ? "es" : ""})`;
  const rs = ok.map((p) => lote.resultados[p.nome]).filter((r) => r?.estado === "ok");
  const aprov = rs.filter((r) => r.aprovado).length, reprov = rs.length - aprov;
  $("#lote-placar").innerHTML = rs.length ? `<span class="selo ok">${aprov} aprovada(s)</span> <span class="selo nok">${reprov} reprovada(s)</span>
    ${pend.length ? `<span class="fraco">${pend.length} aguardando</span>` : ""}` : "";
}
$("#lote-arquivos").addEventListener("change", (e) => { receberLote(e.target.files); e.target.value = ""; });
$("#lote-pasta").addEventListener("change", (e) => { receberLote(e.target.files); e.target.value = ""; });
$("#btn-lote-limpar").addEventListener("click", () => {
  lote.arquivos.clear(); lote.resultados = {}; $("#lote-barra-caixa").classList.add("oculto");
  desenharLote();
});
const zona = $("#lote-soltar");
zona.addEventListener("dragover", (e) => { e.preventDefault(); zona.classList.add("sobre"); });
zona.addEventListener("dragleave", () => zona.classList.remove("sobre"));
zona.addEventListener("drop", async (e) => {
  e.preventDefault(); zona.classList.remove("sobre");
  const itens = [...e.dataTransfer.items].map((i) => i.webkitGetAsEntry && i.webkitGetAsEntry()).filter(Boolean);
  const arquivos = [];
  async function ler(entrada) {
    if (entrada.isFile) arquivos.push(await new Promise((ok) => entrada.file(ok)));
    else if (entrada.isDirectory) {
      const leitor = entrada.createReader();
      let parte; do { parte = await new Promise((ok) => leitor.readEntries(ok)); for (const x of parte) await ler(x); } while (parte.length);
    }
  }
  for (const it of itens) await ler(it);
  receberLote(arquivos.length ? arquivos : e.dataTransfer.files);
});
$("#btn-lote").addEventListener("click", async () => {
  const { pares } = parear(), pend = pares.filter(pendente), alvo = pend.length ? pend : pares.filter(completo);
  const fd = new FormData();
  for (const p of alvo) { fd.append("arquivos", p.figma, p.figma.name); fd.append("arquivos", p.app, p.app.name); }
  loteRodando = true;
  for (const p of alvo) lote.resultados[p.nome] = { estado: "rodando" };
  desenharLote();
  try {
    const { id, total } = await api("/api/lote", { method: "POST", body: fd });
    $("#lote-barra").style.width = "0"; $("#lote-barra-caixa").classList.remove("oculto");
    acompanharLote(id, total);
  } catch (e) {
    toast(e.message, true); loteRodando = false;
    for (const p of alvo) delete lote.resultados[p.nome];
    desenharLote();
  }
});
async function acompanharLote(id, total) {
  let l;
  try { l = await api(`/api/lote/${id}`); }
  catch (e) { toast(e.message, true); loteRodando = false; desenharLote(); return; }
  const feitos = l.itens.filter((i) => i.estado !== "rodando").length;
  $("#lote-barra").style.width = (100 * feitos / total) + "%";
  for (const i of l.itens) if (lote.resultados[i.nome]) lote.resultados[i.nome] = i;   // linha removida no meio: ignora
  if (l.fim) loteRodando = false;
  desenharLote();
  if (!l.fim) setTimeout(() => acompanharLote(id, total), 600);
  else atualizarSeletor(atual?.id);
}

// ---------- configurações ----------
const CAMPOS = [
  ["Tolerâncias", [
    ["tolerancias.posicao_px", "Deslocamento máximo (px)", "Componente que andou mais que isso reprova."],
    ["tolerancias.tamanho_pct", "Diferença de tamanho (%)", "Maior ou menor que isso, em relação ao Figma, reprova."],
    ["tolerancias.cor_deltaE", "Diferença de cor (ΔE)", "ΔE 2–3 mal se percebe; acima de 6 é visível."],
    ["tolerancias.semelhanca_min", "Semelhança mínima (0–1)", "Abaixo disso o conteúdo é considerado diferente."]]],
  ["Texto", [
    ["texto.comparar", "Comparar textos (OCR)", "Lê os textos que mudaram e compara Figma × app.", "bool"],
    ["texto.ignorar_maiusculas", "Ignorar maiúsculas", "“Entrar” e “ENTRAR” contam como iguais.", "bool"],
    ["texto.confianca_min", "Confiança mínima da leitura", "Leitura menos confiável que isso não reprova."]]],
  ["Dados do cenário", [
    ["dinamico.ativo", "Separar erro de dado do cenário", "Nome, e-mail, valores e itens de lista diferentes do Figma não reprovam (o estilo continua sendo conferido).", "bool"],
    ["dinamico.textos", "Textos de dados", "Reconhece e-mail, valores, datas, horas, telefones, números e nomes próprios.", "bool"],
    ["dinamico.listas", "Listas com outros itens", "Confere só a estrutura das linhas (ícone, alinhamento, tamanho do texto).", "bool"],
    ["dinamico.tamanho_letra_pct", "Diferença de tamanho da letra (%)", "Dado com letra maior ou menor que isso reprova."],
    ["dinamico.alinhamento_px", "Alinhamento do dado (px)", "Dado desalinhado mais que isso reprova."]]],
  ["Seções deslocadas", [
    ["secao.min_componentes", "Componentes para formar seção", "Quantos componentes andando juntos viram uma seção."],
    ["secao.aviso_ate_px", "Só aviso até (px)", "Seção deslocada até esse valor é aviso, não reprova."]]],
  ["Barra de status e detecção", [
    ["barra_status.figma", "Barra de status do Figma (fração)", "Parte do topo ignorada (0,055 = 5,5% da altura)."],
    ["barra_status.app", "Barra de status do app (fração)", "Prints Android costumam ter 0,03–0,04."],
    ["conf_minima", "Confiança mínima do detector", "Detecções abaixo disso são descartadas."]]],
];
let configAtual = null;
const pegar = (o, c) => c.split(".").reduce((a, k) => (a ? a[k] : undefined), o);
const por = (o, c, v) => { const k = c.split("."); k.slice(0, -1).reduce((a, x) => (a[x] ??= {}), o)[k.at(-1)] = v; };
async function carregarConfig() {
  try {
    const c = await api("/api/config"); configAtual = c.atual;
    $("#form-config").innerHTML = CAMPOS.map(([grupo, campos]) => `<fieldset><legend>${grupo}</legend>${campos.map(([ch, rot, aj, tipo]) => {
      const v = pegar(c.atual, ch), p = pegar(c.padrao, ch), id = "cfg-" + ch.replaceAll(".", "-");
      return `<div class="campo"><label for="${id}">${rot}</label>${tipo === "bool"
        ? `<input type="checkbox" id="${id}" data-ch="${ch}" ${v ? "checked" : ""}>`
        : `<input type="number" step="any" id="${id}" data-ch="${ch}" value="${v ?? ""}">`}
        <small>${aj} Padrão: ${tipo === "bool" ? (p ? "sim" : "não") : p}.</small></div>`; }).join("")}</fieldset>`).join("");
    $("#config-msg").textContent = "";
  } catch (e) { toast(e.message, true); }
}
$("#btn-salvar-config").addEventListener("click", async () => {
  const novo = structuredClone(configAtual);
  $$("#form-config [data-ch]").forEach((i) => por(novo, i.dataset.ch, i.type === "checkbox" ? i.checked : parseFloat(i.value)));
  try { await api("/api/config", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(novo) });
        $("#config-msg").textContent = "Salvo ✓"; configAtual = novo; }
  catch (e) { toast(e.message, true); }
});
$("#btn-padrao-config").addEventListener("click", async () => {
  if (!confirm("Voltar todas as configurações para o padrão?")) return;
  await api("/api/config", { method: "DELETE" }); await carregarConfig(); $("#config-msg").textContent = "Padrão restaurado ✓";
});

verificarEstado();
