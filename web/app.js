"use strict";
const $ = id => document.getElementById(id), qs = (s, r = document) => r.querySelector(s), todos = (s, r = document) => [...r.querySelectorAll(s)];
const pref = (k, v) => v === undefined ? JSON.parse(localStorage.getItem(k) ?? "null") : localStorage.setItem(k, JSON.stringify(v));
const espera = ms => new Promise(ok => setTimeout(ok, ms));
let est = null, gravacao = null, conversa = null, anexos = [], fase = "parado", geracao = 0;

async function api(rota, corpo) {
  const r = await fetch("/api/" + rota, {method: corpo ? "POST" : "GET", headers: {"X-Braz": SENHA, "Content-Type": "application/json"}, body: corpo && JSON.stringify(corpo)});
  const j = await r.json();
  if (r.status === 403) location.reload();
  if (!r.ok) throw new Error(j.erro || "Falha.");
  return j;
}
function cria(tag, props = {}, ...filhos) { const e = Object.assign(document.createElement(tag), props); e.append(...filhos); return e; }

/* ---------- ícones ---------- */
const D = {inicio: "M4 11l8-7 8 7v8a1 1 0 0 1-1 1h-5v-6h-4v6H5a1 1 0 0 1-1-1z", conversa: "M5 5h14a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1h-8l-5 4v-4H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z", memoria: "M12 5a3 3 0 0 0-5.6 1.4A3.4 3.4 0 0 0 5 12a3.4 3.4 0 0 0 2 5.4A3 3 0 0 0 12 19zm0 0a3 3 0 0 1 5.6 1.4A3.4 3.4 0 0 1 19 12a3.4 3.4 0 0 1-2 5.4A3 3 0 0 1 12 19", tarefas: "M10 6h10M10 12h10M10 18h10M4 6l1 1 2-2M4 12l1 1 2-2M4 18l1 1 2-2", lembretes: "M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 21h4", habitos: "M12 3c1 4 6 6 6 11a6 6 0 0 1-12 0c0-2 1-3 2-4 0 2 1 3 2 3 1-3 0-6 2-10z", timers: "M12 21a8 8 0 1 0 0-16 8 8 0 0 0 0 16zM12 9v4l3 2M9 2h6", copiados: "M9 9h10v11H9zM15 9V4H5v11h4", rotinas: "M13 3L5 14h6l-1 7 8-11h-6z", pc: "M4 5h16v11H4zM9 20h6M12 16v4", gravar: "M4 6h12v12H4zM16 11l5-3v8l-5-3M10 10v4M8 12h4", modo: "M4 10v4M8 6v12M12 3v18M16 7v10M20 10v4", ajustes: "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1", conexoes: "M10 14a4 4 0 0 0 6 0l3-3a4 4 0 0 0-6-6l-1 1M14 10a4 4 0 0 0-6 0l-3 3a4 4 0 0 0 6 6l1-1", x: "M6 6l12 12M18 6L6 18", expande: "M14 4h6v6M20 4l-7 7M10 20H4v-6M4 20l7-7", recolhe: "M20 10h-6V4M14 10l7-7M4 14h6v6M10 14l-7 7", cala: "M7 7h10v10H7z", olho: "M3 3l18 18M10 6a9 9 0 0 1 11 6 13 13 0 0 1-2.500 3.500M6.500 7.500A13 13 0 0 0 3 12a9.500 9.500 0 0 0 13 4.800M10 10.500a2.500 2.500 0 0 0 3.500 3.500", clipe: "M20 11.500 12 19.400a5 5 0 0 1-7-7l8.300-8.300a3.400 3.400 0 0 1 4.800 4.800l-8.200 8.200a1.700 1.700 0 0 1-2.400-2.400l7.500-7.500", manda: "M4 12l16-8-6 16-3-7z", mic: "M12 15a3 3 0 0 0 3-3V6a3 3 0 0 0-6 0v6a3 3 0 0 0 3 3zM6 11a6 6 0 0 0 12 0M12 17v4", toca: "M8 5l11 7-11 7z", pausa: "M8 5v14M16 5v14", ant: "M19 5L9 12l10 7zM5 5v14", robo: "M5 9h14a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2zM12 9V5M9 13v3M15 13v3M12 5a1 1 0 1 0 0-2 1 1 0 0 0 0 2", funcoes: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM16.500 13v7M13 16.500h7", copia: "M9 9h10v11H9zM15 9V4H5v11h4", prox: "M5 5l10 7-10 7zM19 5v14"};
function icone(n) {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg"), p = document.createElementNS(s.namespaceURI, "path");
  s.setAttribute("viewBox", "0 0 24 24"); s.setAttribute("class", "i"); s.setAttribute("aria-hidden", "true"); p.setAttribute("d", D[n]); s.append(p);
  return s;
}
const por = (alvo, n, fazer) => todos(alvo).forEach(b => { b.replaceChildren(icone(n)); if (fazer) b.onclick = fazer; });
function ceu(tipo) { // desenhos do tempo
  const nuvem = '<path d="M14 34a8 8 0 0 1 1-16 11 11 0 0 1 21 3 7 7 0 0 1-1 13z" fill="#dfe3ea"/>', sol = (x, y, r) => `<circle cx="${x}" cy="${y}" r="${r}" fill="#ffc93c"/>`;
  const gotas = '<path d="M17 38l-2 5M25 38l-2 5M33 38l-2 5" stroke="#38c6f4" stroke-width="3" stroke-linecap="round"/>';
  const d = {sol: sol(24, 24, 12) + '<path d="M24 4v4M24 40v4M4 24h4M40 24h4M10 10l3 3M35 35l3 3M10 38l3-3M35 13l3-3" stroke="#ffc93c" stroke-width="3" stroke-linecap="round"/>', parcial: sol(33, 15, 9) + nuvem, nuvem, chuva: nuvem + gotas, raio: nuvem + '<path d="M26 32l-5 7h5l-2 6" stroke="#ffc93c" stroke-width="3" fill="none"/>', neve: nuvem + '<path d="M17 40v.1M25 43v.1M33 40v.1" stroke="#fff" stroke-width="4" stroke-linecap="round"/>', nevoa: nuvem + '<path d="M10 39h28M14 44h20" stroke="#9fa6b2" stroke-width="3" stroke-linecap="round"/>'}[tipo];
  const t = document.createElement("template"); t.innerHTML = `<svg class="ceu" viewBox="0 0 48 48" aria-hidden="true">${d}</svg>`;
  return t.content.firstChild;
}

/* ---------- forma da ilha ---------- */
const naJanela = location.search.includes("j="); // aberto em um navegador comum, não mexe na ilha
let atual = "", aberto = false, abaAberta = false, relogioCartao = 0, ultimaForma = "";
const FORMAS = {vRepouso: [146, 38, 19], vFala: [440, 46, 23], vMusica: [430, 92, 30], vMini: [430, 40, 20], vRelogio: [370, 112, 32], vClima: [560, 206, 34], vNoticias: [760, 292, 36], vTimer: [370, 116, 32], vTarefas: [440, 200, 30], vAviso: [480, 96, 30], vPedido: [560, 300, 32], vDado: [440, 124, 32], vArquivos: [520, 200, 30], vImagem: [380, 410, 30], vGrava: [310, 42, 21], painel: [1140, 750, 34]};
function mostrar(v, largura, altura) {
  if (est) $("aba").hidden = !est.tarefas.some(t => !t.feita) || pref("verAba") === false || aberto && innerWidth < 1810;
  const [l, a, r] = FORMAS[v], i = $("ilha");
  if (v !== atual) todos(".v").forEach(e => { const on = e.id === v; e.classList.toggle("on", on); e.inert = !on; });
  atual = v;
  i.style.width = Math.min(largura || l, innerWidth - 20) + "px";
  i.style.height = Math.min(altura || a, innerHeight - 20) + "px";
  i.style.borderRadius = r + "px";
  moldar();
  if (v === "painel") animar();
}
function moldar(focar) {
  if (!est?.ilha || !naJanela || !FORMAS[atual]) return;
  const d = devicePixelRatio, some = atual === "vRepouso" && pref("sumir");
  const cx = (e, r) => { const b = e.getBoundingClientRect(); return [b.x * d, b.y * d, b.width * d, b.height * d, r * d]; };
  const cartoes = [some ? [innerWidth * d / 2, 0, 0, 0, 0] : cx($("ilha"), FORMAS[atual][2])];
  if (gravacao?.esconde) cartoes[0] = [innerWidth * d / 2, 0, 0, 0, 0];
  const cores = [atual === "painel" ? ["07070b", "07070b", "28160f", "07070b"] : Array(4).fill("07070b")];
  if (!$("aba").hidden && !gravacao?.esconde) {
    const c = cx($("aba"), 4); // a curva cabe na faixa amarela
    c[2] += 12 * d; // passa da beira da tela, para só o lado esquerdo ser curvo
    cartoes.push(c); cores.push(["ffc93c", "16161c", "16161c", "ffc93c"]);
  }
  const forma = JSON.stringify(cartoes);
  if (forma === ultimaForma && !focar) return;
  ultimaForma = forma;
  api("ilha", {cartoes, cores, focar: !!focar}).catch(() => {});
}
addEventListener("resize", () => { if (aberto) mostrar("painel"); else moldar(); });

/* O que fica à mostra quando nada está acontecendo. */
function repousar() {
  clearTimeout(relogioCartao); relogioCartao = 0;
  if (aberto) return mostrar("painel");
  if (gravacao) return mostrar("vGrava");
  mostrar(est?.musica?.tocando ? "vMini" : "vRepouso", est?.timers?.length && !est.musica?.tocando ? 196 : 0);
}
function porUmTempo(ms) { clearTimeout(relogioCartao); relogioCartao = setTimeout(repousar, ms); }
function falaNaIlha(classe, texto) {
  const v = $("vFala"), dito = qs(".dito", v);
  dito.textContent = texto;
  const longa = classe === "falando" && texto.length > 42;
  v.className = `v fila ${v.classList.contains("on") ? "on" : ""} ${classe}${longa ? " alta" : ""}`;
  dito.classList.toggle("corta", !longa);
  if (aberto) return;
  const l = longa ? (texto.length > 150 ? 620 : 520) : texto.length > 26 && classe !== "falando" ? 600 : 0;
  if (longa) $("ilha").style.width = l + "px";
  mostrar("vFala", l, longa ? Math.min(250, dito.scrollHeight + 28) : 0);
}

/* ---------- cartões ---------- */
function relogio() {
  const d = new Date();
  $("cDia").textContent = d.toLocaleDateString("pt-BR", {weekday: "long"});
  $("cHora").textContent = hhmm(d);
  $("cData").textContent = d.toLocaleDateString("pt-BR", {day: "numeric", month: "long", year: "numeric"});
  const [h, m, s] = qs(".relogio").children;
  h.style.transform = `rotate(${d.getHours() % 12 * 30 + d.getMinutes() / 2}deg)`; m.style.transform = `rotate(${d.getMinutes() * 6}deg)`; s.style.transform = `rotate(${d.getSeconds() * 6}deg)`;
}
const hhmm = d => d.toLocaleTimeString("pt-BR", {hour: "2-digit", minute: "2-digit"});
let brasil = null;
async function mapa(c) {
  brasil ||= fetch("/brasil.json").then(r => r.json()).catch(() => ({features: []}));
  const L = 560, A = 206, alcance = 5.2, k = A / alcance, px = lon => L * .5 + (lon - c.lon) * k, py = lat => A * .46 - (lat - c.lat) * k * 1.04;
  let d = "";
  for (let i = 0; i <= 14; i++) d += `<path d="M${i * 40} 0V${A}M0 ${i * 40}H${L}" stroke="#ffffff0c"/>`;
  for (const f of (await brasil).features) {
    const partes = f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates;
    const linha = partes.flat().map(a => "M" + a.map(([x, y]) => `${px(x).toFixed(1)} ${py(y).toFixed(1)}`).join("L") + "Z").join("");
    d += `<path d="${linha}" fill="${+f.properties.codarea === c.uf ? "#34373e" : "#24262b"}" stroke="#565a63" stroke-width=".8"/>`;
  }
  qs("#vClima .mapa").innerHTML = d + `<circle cx="${px(c.lon)}" cy="${py(c.lat)}" r="13" fill="#ff7d4733"/><circle cx="${px(c.lon)}" cy="${py(c.lat)}" r="5" fill="#ff7d47"/>`;
}
async function cartaoClima(c) {
  const v = $("vClima"), g = geracao;
  await mapa(c);
  $("kLocal").textContent = $("kCidade").textContent = [c.cidade, c.estado].filter(Boolean).join(", ");
  $("kAgora").textContent = `${c.graus}° · 💧 ${c.chuva}%`;
  $("kIcone").replaceChildren(ceu(c.icone)); $("kCeu").textContent = c.ceu;
  $("kExtremos").textContent = `Máx ${c.max}° · Mín ${c.min}°`; $("kChuva").textContent = `💧 Chuva ${c.chuva}% · Sensação ${c.sensacao}°`;
  $("kHoras").replaceChildren(...c.horas.map(h => cria("div", {}, cria("span", {className: "suave", textContent: h.hora}), ceu(h.icone), cria("b", {textContent: h.graus + "°"}), cria("small", {textContent: h.chuva + "%"}))));
  v.classList.remove("pronto"); v.classList.add("varrendo");
  mostrar("vClima");
  await espera(3100);
  if (g !== geracao) return;
  v.classList.remove("varrendo"); v.classList.add("pronto");
  for (let i = 1; i <= 14; i++) { $("kGraus").textContent = Math.round(c.graus * (1 - (1 - i / 14) ** 3)); await espera(35); }
}
let jornal = null;
const foto = (e, n) => { e.style.backgroundImage = n.foto ? `url("${encodeURI(n.foto)}")` : ""; e.textContent = n.foto ? "" : "g1"; };
function pintaNoticia() {
  const {lista, i} = jornal, n = lista[i], fim = !n;
  $("vNoticias").classList.toggle("resumo", fim);
  if (fim) {
    $("nFoto").style.backgroundImage = ""; $("nFoto").textContent = "🗞️";
    $("nRot").textContent = "Resumo de hoje"; $("nTitulo").textContent = `${lista.length} notícias${est.nome ? " para " + est.nome : ""}`;
  } else {
    foto($("nFoto"), n); $("nRot").textContent = `g1 · ${i + 1} de ${lista.length}`; $("nTitulo").textContent = n.titulo; $("nResumo").textContent = n.resumo;
  }
  $("nMinis").replaceChildren(...lista.map((x, k) => { const f = cria("span", {className: "f"}); foto(f, x); return cria("button", {title: x.titulo, className: k === i ? "on" : k < i ? "lida" : "", onclick: () => noticia(k)}, f, cria("b", {textContent: x.titulo})); }));
  mostrar("vNoticias", 0, fim ? 158 : 0);
}
function noticia(i) {
  if (!jornal) return;
  jornal.i = i; clearTimeout(relogioCartao);
  pintaNoticia();
  const n = jornal.lista[i], minha = jornal;
  if (!n) { calar(); jornal = null; return porUmTempo(5000); }
  dizer(`${n.titulo}. ${n.resumo}`, () => { if (jornal === minha && minha.i === i) noticia(i + 1); }, true);
}
function pintaMusica() {
  const m = est?.musica;
  todos(".mTitulo").forEach(e => { e.textContent = m ? m.titulo : "Nada tocando"; });
  todos(".mArtista").forEach(e => { e.textContent = m ? m.artista : "Peça: “toca” e o nome da música"; });
  todos("#vMusica .capa,#vMini .capa,#tocando .capa").forEach(e => { e.style.backgroundImage = m?.capa ? `url("${m.capa}")` : ""; e.replaceChildren(...(m?.capa ? [] : [icone("toca")])); });
  ["vMusica", "vMini", "tocando"].forEach(v => $(v).classList.toggle("parada", !m?.tocando));
  todos(".pausa").forEach(b => b.replaceChildren(icone(m?.tocando ? "pausa" : "toca")));
  pintaQuadros();
}
function cartaoTimer() {
  const t = est.timers[0];
  if (!t) return repousar();
  const falta = Math.max(0, new Date(t.fim) - Date.now()) / 1000;
  $("tNome").textContent = t.texto || "Timer"; $("tResta").textContent = contagem(falta); $("tBarra").style.width = (1 - falta / t.total) * 100 + "%";
}
const contagem = s => { s = Math.ceil(s); const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, x = n => String(n).padStart(2, "0"); return (h ? h + ":" : "") + x(m) + ":" + x(s % 60); };
function cartaoTarefas() {
  const p = est.tarefas.filter(t => !t.feita);
  $("tfTopo").textContent = `Tarefas (${p.length} ${p.length === 1 ? "pendente" : "pendentes"})`;
  $("tfLista").replaceChildren(...p.slice(0, 5).map(linhaTarefa));
  mostrar("vTarefas", 0, Math.min(5, p.length) * 58 + 58);
}
/* Mostra o cartão pedido pela resposta. Devolve false se for só texto. */
function cartao(c) {
  if (!c) return false;
  if (c.tipo === "painel") { abrir(c.secao); return true; }
  if (aberto && ["clima", "noticias", "arquivos"].includes(c.tipo)) aberto = false;
  if (aberto) return false;
  if (c.tipo === "relogio") { relogio(); mostrar("vRelogio"); }
  else if (c.tipo === "clima") cartaoClima(c.clima);
  else if (c.tipo === "musica") { est.musica = c.musica; pintaMusica(); mostrar("vMusica"); }
  else if (c.tipo === "timer") { cartaoTimer(); mostrar("vTimer"); }
  else if (c.tipo === "tarefas") cartaoTarefas();
  else if (c.tipo === "dado") {
    $("dIcone").textContent = c.icone; $("dRot").textContent = c.rotulo; $("dGrande").textContent = c.grande; $("dSub").textContent = curta(c.sub);
    $("dGrande").classList.toggle("frase", c.grande.length > 16);
    $("ilha").style.width = "440px"; mostrar("vDado", 0, Math.min(300, Math.max(124, $("dGrande").scrollHeight + 82)));
  } else if (c.tipo === "arquivos") {
    $("arLista").replaceChildren(...c.arquivos.map((a, i) => cria("button", {className: "it", onclick: tenta(async () => { const r = await api("abrir", {achado: i}); situar(r.resposta); repousar(); })}, cria("span", {textContent: "📄"}), duas(a.nome, a.pasta))));
    mostrar("vArquivos", 0, c.arquivos.length * 66 + 52);
  }
  else if (c.tipo === "imagem") { $("iFoto").src = c.src; $("iFoto").alt = $("iNome").textContent = c.nome; mostrar("vImagem"); }
  else return false;
  return true;
}
$("iAbrir").onclick = () => api("abrir", {achado: 0}).catch(() => {});

/* ---------- painel ---------- */
const SECOES = {inicio: "Início", conversa: "Conversa", memoria: "Memória", tarefas: "Tarefas", lembretes: "Lembretes", habitos: "Hábitos", timers: "Timers", copiados: "Copiados", rotinas: "Rotinas", funcoes: "Funções", conexoes: "Conexões", robo: "Meu Kon", pc: "Meu PC", gravar: "Gravar tela", modo: "Modo K.O.N.", ajustes: "Configurações"};
const SUB = {inicio: "Escreva, fale ou aperte Ctrl+Alt+B em qualquer programa", conversa: "Tudo o que vocês conversaram", memoria: "O que o Kon sabe sobre você", tarefas: "Cada tarefa feita vale 10 pontos", lembretes: "Avisos com hora marcada", habitos: "Cada dia cumprido vale 5 pontos", timers: "Contagens regressivas", copiados: "Sua gaveta de arquivos e os textos que você copiou", rotinas: "Diga o nome da rotina e o Kon faz tudo em ordem", funcoes: "Tudo o que você pode pedir", conexoes: "Ligue o Kon ao celular, ao WhatsApp e a outros serviços", robo: "As mudanças aparecem na hora no topo da tela", pc: "Uma olhada geral, sem mudar nada", gravar: "Os vídeos ficam em Vídeos, na pasta Kon", modo: "Toque na onda e fale", ajustes: ""};
/* O menu: Início e Conversa ficam soltos; o resto mora em setores que abrem para baixo, um por vez. */
const SETORES = {dia: ["Meu dia", ["tarefas", "lembretes", "habitos", "timers"]], guardados: ["Guardados", ["memoria", "copiados"]], automacoes: ["Automações", ["rotinas", "funcoes", "conexoes"]], computador: ["Computador", ["pc", "gravar"]], personalizar: ["Personalizar", ["robo", "modo"]]};
Object.assign(D, {dia: "M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM12 2.500v2M12 19.500v2M2.500 12h2M19.500 12h2M5.300 5.300l1.400 1.400M17.300 17.300l1.400 1.400M5.300 18.700l1.400-1.400M17.300 6.700l1.400-1.400", guardados: "M4 4h16v5H4zM5.500 9v11h13V9M10 13h4", automacoes: "M17 3l3 3-3 3M20 6H8a4 4 0 0 0-4 4v1M7 21l-3-3 3-3M4 18h12a4 4 0 0 0 4-4v-1", computador: "M6 5h12v10H6zM3 19h18", personalizar: "M4 7h9M17 7h3M4 17h3M11 17h9M15 9a2 2 0 1 0 0-4 2 2 0 0 0 0 4zM9 19a2 2 0 1 0 0-4 2 2 0 0 0 0 4z", seta: "M9.500 6l6 6-6 6"});
let secao = "inicio", setor = pref("setor");
const setorDe = s => Object.keys(SETORES).find(k => SETORES[k][1].includes(s));
Object.entries(SETORES).forEach(([k, [nome]]) => {
  const b = cria("button", {id: "setor-" + k, onclick: () => abrirSetor(setor === k ? null : k)}, icone(k), cria("span", {textContent: nome}), cria("span", {className: "conta", id: "n-" + k, hidden: true}), icone("seta"));
  b.setAttribute("aria-controls", "itens-" + k);
  const itens = cria("div", {id: "itens-" + k}, cria("div")); itens.setAttribute("role", "group"); itens.setAttribute("aria-labelledby", b.id);
  qs("#menu nav").append(cria("div", {className: "setor"}, b, itens));
});
Object.entries(SECOES).forEach(([k, t]) => {
  const b = k === "ajustes" ? $("irAjustes") : cria("button"), s = setorDe(k);
  b.dataset.s = k; b.append(icone(k), t);
  if (["tarefas", "habitos", "lembretes", "timers"].includes(k)) b.append(cria("span", {className: "conta", id: "n-" + k, hidden: true}));
  b.onclick = () => abrir(k);
  if (s) $("itens-" + s).firstChild.append(b); else if (k !== "ajustes") qs("#menu nav .setor").before(b);
});
function abrirSetor(k) {
  if (!SETORES[k]) k = null;
  if (k !== setor) pref("setor", k);
  setor = k;
  for (const s in SETORES) {
    const b = $("setor-" + s), on = s === k;
    b.ariaExpanded = on; $("itens-" + s).inert = !on;
    if (!on && setorDe(secao) === s) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current"); // fechado, mas com a seção atual dentro
  }
  if (k) setTimeout(() => { // em janela baixa o menu rola: traz o setor aberto para a vista
    const n = qs("#menu nav"), c = $("setor-" + k).parentNode, topo = c.offsetTop - n.offsetTop;
    if (setor === k && n.scrollHeight > n.clientHeight) n.scrollTop = Math.min(topo, Math.max(n.scrollTop, topo + c.offsetHeight - n.clientHeight));
  }, 240);
}
abrirSetor(setor);
function abrir(s = secao, focar = true) {
  secao = s; aberto = true; clearTimeout(relogioCartao);
  todos("section.s").forEach(e => e.classList.toggle("on", e.id.toLowerCase() === "s" + s));
  todos("#menu [data-s]").forEach(b => b.dataset.s === s ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current"));
  abrirSetor(setorDe(s) || setor);
  $("titulo").textContent = s === "inicio" ? (est.nome ? `Olá, ${est.nome}!` : "Olá!") : SECOES[s];
  $("sub").textContent = SUB[s];
  $("compor").hidden = $("anexos").hidden = !["inicio", "conversa"].includes(s);
  if (s === "ajustes") { $("recado").textContent = ""; listarVozes(); lerAjustes(); }
  if (s === "pc") acompanharExame();
  if (s === "gravar") listarCameras();
  if (est?.trancado) setTimeout(() => $("pin").focus(), 50);
  if (s === "robo") pintaOficina();
  if (s === "memoria") pintaMapa();
  if (s === "lembretes") $("sino").classList.remove("sinal");
  mostrar("painel");
  if (focar) moldar(true);
  todos(".papo").forEach(p => p.scrollTop = p.scrollHeight);
  if (["inicio", "conversa"].includes(s) && focar) { $("texto").focus(); api("aquecer", {}).catch(() => {}); }
}
function recolher() {
  aberto = false;
  if (fase === "ouvindo") falaNaIlha("ouvindo espera", "Pode falar.");
  else if (fase === "pensando") falaNaIlha("pensando", "Pensando…");
  else repousar();
}
function linha(item, corpo, listaDe, antes) {
  return cria("div", {className: "it"}, ...(antes ? [antes] : []), corpo, cria("button", {className: "x", ariaLabel: "Apagar", title: "Apagar", onclick: async () => {
    pinta(await api("apagar", {lista: listaDe, id: item.id}));
    if (item.id === conversa) limpar();
  }}, icone("x")));
}
const duas = (a, b) => cria("div", {}, a, ...(b ? [cria("small", {textContent: b})] : []));
const marca = (on, nome, f) => cria("button", {className: "marca" + (on ? " on" : ""), textContent: "✓", ariaLabel: nome, ariaPressed: String(!!on), onclick: f});
function linhaTarefa(t) {
  const l = linha(t, duas(t.texto), "tarefas", marca(t.feita, "Concluir " + t.texto, async () => { pinta(await api("tarefa", {id: t.id, feita: !t.feita})); if (!t.feita) expressar("conseguiu"); if (atual === "vTarefas") cartaoTarefas(); }));
  if (t.feita) l.classList.add("feita");
  return l;
}
const encher = (id, itens, vazio) => $(id).replaceChildren(...(itens.length ? itens : [cria("p", {className: "vazio", textContent: vazio})]));
function quandoCurto(l) {
  const d = new Date(l.quando), hora = hhmm(d);
  if (l.diario) return "Todo dia, " + hora;
  const dias = Math.round((new Date(d).setHours(0, 0, 0, 0) - new Date().setHours(0, 0, 0, 0)) / 864e5);
  return (dias === 0 ? "Hoje" : dias === 1 ? "Amanhã" : d.toLocaleDateString("pt-BR", {weekday: "short", day: "numeric", month: "short"})) + ", " + hora;
}
function pintaQuadros() {
  if (!est) return;
  const hoje = new Date().toLocaleDateString("sv"), feitas = est.tarefas.filter(t => t.feita.startsWith(hoje)).length, t = est.timers[0];
  const q = (cor, ic, valor, nome, f) => cria("button", {onclick: f}, Object.assign(cria("span", {className: "cor"}, icone(ic)), {style: "background:" + cor}), cria("b", {className: "corta", textContent: valor}), cria("small", {textContent: nome}));
  $("quadros").replaceChildren(
    q("#e5484d", "tarefas", feitas, feitas === 1 ? "tarefa feita hoje" : "tarefas feitas hoje", () => abrir("tarefas")),
    q("#2592d8", "timers", t ? contagem(Math.max(0, new Date(t.fim) - Date.now()) / 1000) : hhmm(new Date()), t ? t.texto || "timer" : "agora", () => abrir("timers")),
    q("#2a9d4e", "toca", est.musica?.tocando ? "Tocando" : "Pausado", "música", () => api("midia", {acao: "pausar"})),
    q("#2a9d4e", "pc", est.uso.processador + "%", "do processador", () => abrir("pc")));
}
function pinta(e) {
  est = e;
  const ia = e.provedores[e.provedor], p = e.tarefas.filter(t => !t.feita), feitas = e.tarefas.filter(t => t.feita).reverse().slice(0, 15);
  document.body.classList.toggle("solta", !e.ilha || !naJanela);
  encher("tarefas", [...p, ...feitas].map(linhaTarefa), "Nenhuma tarefa. Diga “adiciona tarefa” e o que precisa fazer.");
  encher("lembretes", e.lembretes.map(l => linha(l, duas(l.texto, quandoCurto(l)), "lembretes")), "Nenhum lembrete. Diga “me lembre de beber água em 30 minutos”.");
  encher("habitos", e.habitos.map(h => linha(h, duas(h.texto, h.sequencia ? `🔥 ${h.sequencia} ${h.sequencia === 1 ? "dia seguido" : "dias seguidos"}` : "Comece hoje"), "habitos", marca(h.hoje, "Marcar " + h.texto, async () => { pinta(await api("habito", {id: h.id, feito: !h.hoje})); if (!h.hoje) expressar("conseguiu"); }))), "Nenhum hábito ainda.");
  encher("timers", e.timers.map(t => { const l = linha(t, duas(cria("b", {textContent: "", className: "grande"}), t.texto || "Timer"), "timers"); l.dataset.fim = t.fim; return l; }), "Nenhum timer ligado.");
  encher("memorias", e.memorias.map(m => linha(m, duas(m.texto), "memorias")), "Nada guardado. Diga “guarde que” e o que ele deve lembrar.");
  encher("conversas", e.conversas.map(c => { const l = linha(c, cria("button", {textContent: c.titulo, title: c.titulo, className: "corta", style: "flex:1", onclick: () => abrirConversa(c.id)}), "conversas"); if (c.id === conversa) l.style.borderColor = "#ff7d4799"; return l; }), "Nada por aqui ainda.");
  encher("contatos", e.contatos.map(c => linha(c, duas(c.nome, c.telefone), "contatos")), "Nenhum contato salvo.");
  encher("rotinas", e.rotinas.map(r => linha(r, duas(r.nome, r.passos.join("  →  ")), "rotinas", cria("button", {className: "redondo", ariaLabel: "Executar " + r.nome, title: "Executar", onclick: () => enviar(r.nome)}, icone("toca")))), "Nenhuma rotina. Crie a primeira acima.");
  encher("copiados", e.copiados.map(c => cria("div", {className: "it"}, cria("div", {style: "max-height:66px;overflow:hidden;white-space:pre-wrap"}, c.texto.slice(0, 400)), cria("small", {textContent: c.quando}), cria("button", {className: "pil", textContent: "Copiar", onclick: async ev => { await navigator.clipboard.writeText(c.texto); ev.target.textContent = "Copiado"; }}))), e.guardar_copiados ? "Copie um texto em qualquer programa e ele aparece aqui." : "Ligue a opção acima para começar.");
  pintaGaveta(e); pintaMapa(); pintaConexoes(e);
  encher("atalhos", e.atalhos.map(a => linha(a, duas(a.nome, a.alvo), "atalhos", cria("button", {type: "button", className: "redondo", ariaLabel: "Testar " + a.nome, title: "Testar", onclick: tenta(async () => recado((await api("atalho", {testar: a.nome})).resposta))}, icone("toca")))), "Nenhum atalho ensinado ainda.");
  $("fEmail").hidden = !!e.email; $("emailLigado").hidden = !e.email; $("emailQual").textContent = "Conectado: " + e.email;
  $("guardarCopiados").checked = e.guardar_copiados;
  $("n-tarefas").textContent = p.length; $("n-tarefas").hidden = !p.length;
  $("n-lembretes").textContent = e.lembretes.length; $("n-lembretes").hidden = !e.lembretes.length;
  $("n-habitos").textContent = `${e.habitos.filter(h => h.hoje).length}/${e.habitos.length}`; $("n-habitos").hidden = !e.habitos.length;
  $("n-timers").textContent = e.timers.length; $("n-timers").hidden = !e.timers.length;
  const noDia = [[p, "tarefa pendente", "tarefas pendentes"], [e.lembretes, "lembrete", "lembretes"], [e.timers, "timer", "timers"]].filter(([l]) => l.length);
  $("n-dia").textContent = noDia.reduce((n, [l]) => n + l.length, 0); $("n-dia").hidden = !noDia.length;
  $("setor-dia").title = noDia.map(([l, um, mais]) => `${l.length} ${l.length === 1 ? um : mais}`).join(", ");
  $("nv").textContent = "Nv " + (1 + Math.floor(e.pontos / 100)); $("nvBarra").style.width = e.pontos % 100 + "%";
  $("dica").textContent = e.sempre_ouvir ? "Diga “Kon”" : "Ctrl+Alt+B para falar";
  pintaIa(e, ia); pintaVersao(e);
  $("provedor").replaceChildren(...Object.entries(e.provedores).filter(([v]) => v !== "auto" && v !== "local").map(([v, x]) => new Option(x.nome, v, false, v === e.provedor)));
  $("modelo").replaceChildren(...Object.entries(ia.modelos).map(([v, t]) => new Option(t, v, false, v === e.modelo)));
  $("web").checked = e.pesquisa_web;
  $("acesso").disabled = false; $("acesso").checked = e.acesso_total; $("acessoEstado").textContent = e.acesso_total ? "Ligado" : "Desligado";
  if (document.activeElement !== $("vol")) pintaVolume(e.volume);
  pintaMusica(); pintaAba(p); contar();
}
function pintaVolume(v) { $("vol").disabled = v === null; $("vol").value = v ?? 0; $("vol").style.setProperty("--v", (v ?? 0) + "%"); $("volN").textContent = v === null ? "sem som" : v + "%"; }
function pintaAba(p) {
  const a = $("aba");
  a.hidden = !p.length || pref("verAba") === false || aberto && innerWidth < 1810; // sem cobrir o painel
  $("abaTopo").textContent = `TAREFAS  (${p.length} ${p.length === 1 ? "pendente" : "pendentes"})`;
  $("abaTopo").ariaExpanded = abaAberta;
  $("abaLista").replaceChildren(...(abaAberta ? p.map(linhaTarefa) : []));
  a.style.width = (abaAberta ? 320 : 196) + "px"; a.style.height = (abaAberta ? 40 + Math.min(372, $("abaLista").scrollHeight) : 40) + "px";
  moldar();
}
$("abaTopo").onclick = () => { abaAberta = !abaAberta; pintaAba(est.tarefas.filter(t => !t.feita)); };
const atualizar = async () => pinta(await api("estado"));
function contar() { // uma vez por segundo
  const agora = new Date(), t = est?.timers?.[0];
  const hora = t ? "⏱ " + contagem(Math.max(0, new Date(t.fim) - agora) / 1000) : hhmm(agora);
  if ($("rHora").textContent !== hora) $("rHora").textContent = hora; // escrever o mesmo texto também redesenha
  todos("#timers .it").forEach(l => { if (l.dataset.fim) qs("b", l).textContent = contagem(Math.max(0, new Date(l.dataset.fim) - agora) / 1000); });
  if (atual === "vRelogio") relogio();
  if (atual === "vTimer") cartaoTimer();
  const m = est?.musica;
  if (m?.tocando && m.duracao) m.posicao = Math.min(m.duracao, m.posicao + 1);
  todos(".mBarra").forEach(b => b.style.width = m?.duracao ? m.posicao / m.duracao * 100 + "%" : "0");
  if (aberto && secao === "inicio" && agora.getSeconds() % (t ? 1 : 10) === 0) pintaQuadros();
}
setInterval(contar, 1000);
setInterval(() => { if (aberto && secao === "inicio" && fase === "parado") atualizar().catch(() => {}); }, 8000);

/* ---------- verificação do PC ---------- */
let olhando = false;
async function acompanharExame() {
  if (olhando) return;
  olhando = true;
  try {
    for (let vez = 0; ; vez++) {
      const e = await api("verificacao"), novo = e.rodando;
      $("exame").hidden = !novo; $("pcTopo").hidden = novo;
      if (novo) {
        $("ePorc").textContent = e.porcento + "%"; $("eBarra").style.width = Math.max(3, e.porcento) + "%"; $("eArq").textContent = e.detalhe ? "🗎 " + e.detalhe : "";
        $("ePassos").replaceChildren(...e.passos.map(([ic, t], i) => cria("div", {className: i < e.passo ? "ok" : i === e.passo ? "agora" : ""}, cria("span", {textContent: ic}), t)));
        $("achados").replaceChildren();
        await espera(180); continue;
      }
      $("pcResumo").textContent = e.resumo || "Vejo memória, processador, programas que abrem com o PC, temporários, disco e Lixeira.";
      $("achados").replaceChildren(...e.achados.map(a => cria("div", {className: "it" + (a.atencao ? " alerta" : "")}, cria("span", {textContent: a.icone, style: "font-size:23px"}), duas(cria("b", {textContent: a.titulo}), a.detalhe), ...(a.abrir ? [cria("button", {className: "pil", textContent: a.botao, onclick: () => api("abrir", {alvo: a.abrir})})] : []))));
      if (vez > 1 && e.resumo) { balao("braz", e.resumo); if (fase === "parado" || fase === "falando") dizer(e.resumo); }
      return;
    }
  } catch {} finally { olhando = false; }
}
$("verificar").onclick = async () => { await api("verificar", {}); acompanharExame(); };

/* ---------- conversa ---------- */
function balao(de, texto, erro) {
  todos(".papo").forEach(p => { p.append(cria("div", {className: `b ${de}${erro ? " erro" : ""}`, textContent: texto})); p.scrollTop = p.scrollHeight; });
  while ($("papoCurto").children.length > 12) $("papoCurto").firstChild.remove();
}
function limpar() {
  interromper(); geracao++; interrompida = -1;
  conversa = null; todos(".papo").forEach(p => p.replaceChildren());
}
async function abrirConversa(id) {
  const c = await api("conversa?id=" + id);
  limpar(); conversa = id;
  c.mensagens.forEach(m => balao(m.de, m.texto));
  pinta(est);
}
const curta = t => t.length > 60 ? t.slice(0, 59) + "…" : t;
/* Um texto honesto do que está sendo feito, enquanto a resposta não vem. */
function fazendo(t) {
  if (/(imagem|desenho|ilustra)/i.test(t)) return "🎨 Desenhando… pode levar um minuto";
  if (/e-?mail/i.test(t)) return "📬 Olhando seus e-mails…";
  if (/arquivo|documento|planilha/i.test(t)) return "📁 Procurando…";
  const m = t.match(/^(?:toc\S+|toqu\S+|quero ouvir|ouvir)\s+(.+)/i);
  if (m) return `🔎 Procurando “${curta(m[1])}”…`;
  if (/clima|tempo|previs|chover/i.test(t)) return "🛰️ Olhando o céu…";
  if (/not[ií]cia|manchete|resumo/i.test(t)) return "🗞️ Buscando as notícias…";
  return "Pensando…";
}
async function enviar(texto, porVoz = false) {
  texto = texto.trim();
  if ((!texto && !anexos.length) || fase === "pensando") return;
  if (gravacao && /^(par|encerr|termin|finaliz)\S* .*grava/i.test(texto)) { $("texto").value = ""; pararOuvir(); mudar("parado"); return gravacao.parar(); }
  interromper(); pararOuvir(); clearTimeout(relogioCartao);
  const mandar = anexos, g = ++geracao;
  anexos = []; pintaAnexos();
  const pergunta = [texto, ...mandar.map(a => a.nome)].filter(Boolean).join("\n");
  balao("voce", pergunta);
  $("mDito").textContent = pergunta; $("mResp").textContent = "";
  $("texto").value = "";
  mudar("pensando", fazendo(texto)); vigiar();
  const pedido = pedidoAtual = crypto.randomUUID();
  let r, olhando = false;
  emCurso = g;
  const olho = setInterval(async () => { if (olhando) return; olhando = true; await acompanhar(g, pedido); olhando = false; }, 200);
  try { r = await api("mensagem", {texto, conversa, pedido, anexos: mandar}); }
  catch (e) { r = {resposta: e instanceof TypeError ? "O Kon foi encerrado. Abra o aplicativo de novo." : e.message, origem: "erro", conversa}; }
  clearInterval(olho); if (emCurso === g) emCurso = 0;
  if (g === geracao && atual === "vPedido") voltarDoPedido();
  await atualizar().catch(() => {});
  if (g !== geracao) { if (interrompida === g && !conversa) conversa = r.conversa; return; }
  conversa = r.conversa;
  balao("braz", r.resposta, r.origem === "erro");
  $("mResp").textContent = r.resposta;
  const jaFalando = fala?.parcial === g && r.resposta.startsWith(fala.dito); // começou a falar antes de terminar de escrever
  if (!jaFalando) { calar(); mudar("parado"); }
  $("sitTexto").textContent = r.resposta;
  if (r.cartao?.tipo === "noticias") { aberto = false; jornal = {lista: r.cartao.noticias, i: 0}; return noticia(0); }
  const visual = cartao(r.cartao);
  if (r.cartao?.secao === "modo") return dizer(r.resposta, () => ouvir("comando"));
  if (r.origem === "erro") expressar("chorando", 3500);
  const segue = querSeguir() && r.origem !== "erro" && (!visual || ["relogio", "clima", "dado", "timer", "tarefas", "imagem"].includes(r.cartao.tipo)) && !/^(obrigad|valeu|par[ae]|chega|tchau|nada|sil[eê]ncio)/i.test(texto);
  const diz = jaFalando ? completar : dizer;
  diz(r.resposta, porVoz && (r.resposta.trim().endsWith("?") || segue) ? async () => { if (visual && !aberto) { await espera(3500); if (g !== geracao || !["parado", "vigiando"].includes(fase) || modo === "comando") return; } ouvir("comando"); } : () => { if (!aberto) porUmTempo(visual ? 5000 : 1800); vigiar(); }, visual);
}

/* ---------- autorização ---------- */
let pedindo = null;
async function acompanhar(g, pedido) {
  const a = await api("andamento?pedido=" + pedido).catch(() => null);
  if (!a) return;
  if (g !== geracao) return a.pendentes.forEach(p => api("decidir", {id: p.id, permitir: false})); // conversa abandonada
  if (fase === "pensando" && a.acao && atual !== "vPedido") situar(curta(a.acao));
  if (a.parcial && emCurso === g) adiantar(g, a.parcial);
  const p = a.pendentes[0];
  if (!p) { if (pedindo) { pedindo = null; voltarDoPedido(); } return; }
  if (pedindo === p.id) return;
  pedindo = p.id;
  $("pTitulo").textContent = p.titulo; $("pDetalhe").textContent = p.detalhe;
  $("ilha").style.width = "560px";
  mostrar("vPedido", 0, 176 + Math.min(230, $("pDetalhe").scrollHeight));
  moldar(true); $("pNao").focus();
}
function voltarDoPedido() { if (aberto) mostrar("painel"); else if (fase === "pensando") falaNaIlha("pensando", "Pensando…"); }
function decidir(permitir) { const id = pedindo; if (id) api("decidir", {id, permitir}).then(() => { if (pedindo === id) { pedindo = null; voltarDoPedido(); } }); }
$("pSim").onclick = () => decidir(true); $("pNao").onclick = () => decidir(false);
async function mudarAcesso(ligar) { try { pinta(await api("config", {acesso_total: ligar})); } catch { $("acesso").checked = est.acesso_total; } }
$("acesso").onchange = () => { if (!$("acesso").checked) return mudarAcesso(false); $("acesso").checked = false; $("dAcesso").showModal(); }; // só liga depois da confirmação
$("acessoNao").onclick = () => $("dAcesso").close();
$("acessoSim").onclick = () => { $("dAcesso").close(); mudarAcesso(true); };

/* ---------- estado visual ---------- */
function situar(t) { $("sitTexto").textContent = t; $("mFase").textContent = t; if (fase === "pensando" && atual !== "vPedido") falaNaIlha("pensando", t); }
function mudar(f, texto) {
  fase = f; faseDoRobo(f);
  if (f !== "ouvindo") desligarNivel();
  const t = texto ?? {parado: "Pronto quando você quiser.", vigiando: "Diga “Kon” para chamar.", ouvindo: "Ouvindo…", pensando: "Pensando…", falando: $("sitTexto").textContent}[f];
  situar(t);
  if (f !== "pensando") $("mFase").textContent = {ouvindo: "Ouvindo", falando: "Falando"}[f] || "";
  $("parar").hidden = !["falando", "ouvindo", "pensando"].includes(f);
  $("mic").title = $("mic").ariaLabel = $("onda").ariaLabel = {ouvindo: "Parar de ouvir", falando: "Interromper"}[f] || "Falar";
}
function falhar(t) { mudar("parado", t); $("mDito").textContent = t; if (!aberto) { falaNaIlha("falando", t); porUmTempo(5000); } }

/* ---------- ouvir ---------- */
const Rec = window.SpeechRecognition || window.webkitSpeechRecognition;
let rec = null, modo = null, tropecos = 0;
/* O Edge entende português dentro do PC, com um pacote que ele mesmo baixa uma vez. Sem o pacote, usa o serviço da Microsoft pela internet. */
let vozLocal = false, preparando = null, pediuClique = false, semPacote = 0;
const PACOTE = {langs: ["pt-BR"], processLocally: true};
/* Microfone baixo ou distante confunde a escuta do PC: aqui a voz é reforçada antes. O atraso cobre o instante em que a escuta reinicia. */
let mic = null, abrindoMic = null;
function abrirMic() {
  if (mic?.trilha.readyState === "live") return Promise.resolve();
  return abrindoMic ??= (async () => {
    fecharMic();
    const fluxo = await navigator.mediaDevices.getUserMedia({audio: {autoGainControl: true, noiseSuppression: true, echoCancellation: true}});
    const ctx = new AudioContext(), nivela = ctx.createDynamicsCompressor(), atraso = ctx.createDelay(1), saida = ctx.createMediaStreamDestination(), reforco = ctx.createGain();
    nivela.threshold.value = -45; nivela.knee.value = 10; nivela.ratio.value = 6; nivela.attack.value = .005; nivela.release.value = .25;
    atraso.delayTime.value = .6; reforco.gain.value = 2;
    ctx.createMediaStreamSource(fluxo).connect(reforco).connect(nivela).connect(atraso).connect(saida);
    await ctx.resume();
    mic = {fluxo, ctx, trilha: saida.stream.getAudioTracks()[0]};
    fluxo.getAudioTracks()[0].onended = fecharMic;
    olharAparelhos();
  })().catch(() => {}).finally(() => { abrindoMic = null; });
}
function fecharMic() { mic?.fluxo.getTracks().forEach(x => x.stop()); mic?.ctx.close().catch(() => {}); mic?.trilha.stop(); mic = null; }
let deOlho = false; // vigiar os aparelhos de som acorda dois serviços do Edge: só depois que o microfone abre
const olharAparelhos = () => { if (deOlho) return; deOlho = true; navigator.mediaDevices.addEventListener("devicechange", () => { if (!mic) return; fecharMic(); if (modo === "vigia") { pararOuvir(); setTimeout(vigiar, 1000); } }); };
function prepararVoz() {
  return preparando ??= (async () => {
    if (!Rec?.available || !Rec.install) return;
    let e = await Rec.available(PACOTE);
    if (e === "unavailable") { preparando = null; if (++semPacote < 8) setTimeout(prepararVoz, 3000); return; } // logo ao abrir, o Edge ainda não sabe do pacote
    if (e !== "available") { await Rec.install(PACOTE); e = await Rec.available(PACOTE); }
    if (e !== "available") { preparando = null; return; } // sem internet agora: tenta na próxima vez
    if (est?.sempre_ouvir) await abrirMic();
    vozLocal = true;
    if (modo === "vigia") { pararOuvir(); setTimeout(vigiar, 500); } // troca a escuta que já estava aberta
  })().catch(e => {
    preparando = null;
    if (e.name !== "NotAllowedError" || pediuClique || !est?.sempre_ouvir || aberto) return;
    pediuClique = true; falaNaIlha("falando", "Clique em mim uma vez para eu baixar a minha escuta."); porUmTempo(20000);
  });
}
// O Edge só baixa o pacote depois que a pessoa clica ou digita na janela.
for (const g of ["click", "keydown"]) addEventListener(g, () => { if (!vozLocal && (est?.sempre_ouvir || pediuClique)) prepararVoz(); }, true);
const querSeguir = () => pref("seguir") ?? !!est?.sempre_ouvir;
/* O que veio depois de “Kon”; null se não chamou. A escuta escreve “Kon” como “Com”, palavra comum: aí só vale sozinha, com pausa ou antes de um pedido. */
const PEDIDOS = "abr[aei]|abaix|baix|aument|diminu|toca|toque|paus|pul[ae]|pr[oó]xima|continu|fech|encerr|deslig|lig[au]|coloc|coloque|bot[ae]|p[oõ]e|tir[ae]|mostr|procur|pesquis|busc|cri[ae]|adicion|anot|lembr|me |marc|apag|tranc|traduz|cont[ae] |diga|diz |fal[ae] |l[eê] |escrev|resum|mand[ae]|muda|mute|silenci|volume|not[ií]cias|que horas|que dia|qual (?:é|e|o|a|foi|ser)|quanto|quando|quem (?:é|foi|descobriu)|como (?:est|fa|vai|se)|onde|por ?que|o que|vai chover|voc[eê]|par[ae]\\b";
function chamou(t, parcial) {
  const inicio = "(?:^|[.!?…]\\s+)[\\s\"“'¿¡-]*(?:(?:e+\\s*a[ií]|ei|oi|ol[aá]|ok|hey)[\\s,.!?]+)?", fim = "(?![\\wà-ú])", resto = "[\\s,.!?:;…\"”“-]*";
  const certo = t.match(new RegExp(inicio + "(?:kon+|con+|kom|kong|quon|k[oõ]n?)" + fim + resto + "(.*)$", "i"));
  if (certo) return certo[1].trim();
  if (parcial) return null; // “com…” ainda pode virar uma frase qualquer
  const com = "(?:c[oôõó]m|c[oôõó]n|com\\s?com|c[aã]o)" + fim;
  const so = t.match(new RegExp(inicio + com + "[\\s,.!?…\"”]*$", "i"));
  if (so) return "";
  const m = t.match(new RegExp(inicio + com + "(?:\\s*[,.!?:;…\"“]+\\s*(.+)|\\s+((?:" + PEDIDOS + ").*))$", "i"));
  return m ? (m[1] || m[2]).replace(/["”“]/g, "").trim() : null;
}
const ESCUTA = {ouvindo: "● Ouvindo pelo microfone.", network: "Sem contato com o serviço de voz da Microsoft. Vou tentando de novo.", "audio-capture": "Nenhum microfone encontrado. Vou tentando de novo.", "not-allowed": "O microfone está bloqueado.", "service-not-allowed": "O Edge não liberou o reconhecimento de voz."};
let escutaAgora = "";
function escuta(como) {
  if (como === escutaAgora) return;
  escutaAgora = como; $("escuta").textContent = est?.sempre_ouvir ? ESCUTA[como] || "A escuta falhou: " + como : "";
  api("voz", {estado: como}).catch(() => {});
}
function atender(pedido, interrompeu) {
  api("aquecer", {}).catch(() => {});
  if (pedido) return enviar(pedido, true);
  if (interrompeu) return ouvir("comando");
  expressar("feliz", 1500);
  if (pref("falar") ?? true) dizer(["E aí! Pode falar.", "Oi! Diga.", "Fala comigo."][Math.floor(Math.random() * 3)], () => ouvir("comando"));
  else ouvir("comando");
}
function ouvir(m, desde = Date.now()) {
  if (!Rec) return m === "comando" && falhar("Esta janela não reconhece voz. Abra o Kon pelo Microsoft Edge.");
  pararOuvir(); prepararVoz();
  const r = rec = new Rec(), noPC = vozLocal;
  if (noPC) r.processLocally = true;
  const trilha = noPC && mic?.trilha.readyState === "live" ? mic.trilha.clone() : null;
  r.addEventListener("end", () => { trilha?.stop(); if (!est?.sempre_ouvir || est.trancado) fecharMic(); else if (noPC) abrirMic(); });
  let comecou = 0, calado = false, feito = "", falhou = false, parei = false, demora = 0;
  modo = m; r.lang = "pt-BR"; r.interimResults = true; r.continuous = m === "vigia";
  r.onresult = ev => {
    if (r !== rec) return;
    let tudo = "", final = false;
    for (let i = ev.resultIndex; i < ev.results.length; i++) { tudo += ev.results[i][0].transcript; final = ev.results[i].isFinal; }
    if (m === "comando") {
      falaNaIlha("ouvindo", tudo); $("mDito").textContent = $("sitTexto").textContent = tudo;
      if (final && tudo.trim()) { feito = tudo; r.stop(); }
      return;
    }
    if (final) tropecos = 0;
    if (final && tudo.trim() && fase !== "falando") $("escuta").textContent = `● Ouvindo pelo microfone. Última frase que entendi: “${tudo.trim().slice(0, 80)}”`; // só na tela, não é guardada
    // A própria voz do Kon entra no microfone: se ele estiver dizendo o nome dele, só vale o chamado com saudação, e só ouvindo a pessoa.
    const dizendo = fase === "falando" ? fala?.texto || "" : "", ocupado = fase === "pensando" || fase === "falando";
    if (!parei && ocupado) {
      if (chamou(dizendo, true) !== null || chamou(tudo, !final || /kon|com[,.!?]/i.test(dizendo)) === null) return;
      parei = true; interromper(); // já cala e para aqui, sem esperar a frase terminar
      mudar("ouvindo", "Parei. Pode falar."); clearTimeout(relogioCartao); falaNaIlha("ouvindo espera", "Parei. Pode falar.");
    }
    clearTimeout(demora);
    if (final) { const pedido = chamou(tudo); if (parei) atender(pedido || "", true); else if (pedido !== null) atender(pedido); }
    else if (parei) demora = setTimeout(() => { if (r === rec) atender("", true); }, 2500);
  };
  r.onaudiostart = () => { if (r !== rec) return; comecou = Date.now(); escuta("ouvindo"); if (m === "comando") ligarNivel(); };
  r.onerror = ev => {
    if (ev.error === "no-speech") calado = true;
    if (r !== rec || ev.error === "aborted" || ev.error === "no-speech") return;
    // O serviço encerra cada sessão depois de uns 45 segundos e chama isso de erro de rede: é só começar outra.
    if (m === "vigia" && ev.error === "network" && comecou && Date.now() - comecou > 10000) return;
    if (noPC && ev.error === "language-not-supported") { vozLocal = false; preparando = null; if (m === "vigia") return; }
    escuta(ev.error);
    const barrado = ev.error === "not-allowed" || ev.error === "service-not-allowed";
    if (m === "vigia" && !barrado) { tropecos++; return; } // internet ou microfone sumiu: tenta de novo sozinho
    falhou = true;
    if (barrado && est?.sempre_ouvir) api("config", {sempre_ouvir: false}).then(pinta).catch(() => {});
    falhar({"not-allowed": "O microfone está bloqueado. Libere em Configurações do Windows, Privacidade, Microfone.", "audio-capture": "Nenhum microfone encontrado.", network: "O reconhecimento de voz precisa de internet."}[ev.error] || "Não consegui ouvir. Tente de novo.");
  };
  r.onend = () => {
    if (r !== rec) return;
    rec = null; modo = null;
    if (feito.trim()) { const p = chamou(feito); return p === "" ? atender("") : enviar(p ?? feito, true); } // “Kon” sozinho é um chamado, não uma pergunta
    clearTimeout(demora);
    if (falhou) return;
    if (parei) return ouvir("comando");
    if (m === "comando" && noPC && !calado && Date.now() - desde < 7000) return ouvir(m, desde); // foi só um ruído: continua esperando o pedido
    if (m === "vigia") return setTimeout(vigiar, tropecos ? Math.min(60000, 2000 * 2 ** Math.min(tropecos, 5)) : noPC ? 30 : 400);
    mudar("parado"); repousar(); vigiar();
  };
  try {
    if (trilha) r.start(trilha); else r.start();
    if (noPC) setTimeout(() => { if (r !== rec || comecou) return; pararOuvir(); setTimeout(() => { if (!rec) m === "comando" ? ouvir(m, desde) : vigiar(); }, 500); }, 4000); // às vezes o Edge não começa nem avisa
    if (m === "comando") mudar("ouvindo"); else if (fase === "parado") mudar("vigiando"); // ocupado, só presta atenção ao chamado
    if (m === "comando") { api("aquecer", {}).catch(() => {}); clearTimeout(relogioCartao); falaNaIlha("ouvindo espera", "Pode falar."); $("mDito").textContent = "Pode falar."; $("mResp").textContent = ""; pedirMicrofone(r); }
  } catch { rec = null; }
}
/* Na primeira vez, o Edge pergunta sobre o microfone longe da ilha. */
async function pedirMicrofone(r) {
  const p = await navigator.permissions.query({name: "microphone"}).catch(() => null);
  if (p?.state !== "prompt" || r !== rec) return;
  const t = "Clique em Permitir, no canto da tela ↖";
  falaNaIlha("ouvindo espera", t); $("mDito").textContent = t;
  p.onchange = () => { if (r === rec && p.state === "granted") { falaNaIlha("ouvindo espera", "Pode falar."); $("mDito").textContent = "Pode falar."; } };
}
function pararOuvir() { const r = rec; rec = null; modo = null; r?.abort(); }
function vigiar() {
  if (est?.trancado || !est?.sempre_ouvir || fase === "ouvindo") return;
  if (!rec) ouvir("vigia"); else if (modo === "vigia" && fase === "parado") mudar("vigiando");
}
function falarComBraz() {
  if (est?.trancado) return abrir("inicio");
  jornal = null;
  if (modo === "comando") return cancelar();
  interromper();
  ouvir("comando");
}
/* Para o que estiver acontecendo: a fala, a IA e o comando em andamento no computador. */
let pedidoAtual = "", interrompida = -1, emCurso = 0;
function interromper() {
  jornal = null; calar();
  if (!emCurso) { if (fase === "pensando") mudar("parado"); return; }
  emCurso = 0; interrompida = geracao++; pedindo = null; // a resposta que chegar depois é ignorada
  api("parar", {pedido: pedidoAtual}).catch(() => {});
  mudar("parado");
}
function cancelar() { interromper(); pararOuvir(); mudar("parado"); repousar(); vigiar(); }

/* ---------- som e onda ---------- */
let audio = null, pedidoAudio = 0, impulso = 0, quadro = 0, ultimoQuadro = 0, giro = 0;
const nivel = [0, 0, 0, 0], calmo = matchMedia("(prefers-reduced-motion:reduce)");
async function ligarNivel() {
  const p = ++pedidoAudio;
  try {
    const fluxo = await navigator.mediaDevices.getUserMedia({audio: true});
    if (p !== pedidoAudio) return fluxo.getTracks().forEach(x => x.stop());
    const ctx = new AudioContext(), analise = ctx.createAnalyser();
    analise.fftSize = 1024; analise.smoothingTimeConstant = .5;
    ctx.createMediaStreamSource(fluxo).connect(analise);
    audio = {fluxo, ctx, analise, dados: new Uint8Array(analise.frequencyBinCount)};
    animar();
  } catch {} // sem o nível do microfone, as barras ficam paradas
}
function desligarNivel() { pedidoAudio++; audio?.fluxo.getTracks().forEach(x => x.stop()); audio?.ctx.close(); audio = null; }
const FAIXAS = [[80, 300], [300, 800], [800, 2000], [2000, 5000]], CAMADAS = [["#ff7d47", 1, 0], ["#ffc93c", 1.35, 1.7], ["#38c6f4", 1.75, 3.1], ["#ff4b8a", 2.2, 4.6]];
function alvos(s) {
  if (fase === "ouvindo" && audio) {
    audio.analise.getByteFrequencyData(audio.dados);
    const hz = audio.ctx.sampleRate / audio.analise.fftSize;
    return FAIXAS.map(([a, b], k) => { let soma = 0, n = 0; for (let i = Math.floor(a / hz); i <= b / hz; i++, n++) soma += audio.dados[i]; return Math.min(1, Math.max(0, soma / n / 255 - .18) * (1.7 + k * .35)); });
  }
  if (fase === "falando") return [0, 1, 2, 3].map(k => .3 + impulso * .4 + .22 * Math.sin(s * (7 + k * 2.3) + k) * Math.sin(s * 2.1 + k * 2));
  if (fase === "pensando") return [0, 1, 2, 3].map(k => .16 + .12 * Math.sin(s * 2.4 - k * 1.2));
  return [0, 1, 2, 3].map(k => .07 + .025 * Math.sin(s * .9 + k));
}
function desenhar(agora) {
  quadro = 0;
  const noModo = aberto && secao === "modo", naIlha = atual === "vFala" && fase === "ouvindo";
  if (!noModo && !naIlha) return;
  const dt = Math.min(.1, (agora - ultimoQuadro) / 1000), s = agora / 1000;
  ultimoQuadro = agora; impulso *= Math.exp(-dt * 7);
  alvos(calmo.matches ? 0 : s).forEach((a, k) => nivel[k] += (a - nivel[k]) * (1 - Math.exp(-dt * (a > nivel[k] ? 22 : 7))));
  if (naIlha) todos("#vFala .barras i").forEach((b, i) => b.style.height = 4 + nivel[[3, 1, 0, 1, 2][i]] * 20 + "px");
  if (noModo) {
    if (!calmo.matches) giro += dt * (.6 + nivel.reduce((a, b) => a + b) * 1.25);
    const tela = $("onda").firstChild, l = tela.clientWidth, a = tela.clientHeight, dpr = devicePixelRatio;
    if (tela.width !== Math.round(l * dpr)) { tela.width = Math.round(l * dpr); tela.height = Math.round(a * dpr); }
    const c = tela.getContext("2d");
    c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, l, a); c.globalCompositeOperation = "screen";
    CAMADAS.forEach(([cor, freq, desvio], k) => {
      const alt = 2 + nivel[k] * a * .47, y = [], n = 72;
      for (let i = 0; i <= n; i++) { const x = i / n; y.push(Math.sin(Math.PI * x) ** 2.4 * (alt * (.14 + .86 * Math.sin(Math.PI * x * freq * 1.4 + giro * (k % 2 ? -1 : 1) + desvio) ** 2) + .5)); }
      const g = c.createLinearGradient(0, 0, l, 0);
      g.addColorStop(0, cor + "00"); g.addColorStop(.25, cor + "90"); g.addColorStop(.75, cor + "90"); g.addColorStop(1, cor + "00");
      c.fillStyle = g; c.beginPath();
      for (let i = 0; i <= n; i++) c.lineTo(i / n * l, a / 2 - y[i]);
      for (let i = n; i >= 0; i--) c.lineTo(i / n * l, a / 2 + y[i] * .86);
      c.fill();
    });
  }
  animar();
}
function animar() { quadro ||= requestAnimationFrame(desenhar); }

/* ---------- falar ---------- */
const vozes = () => speechSynthesis.getVoices().filter(v => v.lang.startsWith("pt"));
/* A voz do Kon é masculina: sem escolha da pessoa, usa uma voz natural de homem do Edge. */
const VOZ_DO_BRAZ = /Ant[oôó]nio|Macerio|Donato|Fabio|Humberto|Julio|Nicolau|Valerio/;
function listarVozes() {
  const v = vozes().sort((a, b) => (b.lang === "pt-BR") - (a.lang === "pt-BR") || b.name.includes("Natural") - a.name.includes("Natural"));
  const minha = (v.find(x => x.name === pref("voz")) || v.find(x => /Ant[oôó]nio/.test(x.name)) || v.find(x => x.lang === "pt-BR" && VOZ_DO_BRAZ.test(x.name)) || v[0])?.name;
  $("voz").replaceChildren(...v.map(x => new Option(x.name.replace("Microsoft ", ""), x.name, false, x.name === minha)));
  if (!v.length) $("voz").append(new Option("Nenhuma voz em português encontrada", ""));
}
let fala = null, tempoFala = 0;
function dizer(texto, fim = () => { if (!aberto) porUmTempo(1800); vigiar(); }, temCartao = false) {
  calar(); if (modo !== "vigia") pararOuvir();
  const minha = fala = {texto, fim, abertas: 0, fechada: true};
  $("sitTexto").textContent = texto;
  mudar("falando"); vigiar();
  if (!temCartao) falaNaIlha("falando", texto);
  animar();
  const leitura = 1800 + texto.length * 62;
  if (!(pref("falar") ?? true)) { tempoFala = setTimeout(() => acabou(minha), leitura); return; }
  tempoFala = setTimeout(() => acabou(minha), leitura * 2 + 8000); // se a voz travar, a ilha não fica presa
  falarTrecho(minha, texto);
}
function acabou(f) { if (fala !== f) return; clearTimeout(tempoFala); fala = null; mudar("parado"); f.fim(); }
function falarTrecho(f, texto) {
  const u = new SpeechSynthesisUtterance(texto);
  (f.us ??= []).push(u); // sem guardar, o navegador pode descartar a fala antes do fim
  u.lang = "pt-BR"; u.voice = vozes().find(v => v.name === $("voz").value) || null;
  u.onboundary = () => { impulso = 1; };
  let foi = false;
  u.onend = u.onerror = () => { if (foi) return; foi = true; if (!--f.abertas && f.fechada) acabou(f); };
  f.abertas++;
  speechSynthesis.speak(u);
}
/* A IA ainda está escrevendo: fala as frases que já terminaram. */
function adiantar(g, parcial) {
  if (g !== geracao || !(pref("falar") ?? true) || atual === "vPedido" || fala && fala.parcial !== g) return;
  const dito = fala?.dito || "";
  if (!parcial.startsWith(dito)) return;
  const m = parcial.slice(dito.length).match(/^[\s\S]*[.!?…:](?=\s)(?<!\b\d+\.)/);
  if (!m || (dito + m[0]).trim().length < 12) return;
  if (!fala) { fala = {parcial: g, dito: "", texto: "", fim() {}, abertas: 0, fechada: false}; mudar("falando"); vigiar(); animar(); }
  fala.dito += m[0]; fala.texto = parcial;
  $("sitTexto").textContent = $("mResp").textContent = fala.dito;
  falaNaIlha("falando", fala.dito.trim());
  falarTrecho(fala, m[0].trim());
}
/* A resposta terminou de ser escrita e a fala já tinha começado: fala só o que falta. */
function completar(texto, fim, temCartao = false) {
  const f = fala, resto = texto.slice(f.dito.length).trim();
  f.texto = texto; f.fim = fim; f.fechada = true;
  if (!temCartao) falaNaIlha("falando", texto);
  clearTimeout(tempoFala); tempoFala = setTimeout(() => acabou(f), (1800 + texto.length * 62) * 2 + 8000);
  if (resto) falarTrecho(f, resto); else if (!f.abertas) acabou(f);
}
function calar() { clearTimeout(tempoFala); const tinha = fala; fala = null; speechSynthesis.cancel(); if (tinha) mudar("parado"); }

/* ---------- anexos ---------- */
function pintaAnexos() { $("anexos").replaceChildren(...anexos.map(a => cria("button", {type: "button", className: "pil", textContent: a.nome + "  ✕", title: "Remover anexo", onclick: () => { anexos = anexos.filter(x => x !== a); pintaAnexos(); }}))); }
async function anexa(arquivos) {
  for (const f of arquivos) {
    if (!/^(image\/(png|jpeg|webp|gif)|application\/pdf|text\/)/.test(f.type || "text/plain") || /\.(exe|zip|rar|7z|docx?|xlsx?|pptx?)$/i.test(f.name)) { situar(`Não consigo ler ${curta(f.name)}. Envie imagem, PDF ou texto.`); continue; }
    if (f.size > 15e6) { situar(`${f.name} passa de 15 MB.`); continue; }
    const url = await new Promise(ok => { const l = new FileReader(); l.onload = () => ok(l.result); l.readAsDataURL(f); });
    anexos.push({nome: f.name, tipo: f.type || "text/plain", dados: url.slice(url.indexOf(",") + 1)});
  }
  pintaAnexos();
}

/* ---------- botões ---------- */
por(".cancela", "x", cancelar); por(".fecha", "x", cancelar);
por(".expande", "expande", () => { jornal = null; abrir(fase === "ouvindo" ? "modo" : "inicio"); });
por(".cala", "cala", cancelar);
todos(".cala").forEach(b => b.ariaLabel = b.title = "Parar"); todos(".expande").forEach(b => b.ariaLabel = b.title = "Abrir o painel");
por(".pausa", "pausa", () => api("midia", {acao: "pausar"})); por(".anterior", "ant", () => api("midia", {acao: "anterior"})); por(".proxima", "prox", () => api("midia", {acao: "proxima"}));
por("#sino", "lembretes", () => abrir("lembretes")); por("#recolher", "recolhe", recolher);
por("#olho", "olho", () => { const on = document.body.classList.toggle("discreto"); $("olho").classList.toggle("sinal", on); $("olho").ariaPressed = on; });
por("#anexar", "clipe", () => $("arquivo").click()); por("#mandar", "manda"); por("#mic", "mic", falarComBraz);
$("chamar").onclick = $("chamar2").onclick = $("onda").onclick = falarComBraz;
$("parar").onclick = cancelar;
$("nProxima").onclick = () => jornal && noticia(jornal.i + 1); $("nPular").onclick = () => jornal && noticia(jornal.lista.length);
$("nLer").onclick = () => { const n = jornal?.lista[jornal.i]; if (n) { api("abrir", {noticia: n.link}); cancelar(); } };
$("aOk").onclick = cancelar;
$("texto").onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); enviar($("texto").value); } };
$("texto").onpaste = e => { if (e.clipboardData.files.length) { e.preventDefault(); anexa(e.clipboardData.files); } };
$("compor").onsubmit = e => { e.preventDefault(); enviar($("texto").value); };
$("arquivo").onchange = e => { anexa([...e.target.files]); e.target.value = ""; };
$("nova").onclick = () => { limpar(); pinta(est); $("texto").focus(); };
document.addEventListener("keydown", e => { if (e.key !== "Escape" || $("dAcesso").open) return; if (atual === "vPedido") decidir(false); else if (["falando", "ouvindo"].includes(fase)) cancelar(); else if (aberto) recolher(); });
let mexendo = 0;
$("vol").oninput = () => { const v = +$("vol").value; pintaVolume(v); clearTimeout(mexendo); mexendo = setTimeout(() => api("volume", {valor: v}), 60); };
const recado = t => { if (secao === "ajustes") { $("recado").textContent = t; $("sAjustes").scrollTop = 0; } else $("sub").textContent = t; };
const tenta = f => async (...a) => { try { await f(...a); } catch (e) { recado(e.message); } };
function formulario(id, rota, ler = f => ({texto: f.texto.value})) {
  $(id).onsubmit = async e => { e.preventDefault(); const f = e.target; await tenta(async () => { pinta(await api(rota, ler(f))); f.reset(); $("sub").textContent = SUB[secao]; })(); };
}
formulario("fTarefa", "tarefa"); formulario("fHabito", "habito"); formulario("fMemoria", "memoria");
formulario("fLembrete", "lembrete", f => { if (!f.quando.value) throw new Error("Escolha o dia e a hora."); return {texto: f.texto.value, quando: f.quando.value, diario: f.diario.checked}; });
formulario("fTimer", "timer", f => ({segundos: Math.round(f.min.value * 60), texto: f.texto.value}));
formulario("fRotina", "rotina", f => ({nome: f.nome.value, passos: f.passos.value.split("\n")}));
$("rapidos").append(...[1, 5, 10, 25, 60].map(m => cria("button", {className: "pil", textContent: m === 60 ? "1 hora" : m + " min", onclick: tenta(async () => pinta(await api("timer", {segundos: m * 60})))})));
$("guardarCopiados").onchange = tenta(async () => pinta(await api("config", {copiados: $("guardarCopiados").checked})));
$("gravarTela").onclick = tenta(gravarTela); $("gParar").onclick = () => gravacao?.parar();
$("gravar").onclick = () => { recolher(); api("abrir", {alvo: "gravar"}); };
$("foto").onclick = async () => { recolher(); await espera(500); enviar("tira um print"); };
function lerAjustes() {
  $("aNome").value = est.nome; $("aCidade").value = est.cidade ? est.cidade.nome : ""; $("aPreferida").value = est.preferida;
  $("falar").checked = pref("falar") ?? true; $("vigia").checked = est.sempre_ouvir; $("escuta").textContent = est.sempre_ouvir ? ESCUTA[escutaAgora] || "Preparando a escuta…" : ""; $("sumir").checked = !!pref("sumir"); $("verAba").checked = pref("verAba") ?? true; $("seguir").checked = querSeguir();
}
$("salvarVoce").onclick = tenta(async () => {
  const m = {nome: $("aNome").value, preferida: $("aPreferida").value};
  if ($("aCidade").value.trim() !== (est.cidade?.nome ?? "")) m.cidade = $("aCidade").value;
  pinta(await api("config", m)); lerAjustes(); recado(est.cidade ? `Salvo. Clima de ${est.cidade.nome}, ${est.cidade.estado}.` : "Salvo.");
});
$("provedor").onchange = tenta(async () => {
  const p = $("provedor").value, modelos = Object.keys(est.provedores[p].modelos), antes = pref("modelo-" + p);
  pinta(await api("config", {modelo: modelos.includes(antes) ? antes : modelos[0]})); recado("Agora usando o " + est.provedores[p].nome + ".");
});
$("modelo").onchange = tenta(async () => { pinta(await api("config", {modelo: $("modelo").value})); pref("modelo-" + est.provedor, est.modelo); recado("Modelo alterado."); });
$("web").onchange = tenta(async () => pinta(await api("config", {pesquisa_web: $("web").checked})));
$("seguir").onchange = () => pref("seguir", $("seguir").checked);
$("falar").onchange = () => pref("falar", $("falar").checked);
$("voz").onchange = () => { pref("voz", $("voz").value); dizer("Esta é a minha voz."); };
$("vigia").onchange = tenta(async () => { pinta(await api("config", {sempre_ouvir: $("vigia").checked})); $("seguir").checked = querSeguir(); if (est.sempre_ouvir) vigiar(); else if (modo === "vigia") { pararOuvir(); mudar("parado"); } });
$("sumir").onchange = () => pref("sumir", $("sumir").checked);
$("verAba").onchange = () => { pref("verAba", $("verAba").checked); pinta(est); };
$("cSalvar").onclick = tenta(async () => { pinta(await api("contato", {nome: $("cNome").value, telefone: $("cTel").value})); $("cNome").value = $("cTel").value = ""; recado("Contato salvo."); });
$("encerrar").onclick = tenta(async () => { pararOuvir(); await api("encerrar", {}); });

