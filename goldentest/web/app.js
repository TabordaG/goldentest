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

const CORES = { removido: "#dc2828", novo: "#a03cc8", deslocado: "#ff8c00", secao_deslocada: "#e0a800", tamanho: "#0078dc",
                cor: "#dc00a0", conteudo: "#6e9600", texto: "#5a5a5a", estilo: "#d2691e", estrutura: "#a0143c",
                dado: "#8a96a3" };
const ROTULOS = { removido: "Removido", novo: "Novo", deslocado: "Deslocado", secao_deslocada: "Seção deslocada",
                  tamanho: "Tamanho", cor: "Cor", conteudo: "Conteúdo", texto: "Texto", estilo: "Estilo do dado",
                  estrutura: "Estrutura da lista", dado: "Dado do cenário" };
const CHIP = { erro: "reprova", aviso: "aviso", info: "dado" };

// ---------- abas ----------
$$(".aba").forEach((b) => b.addEventListener("click", () => abrirAba(b.dataset.aba)));
function abrirAba(nome) {
  $$(".aba").forEach((b) => b.classList.toggle("ativa", b.dataset.aba === nome));
  $$(".aba-conteudo").forEach((m) => m.classList.toggle("oculto", m.id !== "aba-" + nome));
  if (nome === "comparar") ajustar();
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
  atualizarBotao();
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
  await rodar(() => api("/api/comparar", { method: "POST", body: fd }));
});
$("#btn-exemplo").addEventListener("click", () => verExemplo());
async function verExemplo() {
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

// ---------- resultado ----------
let atual = null, selecionado = null;
const visao = { z: 1, u: 0.5, v: 0 };              // zoom (1 = largura do painel) e centro, em frações da largura da imagem
const paineis = { figma: $("#painel-figma"), app: $("#painel-app") };

function mostrar(r) {
  atual = r; selecionado = null;
  regioes = r.ignorar.map((x) => [...x]); dinamicas = (r.dinamicas || []).map((x) => [...x]); regioesMudaram = false;
  $("#vazio").classList.add("oculto");
  $("#visores").classList.remove("oculto"); $("#lateral").classList.remove("oculto");

  const v = $("#veredito");
  v.className = "veredito " + (r.aprovado ? "ok" : "nok");
  v.innerHTML = `<div class="titulo">${r.aprovado ? "✔ APROVADO" : "✘ REPROVADO"}</div>
    <div class="sub">${r.erros} erro(s) · ${r.avisos} aviso(s) · ${r.dados ?? 0} dado(s) do cenário · ${r.info.tempo_s ?? "?"} s</div>
    <div class="sub" title="${esc(r.figma.nome)} × ${esc(r.app.nome)}">${esc(r.figma.nome)} × ${esc(r.app.nome)}</div>`;

  const item = (d) => `
    <li data-n="${d.numero}">
      <span class="num" style="background:${CORES[d.tipo] || "#666"}">${d.numero}</span>
      <div><div class="item-tipo" style="color:${CORES[d.tipo] || "#666"}">${ROTULOS[d.tipo] || d.tipo}
        <span class="chip ${d.severidade}">${CHIP[d.severidade] || d.severidade}</span></div>
        <div class="item-desc">${esc(d.descricao)}</div></div>
    </li>`;
  const problemas = r.divergencias.filter((d) => d.severidade !== "info"), dados = r.divergencias.filter((d) => d.severidade === "info");
  $("#lista").innerHTML = problemas.length ? problemas.map(item).join("")
    : `<li class="vazia">Nenhum erro: a tela do app segue o Figma${dados.length ? " (só mudaram dados do cenário)" : ""}.</li>`;
  $("#lista-dados").innerHTML = dados.map(item).join("");
  $("#titulo-dados").classList.toggle("oculto", !dados.length);
  $$("#lista li[data-n], #lista-dados li[data-n]").forEach((li) => li.addEventListener("click", () => selecionar(+li.dataset.n, true)));

  for (const fmt of ["html", "json", "zip"]) $("#exp-" + fmt).href = comToken(`/api/relatorio/${r.id}.${fmt}`);

  let carregadas = 0;
  for (const lado of ["figma", "app"]) {
    const img = $("img", paineis[lado]);
    img.onload = () => { if (++carregadas === 2) { ajustar(); desenhar(); } };
    img.src = comToken(`/api/imagem/${r.id}/${lado}`);
  }
  desenharRegioes();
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

function selecionar(n, focar) {
  selecionado = selecionado === n && !focar ? null : n;
  marcarSelecao();
  if (selecionado == null) return;
  const li = $(`li[data-n="${n}"]`); li && li.scrollIntoView({ block: "nearest", behavior: "smooth" });
  if (focar) {
    const d = atual.divergencias.find((x) => x.numero === n);
    const lado = caixaDe(d, "figma") ? "figma" : "app", [x, y, w, h] = caixaDe(d, lado), W = atual[lado].largura;
    visao.z = Math.min(5, Math.max(1.4, 0.45 / Math.max(w / W, 0.02)));
    visao.u = (x + w / 2) / W; visao.v = (y + h / 2) / W;
    aplicar(true);
  }
}
function marcarSelecao() {
  $$("#lista li[data-n], #lista-dados li[data-n]").forEach((li) => li.classList.toggle("sel", +li.dataset.n === selecionado));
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
function ajustar() {                               // a tela inteira cabe no painel
  if (!atual) return;
  const p = paineis.figma, W = atual.figma.largura, H = atual.figma.altura;
  const margem = 0.94;
  visao.z = Math.min(1, (p.clientHeight * margem) / (H * escalaBase("figma")));
  visao.u = 0.5; visao.v = H / (2 * W);
  aplicar();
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
$("#zoom-ajustar").addEventListener("click", ajustar);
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
    `<li class="${tipo}"><span>${nome} ${i + 1}: ${r[2]}×${r[3]} px em (${r[0]}, ${r[1]})</span><button data-t="${tipo}" data-i="${i}" title="Remover">✕</button></li>`;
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

// ---------- lote ----------
let loteArquivos = [];
function receberLote(lista) {
  loteArquivos = [...lista].filter((f) => /\.(png|jpe?g|webp)$/i.test(f.name));
  const nomes = loteArquivos.map((f) => f.name.replace(/\.[^.]+$/, ""));
  const pares = new Set(nomes.filter((n) => /_figma$/i.test(n)).map((n) => n.replace(/_figma$/i, ""))
    .filter((b) => nomes.some((n) => n.toLowerCase() === (b + "_app").toLowerCase())));
  $("#lote-resumo").textContent = `${loteArquivos.length} imagem(ns) · ${pares.size} par(es) encontrados`;
  $("#btn-lote").disabled = !(pronto && pares.size);
}
$("#lote-arquivos").addEventListener("change", (e) => receberLote(e.target.files));
$("#lote-pasta").addEventListener("change", (e) => receberLote(e.target.files));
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
      let lote; do { lote = await new Promise((ok) => leitor.readEntries(ok)); for (const x of lote) await ler(x); } while (lote.length);
    }
  }
  for (const it of itens) await ler(it);
  receberLote(arquivos.length ? arquivos : e.dataTransfer.files);
});
$("#btn-lote").addEventListener("click", async () => {
  const fd = new FormData();
  loteArquivos.forEach((f) => fd.append("arquivos", f, f.name));
  $("#btn-lote").disabled = true;
  try {
    const { id, total } = await api("/api/lote", { method: "POST", body: fd });
    $("#lote-resultado").classList.remove("oculto");
    acompanharLote(id, total);
  } catch (e) { toast(e.message, true); $("#btn-lote").disabled = false; }
});
async function acompanharLote(id, total) {
  const l = await api(`/api/lote/${id}`);
  const feitos = l.itens.filter((i) => i.estado !== "rodando").length;
  $("#lote-barra").style.width = (100 * feitos / total) + "%";
  const ok = l.itens.filter((i) => i.aprovado === true).length, nok = l.itens.filter((i) => i.aprovado === false).length;
  $("#lote-placar").innerHTML = `<span class="selo ok">${ok} aprovada(s)</span> <span class="selo nok">${nok} reprovada(s)</span> <span class="fraco">${feitos}/${total}</span>`;
  $("#lote-linhas").innerHTML = l.itens.map((i) => `<tr>
    <td><b>${esc(i.nome)}</b></td>
    <td>${i.estado === "rodando" ? '<span class="selo rodando">comparando…</span>'
        : i.estado === "ok" ? `<span class="selo ${i.aprovado ? "ok" : "nok"}">${i.aprovado ? "APROVADO" : "REPROVADO"}</span>`
        : `<span class="selo nok">${esc(i.erro)}</span>`}</td>
    <td>${i.erros ?? ""}</td><td>${i.avisos ?? ""}</td><td>${i.dados ?? ""}</td>
    <td>${i.id ? `<button class="btn fantasma pequeno" data-id="${i.id}">Abrir</button>` : ""}</td></tr>`).join("");
  $$("#lote-linhas button").forEach((b) => b.addEventListener("click", async () => {
    abrirAba("comparar"); $("#aviso-exemplo").classList.add("oculto");
    await rodar(() => api(`/api/comparar/${b.dataset.id}`), "Abrindo…");
  }));
  if (!l.fim) setTimeout(() => acompanharLote(id, total), 600);
  else $("#btn-lote").disabled = false;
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