/* ---------- atualização e download da IA ---------- */
let vigiaVersao = 0;
function pintaVersao(e) {
  const v = e.atualizacao, f = v.fase, b = $("vBotao");
  $("vTexto").textContent = `Versão ${v.versao}. ` + (!v.instalado ? "Esta cópia roda pelo código e não se atualiza sozinha." : f === "procurando" ? "Procurando…" : f === "baixando" ? `Baixando a ${v.nova}: ${v.porcento}%` : f === "pronta" ? `A ${v.nova} está pronta para instalar.`
    : f === "disponível" ? `Existe a versão ${v.nova}.` : f === "erro" ? `Não consegui atualizar: ${v.erro}.` : f === "em dia" ? "Você já tem a mais nova." : "");
  b.hidden = $("vLiga").hidden = !v.instalado;
  b.textContent = f === "pronta" ? "Instalar agora" : "Procurar atualização"; b.classList.toggle("cheia", f === "pronta"); b.disabled = ["procurando", "baixando"].includes(f);
  $("vSozinho").checked = v.sozinho; $("iaPronta").checked = e.ia_pronta; $("ligaPronta").hidden = !["auto", "local"].includes(e.provedor);
  const i = e.ia_baixa, baixando = !!(i && i.fase);
  document.querySelectorAll(".baixaIa").forEach(c => {
    c.hidden = !baixando; if (!baixando) return;
    qs("b", c).textContent = i.fase === "erro" ? `Não consegui baixar a inteligência: ${i.erro}. Vou tentar de novo.` : i.fase === "conferindo" ? "Conferindo a inteligência…" : `Baixando a inteligência ${i.modelos[i.qual].nome}: ${i.porcento}% de ${String(i.modelos[i.qual].gb).replace(".", ",")} GB`;
    qs("i", c).style.width = i.porcento + "%";
  });
  const t = $("trocaIa"); t.hidden = !i || baixando || !i.pronto;
  if (!t.hidden) {
    const outra = i.pronto === "completa" ? "leve" : "completa", m = i.modelos[outra];
    qs("span", t).textContent = `Inteligência instalada: ${i.modelos[i.pronto].nome}. ` + (outra === "completa" ? "A Completa entende melhor os pedidos, mas pede placa de vídeo de 6 GB." : "A Leve é mais rápida em PCs simples.");
    qs("button", t).textContent = `Trocar pela ${m.nome} (${String(m.gb).replace(".", ",")} GB)`; qs("button", t).onclick = tenta(async () => pinta(await api("baixar_ia", {qual: outra})));
  }
  clearTimeout(vigiaVersao);
  if (baixando || b.disabled) vigiaVersao = setTimeout(() => atualizar().catch(() => {}), 1500);
}
$("vBotao").onclick = tenta(async () => {
  if (est.atualizacao.fase === "pronta") { $("vTexto").textContent = "Instalando. O Kon vai fechar e abrir de novo."; pararOuvir(); await api("atualizacao", {acao: "instalar"}); return; }
  await api("atualizacao", {}); setTimeout(() => atualizar().catch(() => {}), 400);
});
$("iaPronta").onchange = tenta(async () => pinta(await api("config", {ia_pronta: $("iaPronta").checked})));
$("vSozinho").onchange = tenta(async () => pinta(await api("config", {atualizar_sozinho: $("vSozinho").checked})));

/* ---------- cérebro ---------- */
const MODOS = [["auto", "⚡", "Automático grátis", "Usa o Gemini e o Groq de graça. Se acabar o limite, passa para a IA do seu PC, que não tem limite."], ["escolho", "🎯", "Eu escolho a IA", "Claude, ChatGPT, Gemini ou Groq, no modelo que você quiser."], ["local", "🖥️", "No meu PC", "Sem limite, sem chave e sem custo. É mais básica."]];
let iaPintada = "";
function pintaIa(e, ia) {
  const modoIa = ["auto", "local"].includes(e.provedor) ? e.provedor : "escolho", p = e.provedores, quais = modoIa === "auto" ? ["gemini", "groq"] : modoIa === "local" ? [] : [e.provedor];
  $("campoIa").hidden = modoIa !== "escolho"; $("escolhaIa").hidden = modoIa === "auto";
  const aviso = quais.includes("gemini") ? " No plano grátis do Gemini, o Google pode usar o que você envia para melhorar os produtos dele." : "";
  $("iaEstado").textContent = modoIa !== "escolho" && e.ia_baixa && !e.ia_baixa.pronto ? "A inteligência do PC está sendo baixada, só desta vez. Se quiser conversar agora, cole uma chave grátis no modo Automático." : modoIa === "local" ? (e.ia ? "A IA do PC está pronta, sem limite. Nada sai deste PC quando você conversa com ela." : "Instale o Ollama, baixe um modelo nele e volte aqui.")
    : modoIa === "auto" ? (e.ia ? "Pronto. As chaves são opcionais: com elas as respostas ficam melhores, e a IA do PC cobre quando faltar." : "Crie uma chave grátis em um dos dois sites e cole aqui. Ela fica cifrada neste computador.") + aviso
    : e.ia ? `Pronto para usar o ${ia.nome}. ${["gemini", "groq"].includes(e.provedor) ? "Dentro do plano grátis não há cobrança." : `O uso é cobrado na sua conta em ${ia.site}.`}${aviso}` : `Sem chave, o Kon faz só os comandos do computador. Para conversar, crie uma chave em ${ia.site} e cole aqui. Ela fica cifrada neste computador.${aviso}`;
  const cara = JSON.stringify([modoIa, e.provedor, quais.map(q => p[q].tem_chave), e.ia]);
  if (cara === iaPintada) return; // não apaga uma chave que está sendo colada
  iaPintada = cara;
  $("modos").replaceChildren(...MODOS.map(([k, ic, n, d]) => cria("button", {type: "button", className: k === modoIa ? "on" : "", ariaPressed: String(k === modoIa), onclick: tenta(() => mudarModo(k))}, cria("span", {textContent: ic}), cria("b", {textContent: n}), cria("small", {textContent: d}))));
  $("chaves").replaceChildren(...quais.map(q => {
    const campo = cria("input", {type: "password", autocomplete: "off", placeholder: p[q].tem_chave ? "Chave já salva" : "Cole a chave aqui"});
    campo.dataset.chave = q;
    const salvar = tenta(async ev => { ev.preventDefault(); if (!campo.value.trim()) return recado("Cole a chave primeiro."); pinta(await api("config", {chave: campo.value, provedor: q})); campo.value = ""; recado("Chave salva."); });
    return cria("form", {className: "linha", onsubmit: salvar}, cria("label", {className: "campo"}, `${p[q].tem_chave ? "✓ " : ""}Chave do ${p[q].nome}`, campo), cria("button", {className: "pil cheia", textContent: "Salvar"}),
      p[q].tem_chave ? cria("button", {type: "button", className: "pil", textContent: "Remover", onclick: tenta(async () => { pinta(await api("config", {chave: "", provedor: q})); recado("Chave removida."); })})
        : cria("button", {type: "button", className: "pil", textContent: ["gemini", "groq"].includes(q) ? "Criar chave grátis" : "Criar chave", onclick: () => api("abrir", {ajuda: q})}));
  }), ...(modoIa === "local" && !e.ia ? [cria("div", {className: "linha"}, cria("button", {type: "button", className: "pil", textContent: "Baixar o Ollama", onclick: () => api("abrir", {ajuda: "local"})}), cria("button", {type: "button", className: "pil", textContent: "Procurar de novo", onclick: tenta(atualizar)}))] : []));
}
async function mudarModo(k) {
  const lembrado = pref("ultimaIa"), padrao = Object.keys(est.provedores.claude.modelos)[0];
  if (!["auto", "local"].includes(est.provedor)) pref("ultimaIa", est.modelo);
  const existe = Object.values(est.provedores).some(p => lembrado in p.modelos);
  pinta(await api("config", {modelo: k === "escolho" ? (existe ? lembrado : padrao) : k})); $("testado").textContent = "";
}
$("fTestar").onsubmit = async ev => {
  ev.preventDefault(); const b = qs("button", ev.target), s = $("testado");
  b.disabled = true; s.textContent = "Perguntando…";
  try { const r = await api("testar", {texto: ev.target.texto.value}); s.textContent = `${r.resposta}  (${r.ia}, ${String(r.segundos).replace(".", ",")} s)`; } catch (e) { s.textContent = e.message; }
  b.disabled = false;
};

/* ---------- e-mail e atalhos ---------- */
$("fEmail").onsubmit = async ev => { ev.preventDefault(); const f = ev.target; await tenta(async () => { recado("Conectando…"); pinta(await api("correio", {endereco: f.endereco.value, senha: f.senha.value})); recado("E-mail conectado."); })(); f.senha.value = ""; };
$("sairEmail").onclick = tenta(async () => { pinta(await api("correio", {sair: true})); recado("E-mail desconectado."); });
$("ajudaEmail").onclick = () => api("abrir", {ajuda: "email"});
formulario("fAtalho", "atalho", f => ({nome: f.nome.value, alvo: f.alvo.value}));
const escolheAlvo = tipo => tenta(async () => { const r = await api("atalho", {escolher: tipo}); if (r.caminho) $("fAtalho").alvo.value = r.caminho; });
$("escolheArquivo").onclick = escolheAlvo("arquivo"); $("escolhePasta").onclick = escolheAlvo("pasta");
const FUNCOES = [["🎵", "Música", "toca Djavan", "pausa a música", "próxima"], ["🔊", "Volume", "aumenta o som", "volume em 40%"], ["⛅", "Clima", "vai chover amanhã?", "como está o clima em Curitiba"], ["🗞️", "Notícias", "notícias", "notícias sobre tecnologia"], ["💱", "Cotações", "quanto está o dólar", "cotação do bitcoin", "100 euros em reais"], ["🧮", "Contas", "quanto é 15% de 230", "12 vezes 7 mais 3"], ["🌐", "Tradutor", "traduz para inglês bom dia meu amigo", "como se diz obrigado em japonês"], ["✅", "Tarefas", "adiciona tarefa comprar pão", "minhas tarefas"], ["🔔", "Lembretes", "me lembre de beber água em 30 minutos", "meus lembretes"], ["⏱️", "Timers e foco", "timer de 10 minutos", "modo foco 25"], ["📁", "Arquivos", "abre meu último download", "procura o arquivo relatório"], ["📬", "E-mail", "tenho e-mail novo?", "resume meus e-mails"], ["🎨", "Imagens", "cria uma imagem de um gato astronauta"], ["💬", "WhatsApp", "lê minhas mensagens", "responde a Ana dizendo já estou indo"], ["⬇️", "Baixar vídeo", "baixa o vídeo https://…"], ["🔒", "Tranca", "tranca o Kon"], ["🧠", "Memória", "guarde que sou vegetariano"], ["📋", "Copiados", "o que eu copiei?"], ["🖥️", "PC", "verifica meu PC", "tira um print", "brilho em 70%"], ["🚀", "Abrir", "abre a calculadora", "abre a pasta downloads"]];
$("funcoes").append(...FUNCOES.map(([ic, n, ...ex]) => cria("div", {className: "cx"}, cria("span", {textContent: ic}), cria("div", {}, cria("b", {textContent: n}), ...ex.map(x => cria("button", {type: "button", textContent: `“${x}”`, onclick: () => { abrir("inicio"); x.endsWith("…") ? ($("texto").value = x.slice(0, -9), $("texto").focus()) : enviar(x); }}))))));

/* ---------- conexões ---------- */
let msgPintadas = "";
function pintaConexoes(e) {
  $("lerWhats").checked = e.whatsapp;
  const cara = JSON.stringify([e.whatsapp, e.mensagens.map(m => m.id)]);
  if (cara !== msgPintadas) { // não apaga uma resposta que está sendo escrita
    const escritas = Object.fromEntries(todos("#mensagens .msg").map(m => [m.dataset.id, qs("input", m).value]));
    msgPintadas = cara;
    encher("mensagens", e.mensagens.map(m => {
      const campo = cria("input", {placeholder: "Sua resposta", ariaLabel: "Resposta para " + m.de, value: escritas[m.id] || "", autocomplete: "off"});
      const sugerir = cria("button", {type: "button", className: "pil", textContent: "Sugerir", onclick: async () => { sugerir.disabled = true; sugerir.textContent = "Pensando…"; await tenta(async () => { campo.value = (await api("recado", {id: m.id, sugerir: true})).resposta; })(); sugerir.disabled = false; sugerir.textContent = "Sugerir"; }});
      const caixa = cria("div", {className: "msg"}, cria("div", {}, cria("b", {textContent: m.de, style: "flex:1"}), cria("small", {textContent: m.hora})), cria("p", {textContent: m.texto}),
        cria("div", {}, campo, sugerir, cria("button", {type: "button", className: "pil cheia", textContent: "Abrir no WhatsApp", onclick: tenta(async () => recado((await api("recado", {id: m.id, texto: campo.value})).resposta))})));
      caixa.dataset.id = m.id; return caixa;
    }), e.whatsapp ? "As próximas mensagens aparecem aqui." : "Ligue a opção acima para começar.");
  }
  for (const f of todos(".conexao")) {
    const nome = f.dataset.servico, mostra = e.conexoes[nome], tem = mostra !== undefined;
    qs(".ligado", f).hidden = qs(".sair", f).hidden = !tem; qs(".ligado", f).textContent = "● " + mostra;
    qs(".desligado", f).hidden = tem && nome !== "zapier";
    if (nome === "telegram") qs(".extra", f).replaceChildren(...(e.codigo_telegram ? [cria("p", {className: "suave", textContent: `Abra ${mostra} no Telegram do celular e mande este código:`}), cria("div", {className: "codigo", textContent: e.codigo_telegram})] : tem ? [cria("p", {textContent: "Celular ligado. Ações do Acesso completo só funcionam no PC."})] : []));
  }
  const trancou = e.trancado && $("trava").hidden;
  $("trava").hidden = !e.trancado; $("menu").inert = $("corpo").inert = e.trancado; $("usarHello").hidden = !e.hello;
  $("pinAtual").hidden = $("tirarPin").hidden = $("trancar").hidden = !e.tem_pin;
  if (trancou) { conversa = null; todos(".papo").forEach(p => p.replaceChildren()); $("pin").value = ""; $("pinErro").textContent = ""; pararOuvir(); }
}
$("lerWhats").onchange = async () => { try { pinta(await api("config", {whatsapp: $("lerWhats").checked})); } catch (e) { $("lerWhats").checked = false; recado(e.message); } };
for (const f of todos(".conexao")) {
  const servico = f.dataset.servico;
  f.onsubmit = async ev => {
    ev.preventDefault(); recado("Conectando…");
    await tenta(async () => { pinta(await api("conectar", {servico, ...Object.fromEntries(new FormData(f))})); recado("Conectado."); f.reset(); })();
    if (f.chave) f.chave.value = "";
  };
  qs(".sair", f).onclick = tenta(async () => { pinta(await api("conectar", {servico, sair: true})); recado("Desconectado."); });
  qs("[data-ajuda]", f).onclick = () => api("abrir", {ajuda: servico});
}
/* ---------- tranca ---------- */
async function destrancar(como) {
  try { pinta(await api("tranca", {acao: "destrancar", ...como})); $("texto").focus(); vigiar(); } catch (e) { $("pinErro").textContent = e.message; }
  $("pin").value = "";
}
$("trava").onsubmit = ev => { ev.preventDefault(); destrancar({pin: $("pin").value}); };
$("usarHello").onclick = () => destrancar({hello: true}); $("travaFecha").onclick = recolher;
$("cxTranca").onsubmit = async ev => { ev.preventDefault(); const f = ev.target; await tenta(async () => { pinta(await api("tranca", {acao: "definir", novo: f.novo.value, pin: f.pin.value})); recado("PIN salvo. O Kon vai abrir trancado."); })(); f.reset(); };
$("tirarPin").onclick = tenta(async () => { pinta(await api("tranca", {acao: "definir", novo: null, pin: $("cxTranca").pin.value})); $("cxTranca").reset(); recado("PIN removido."); });
$("trancar").onclick = tenta(async () => pinta(await api("tranca", {acao: "trancar"})));

/* ---------- gaveta ---------- */
const peso = b => b < 1024 ? b + " bytes" : b < 1048576 ? Math.round(b / 1024) + " KB" : (b / 1048576).toFixed(1).replace(".", ",") + " MB";
function pintaGaveta(e) {
  const faz = (acao, nome) => tenta(async () => { const r = await api("gaveta", {acao, nome}); pinta(r); recado(r.resposta); });
  $("guardados").replaceChildren(...e.gaveta.map(g => cria("div", {className: "it"}, cria("span", {textContent: g.link ? "🔗" : /\.(png|jpe?g|gif|webp)$/i.test(g.nome) ? "🖼️" : "📄"}), duas(g.link ? g.nome.replace(/\.url$/, "") : g.nome, g.link ? "Link" : peso(g.tamanho)),
    cria("button", {type: "button", className: "pil", textContent: "Abrir", onclick: faz("abrir", g.nome)}), cria("button", {type: "button", className: "pil", textContent: "Copiar", title: "Depois cole com Ctrl+V no WhatsApp, no e-mail ou em uma pasta", onclick: faz("copiar", g.nome)}), cria("button", {type: "button", className: "x", ariaLabel: "Tirar da gaveta", title: "Tirar da gaveta", onclick: faz("apagar", g.nome)}, icone("x")))));
}
async function cru(rota, corpo) {
  const r = await fetch("/api/" + rota, {method: "POST", headers: {"X-Braz": SENHA}, body: corpo}), j = await r.json();
  if (!r.ok) throw new Error(j.erro || "Falha.");
  return j;
}
const guardar = tenta(async arquivos => {
  for (const f of arquivos) {
    if (f.size > 500 * 1048576) throw new Error(`${curta(f.name)} passa de 500 MB.`);
    recado(`Guardando ${curta(f.name)}…`); pinta(await cru("guardar?nome=" + encodeURIComponent(f.name), f));
  }
  recado(arquivos.length === 1 ? "Guardado na gaveta." : `${arquivos.length} arquivos guardados na gaveta.`);
});
$("gavetaMais").onclick = () => $("gavetaArquivo").click(); $("gavetaPasta").onclick = () => api("gaveta", {acao: "pasta"});
$("gavetaArquivo").onchange = e => { guardar([...e.target.files]); e.target.value = ""; };
addEventListener("dragover", e => { e.preventDefault(); if (!aberto || !["copiados", "inicio", "conversa"].includes(secao)) abrir("copiados", false); $("gaveta").classList.add("sobre"); });
addEventListener("dragleave", e => { if (!e.relatedTarget) $("gaveta").classList.remove("sobre"); });
addEventListener("drop", tenta(async e => {
  e.preventDefault(); $("gaveta").classList.remove("sobre");
  const arquivos = [...e.dataTransfer.files], link = e.dataTransfer.getData("text/uri-list").split("\n").find(l => /^https?:/.test(l));
  if (secao !== "copiados" && arquivos.length) return anexa(arquivos); // na conversa, o arquivo vai para a IA ler
  if (arquivos.length) return guardar(arquivos);
  if (link) { abrir("copiados"); pinta(await api("gaveta", {link: link.trim()})); recado("Link guardado na gaveta."); }
}));

/* ---------- mapa da memória ---------- */
const GRUPOS = [["Pessoas", "👥", "#ff5ca8", /\b(amig|m[ãa]e|pai|irm[ãa]|filh|espos|marid|namorad|av[óô]|ti[oa]\b|prim[oa]|chef|cachorr|gat[oa]|chama)/i], ["Saúde", "❤️", "#ff4b40", /al[eé]rgi|rem[eé]dio|vegetarian|vegan|diabet|m[eé]dic|dieta|academia|sa[uú]de/i], ["Trabalho", "💼", "#38c6f4", /trabalh|empresa|reuni|client|projet|empreg|escola|faculdade|estud|curso/i], ["Lugares", "📍", "#32d35c", /\bmor[oa]\b|cidade|casa|viag|nasci|endere|bairro/i], ["Gostos", "⭐", "#ffc93c", /gost|ador|preferid|favorit|time|m[uú]sica|filme|jog|am[oa]\b|odei/i], ["Outros", "💭", "#a99cff", /./]];
let memoriaEmMapa = true, memoriaEscolhida = null;
function pintaMapa() {
  const lista = est?.memorias || [], busca = $("procuraMemoria").value.trim().toLowerCase(), S = (t, a, ...f) => { const e = document.createElementNS("http://www.w3.org/2000/svg", t); for (const k in a) e.setAttribute(k, a[k]); e.append(...f); return e; };
  $("quantasMemorias").textContent = lista.length === 1 ? "1 lembrança" : lista.length + " lembranças";
  $("mapaMemoria").hidden = !memoriaEmMapa; $("memorias").hidden = memoriaEmMapa;
  $("verMapa").ariaPressed = String(memoriaEmMapa); $("verLista").ariaPressed = String(!memoriaEmMapa);
  todos("#memorias .it").forEach(l => l.hidden = busca && !l.textContent.toLowerCase().includes(busca));
  const svg = qs("#mapaMemoria svg"), grupos = GRUPOS.map(g => [...g, []]);
  lista.forEach(m => grupos.find(g => g[3].test(m.texto))[4].push(m));
  const cheios = grupos.filter(g => g[4].length), partes = [];
  cheios.forEach(([nome, ic, cor, , ms], i) => {
    const ang = i / cheios.length * 2 * Math.PI - Math.PI / 2, sozinho = cheios.length === 1, cx = 420 + (sozinho ? 0 : Math.cos(ang) * 265), cy = 200 + (sozinho ? 0 : Math.sin(ang) * 112);
    partes.push(S("path", {d: `M420 200L${cx} ${cy}`, stroke: "#ffffff1c"}));
    ms.slice(-24).forEach((m, k, todas) => {
      const volta = Math.floor(k / 9), nesta = Math.min(9, todas.length - volta * 9), a = k % 9 / nesta * 2 * Math.PI + volta * .35 + i, r = 40 + volta * 19, x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r;
      const acha = !busca || m.texto.toLowerCase().includes(busca), ponto = S("circle", {cx: x, cy: y, r: memoriaEscolhida === m.id ? 9 : 6.5, fill: cor, class: "mem" + (acha ? "" : " fraca"), tabindex: 0, role: "button", "aria-label": m.texto});
      const mostra = () => { if (memoriaEscolhida !== m.id) $("mapaDica").textContent = m.texto; }, escolhe = () => { memoriaEscolhida = m.id; pintaMapa(); };
      ponto.onpointerenter = ponto.onfocus = mostra; ponto.onpointerleave = dicaDoMapa; ponto.onclick = escolhe; ponto.onkeydown = e => { if (e.key === "Enter") escolhe(); };
      partes.push(S("path", {d: `M${cx} ${cy}L${x} ${y}`, stroke: cor + "40"}), ponto);
    });
    partes.push(S("circle", {cx, cy, r: 17, fill: cor + "33", stroke: cor}), S("text", {x: cx, y: cy + 5.5, "text-anchor": "middle", "font-size": 16}, ic), S("text", {x: cx, y: Math.min(394, cy + 40 + Math.ceil(Math.min(24, ms.length) / 9) * 19), "text-anchor": "middle", class: "nome"}, nome));
  });
  if (cheios.length > 1) partes.push(S("circle", {cx: 420, cy: 200, r: 22, fill: "#ff7d47"}), S("text", {x: 420, y: 205, "text-anchor": "middle", class: "nome", style: "fill:#1b0a03"}, "Você"));
  if (!cheios.length) partes.push(S("text", {x: 420, y: 200, "text-anchor": "middle", class: "nome"}, "Nada guardado. Diga “guarde que” e o que ele deve lembrar."));
  svg.replaceChildren(...partes);
  dicaDoMapa();
}
function dicaDoMapa() {
  const lista = est?.memorias || [], m = lista.find(m => m.id === memoriaEscolhida);
  $("mapaDica").replaceChildren(m ? m.texto : lista.length ? "Passe o mouse em um ponto para ler." : "", ...(m ? [cria("button", {className: "pil", textContent: "Esquecer", onclick: async () => { memoriaEscolhida = null; pinta(await api("apagar", {lista: "memorias", id: m.id})); }})] : []));
}
$("procuraMemoria").oninput = pintaMapa;
$("verMapa").onclick = () => { memoriaEmMapa = true; pintaMapa(); }; $("verLista").onclick = () => { memoriaEmMapa = false; pintaMapa(); };

/* ---------- busca no painel ---------- */
const PROCURAVEIS = [...Object.entries(SECOES).map(([k, t]) => [t, [SETORES[setorDe(k)]?.[0], SUB[k]].filter(Boolean).join(" · "), () => abrir(k)]),
  ...[["Seu nome", "aNome"], ["Cidade do clima", "aCidade"], ["Música preferida", "aPreferida"], ["Qual IA usar, chave da API, Gemini, Groq, ChatGPT, Claude", "modos"], ["Pesquisar na web", "web"], ["Atender “Kon”", "vigia"], ["Ler respostas em voz alta", "falar"], ["Continuar ouvindo", "seguir"], ["Trocar a voz", "voz"], ["Esconder a ilha", "sumir"], ["Tarefas no canto da tela", "verAba"], ["E-mail, Gmail", "cxEmail"], ["Tranca, PIN, rosto, Windows Hello", "cxTranca"], ["Contatos do WhatsApp", "cNome"], ["Encerrar o Kon", "encerrar"]].map(([t, id]) => [t, "Configurações", () => { abrir("ajustes"); $(id).scrollIntoView({block: "center"}); $(id).focus?.(); }]),
  ...["Cor do robozinho", "Olhos", "Acessórios, coroa, boné, laço", "Tamanho na ilha"].map(t => [t, "Meu Kon", () => abrir("robo")]), ...FUNCOES.map(f => [f[1], f.slice(2).join(", "), () => abrir("funcoes")])];
const liso = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
$("busca").oninput = () => {
  const q = liso($("busca").value.trim()), achou = q ? PROCURAVEIS.filter(p => q.split(/\s+/).every(w => liso(p[0] + " " + p[1]).includes(w))).sort((a, b) => liso(b[0]).includes(q) - liso(a[0]).includes(q)).slice(0, 9) : []; // primeiro o que tem a busca no nome
  qs("#menu nav").hidden = !!q; $("buscados").hidden = !q;
  $("buscados").replaceChildren(...(achou.length ? achou.map(p => cria("button", {onclick: () => { $("busca").value = ""; $("busca").oninput(); p[2](); }}, cria("b", {textContent: p[0]}), cria("small", {className: "corta", textContent: p[1]}))) : [cria("p", {className: "vazio", textContent: "Nada encontrado."})]));
};
$("busca").onkeydown = e => { if (e.key === "Enter") qs("#buscados button")?.click(); if (e.key === "Escape" && $("busca").value) { e.stopPropagation(); $("busca").value = ""; $("busca").oninput(); } };
document.addEventListener("keydown", e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k" && aberto) { e.preventDefault(); $("busca").focus(); } });

/* ---------- gravação da tela ---------- */
async function listarCameras() {
  const todas = (await navigator.mediaDevices.enumerateDevices().catch(() => [])).filter(d => d.kind === "videoinput"), antes = $("gCamera").value;
  $("gCam").disabled = !todas.length; $("gCamQual").hidden = !$("gCam").checked || todas.length < 2;
  $("gCamera").replaceChildren(...todas.map((d, i) => new Option(d.label || "Câmera " + (i + 1), d.deviceId, false, d.deviceId === antes)));
}
$("gCam").onchange = listarCameras;
/* Junta a tela e a webcam (um círculo no canto) em uma imagem só. */
async function comWebcam(tela, camera, fps) {
  const video = async s => { const v = Object.assign(document.createElement("video"), {srcObject: s, muted: true, playsInline: true}); await v.play(); return v; };
  const a = await video(tela), b = await video(camera), c = document.createElement("canvas"), x = c.getContext("2d", {alpha: false});
  const desenha = () => {
    if (c.width !== a.videoWidth || c.height !== a.videoHeight) { c.width = a.videoWidth; c.height = a.videoHeight; }
    x.drawImage(a, 0, 0);
    const r = c.height * .13, cx = c.width - r * 1.3, cy = c.height - r * 1.5, k = 2 * r / Math.min(b.videoWidth, b.videoHeight), l = b.videoWidth * k, h = b.videoHeight * k;
    x.save(); x.beginPath(); x.arc(cx, cy, r, 0, 7); x.clip(); x.translate(cx, cy); x.scale(-1, 1); x.drawImage(b, -l / 2, -h / 2, l, h); x.restore();
    x.lineWidth = r * .06; x.strokeStyle = "#ff7d47"; x.beginPath(); x.arc(cx, cy, r, 0, 7); x.stroke();
  };
  desenha();
  const relogio = setInterval(desenha, 1000 / fps);
  return {trilha: c.captureStream(fps).getVideoTracks()[0], parar: () => { clearInterval(relogio); a.srcObject = b.srcObject = null; }};
}
async function gravarTela() {
  if (gravacao) return;
  const fps = +$("gFps").value, altura = +$("gRes").value, som = $("gSom").checked, comMic = $("gMic").checked, esconde = $("gEsconde").checked;
  let tela, mic = null, ctx = null, camera = null, junto = null;
  try { tela = await navigator.mediaDevices.getDisplayMedia({video: {displaySurface: "monitor", frameRate: {ideal: fps, max: fps}, ...(altura ? {height: {max: altura}} : {})}, audio: som, systemAudio: "include", monitorTypeSurfaces: "include"}); }
  catch (e) { if (e.name === "NotAllowedError") return recado("Gravação cancelada."); throw new Error("Não consegui gravar a tela."); }
  try {
    if (comMic) mic = await navigator.mediaDevices.getUserMedia({audio: true}).catch(() => { recado("Sem acesso ao microfone. Gravando sem ele."); return null; });
    const audios = [tela, mic].filter(s => s?.getAudioTracks().length), trilhas = [...tela.getVideoTracks()];
    if ($("gCam").checked) {
      camera = await navigator.mediaDevices.getUserMedia({video: {deviceId: $("gCamera").value || undefined, width: {ideal: 1280}}}).catch(() => { recado("Não consegui abrir a webcam. Gravando sem ela."); return null; });
      if (camera) { junto = await comWebcam(tela, camera, fps); trilhas[0] = junto.trilha; }
    }
    if (audios.length) { ctx = new AudioContext(); const saida = ctx.createMediaStreamDestination(); audios.forEach(s => ctx.createMediaStreamSource(new MediaStream(s.getAudioTracks())).connect(saida)); trilhas.push(...saida.stream.getAudioTracks()); }
    const tipos = {mp4: ["video/mp4;codecs=avc1.640033,mp4a.40.2", "video/mp4;codecs=avc1.640033,opus", "video/mp4"], webm: ["video/webm;codecs=vp9,opus", "video/webm"]};
    const mime = [...tipos[$("gFormato").value], ...tipos.webm].find(t => MediaRecorder.isTypeSupported(t)), formato = mime.includes("mp4") ? "mp4" : "webm";
    const g = new MediaRecorder(new MediaStream(trilhas), {mimeType: mime, videoBitsPerSecond: (altura && altura <= 720 ? 6 : 14) * 1e6 * (fps > 30 ? 1.5 : 1)}), id = Math.random().toString(36).slice(2).padEnd(10, "0").slice(0, 12), comeco = Date.now();
    let fila = Promise.resolve(), falha = null;
    const limpa = () => { junto?.parar(); [tela, mic, camera].forEach(s => s?.getTracks().forEach(t => t.stop())); ctx?.close(); clearInterval(relogioG); gravacao = null; };
    const envia = (dados, fim) => { fila = fila.then(() => falha ? null : cru(`gravacao?id=${id}&formato=${formato}&fim=${fim ? 1 : 0}`, dados)).catch(e => { falha ||= e; if (g.state !== "inactive") g.stop(); }); return fila; };
    g.ondataavailable = e => { if (e.data.size) envia(e.data, false); };
    g.onstop = async () => {
      limpa(); const r = await envia(new Blob([]), true);
      const t = falha ? falha.message : "Gravação salva em Vídeos, na pasta Kon.";
      $("gravado").replaceChildren(...(r?.nome ? [cria("div", {className: "it"}, cria("span", {textContent: "🎬"}), duas(r.nome, r.pasta), cria("button", {className: "pil", textContent: "Abrir", onclick: () => api("abrir", {achado: 0})}))] : []));
      if (!falha) expressar("conseguiu"); abrir("gravar", false); $("sub").textContent = t; dizer(t);
    };
    const tempo = () => { $("gTempo").textContent = "Gravando " + contagem((Date.now() - comeco) / 1000); }, relogioG = setInterval(tempo, 500);
    tela.getVideoTracks()[0].onended = () => { if (g.state !== "inactive") g.stop(); };
    gravacao = {esconde, parar: () => { if (g.state !== "inactive") g.stop(); }};
    tempo(); g.start(1500); recolher();
  } catch (e) { junto?.parar(); [tela, mic, camera].forEach(s => s?.getTracks().forEach(t => t.stop())); gravacao = null; throw e; }
}

/* ---------- novidades do servidor ---------- */
function aviso(e) {
  const externo = !["timer", "lembrete"].includes(e.motivo); // mensagem do WhatsApp ou vídeo baixado
  if (!externo) { balao("braz", (e.motivo === "timer" ? "" : "Lembrete: ") + e.texto); $("sino").classList.add("sinal"); }
  atualizar().catch(() => {});
  if (fase === "ouvindo" || fase === "pensando" || emCurso || atual === "vPedido") return;
  jornal = null; geracao++;
  expressar("surpreso", 4000);
  $("aIcone").textContent = {timer: "⏱️", whatsapp: "💬", video: "🎬"}[e.motivo] || "🔔"; $("aRot").textContent = `${e.rotulo || (e.motivo === "timer" ? "Timer" : "Lembrete")} · ${e.hora}`; $("aTexto").textContent = e.texto;
  bipe();
  if (!aberto) mostrar("vAviso", 0, Math.max(96, $("aTexto").scrollHeight + 60));
  dizer(e.fala || (e.motivo === "timer" ? e.texto : "Lembrete: " + e.texto), () => { vigiar(); if (!aberto) porUmTempo(externo ? 9000 : 60000); }, true);
}
function bipe() {
  try {
    const c = new AudioContext(), t = c.currentTime;
    [880, 1175, 1568].forEach((f, i) => { const o = c.createOscillator(), g = c.createGain(); o.frequency.value = f; g.gain.setValueAtTime(0, t + i * .13); g.gain.linearRampToValueAtTime(.14, t + i * .13 + .02); g.gain.exponentialRampToValueAtTime(.001, t + i * .13 + .5); o.connect(g).connect(c.destination); o.start(t + i * .13); o.stop(t + i * .13 + .55); });
    setTimeout(() => c.close(), 1500);
  } catch {}
}
function musicaMudou(m) {
  const nova = m?.tocando && m.titulo !== est.musica?.titulo;
  est.musica = m; pintaMusica(); contar();
  if (aberto || fase !== "parado" && fase !== "vigiando" || jornal) return;
  if (nova) { expressar("descolado", 4500); mostrar("vMusica"); porUmTempo(4500); }
  else if (["vRepouso", "vMini"].includes(atual)) repousar();
}
async function novidades() {
  let n = -1, falhas = 0;
  while (true) {
    try {
      const r = await api("eventos?desde=" + n);
      const primeira = n < 0; n = r.n; falhas = 0;
      if (primeira) { await atualizar(); repousar(); vigiar(); continue; }
      for (const e of r.eventos) {
        if (e.tipo === "aviso") aviso(e);
        else if (e.tipo === "musica") musicaMudou(e.musica);
        else if (e.tipo === "chamar") gravacao?.esconde ? gravacao.parar() : falarComBraz();
        else if (e.tipo === "painel") abrir("inicio");
        else if (["copiados", "mudou"].includes(e.tipo)) atualizar();
      }
    } catch { if (++falhas === 6) falhar("O Kon foi encerrado. Abra o aplicativo de novo."); await espera(falhas > 5 ? 5000 : 1000); }
  }
}
$("oPadrao").onclick = () => mudarRobo({...ROBO_PADRAO});
pintaRobo();
todos(".v").forEach(e => e.inert = true);
speechSynthesis.onvoiceschanged = listarVozes;
listarVozes();
mudar("parado");
novidades();
