"use strict";
/* O robozinho do Kon: aparência, expressões, brincadeiras e o passeio fora da ilha. */
const ROBO_PADRAO = {corpo: "#ffffff", visor: "", cor: "#0b0b10", tipo: "barra", acessorio: "nenhum", antena: false, tamanho: "M", animar: true, piscar: true, brincar: true};
const CORES_CORPO = ["#ffffff", "#bdf5dc", "#ffdcb0", "#d9ccff", "#eaf59a", "#b5e5ff", "#ffc9de", "#8ea3bd", "#ffd84d", "#ff8c5a"];
const CORES_VISOR = ["", "#0b0b10", "#1d2740", "#37246b", "#123c36", "#4a1d22", "#eaf6ff"];
const CORES_OLHOS = ["#0b0b10", "#7ee81f", "#38c6f4", "#ff72d2", "#ffd52e", "#ffffff", "#ff4b40", "#9a7bff", "#ff7d47"];
const OLHOS = {barra: "Clássicos", redondos: "Redondos", ovais: "Ovais", pixel: "Pixel", grandes: "Grandões", tracinho: "Tracinho"};
const ACESSORIOS = {nenhum: "Nenhum", festa: "Chapéu de festa", coroa: "Coroa", fones: "Fones", laco: "Laço", gorro: "Gorro", bone: "Boné", oculos: "Óculos", aureola: "Auréola", chifres: "Chifrinhos", flor: "Florzinha", natal: "Gorro de Natal"};
const EXPRESSOES = {repouso: "Repouso", ouvindo: "Ouvindo", pensando: "Pensando", falando: "Falando", feliz: "Feliz", rindo: "Rindo", carinho: "Carinho", descolado: "Descolado", surpreso: "Surpreso", bravo: "Bravo", chorando: "Chorando", dormindo: "Dormindo", tonto: "Tonto", conseguiu: "Conseguiu!"};

let robo = {...ROBO_PADRAO, ...JSON.parse(localStorage.getItem("robo") || "{}")};
const corCerta = (c, reserva) => /^#[0-9a-f]{6}$/i.test(c) ? c : reserva;

function desenhoRobo(r, exp = "repouso") {
  const visor = r.visor ? corCerta(r.visor, "#0b0b10") : "", corpo = exp === "bravo" ? "#ff7a5c" : corCerta(r.corpo, "#ffffff"), c = corCerta(r.cor, "#0b0b10");
  const X = [21.6, 38.4], y = 37, par = f => X.map(f).join(""), traco = `fill="none" stroke="${c}" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"`;
  const normais = {
    barra: x => `<rect x="${x - 3.4}" y="${y - 6.5}" width="6.8" height="13" rx="3.4" fill="${c}"/>`,
    redondos: x => `<circle cx="${x}" cy="${y}" r="5.4" fill="${c}"/>`,
    ovais: x => `<ellipse cx="${x}" cy="${y}" rx="4.3" ry="6.8" fill="${c}"/>`,
    pixel: x => `<path d="M${x - 4} ${y - 5}h8v10h-8z" fill="${c}"/>`,
    grandes: x => `<circle cx="${x}" cy="${y}" r="7.4" fill="${c}"/><circle cx="${x + 1}" cy="${y}" r="3.2" fill="${visor || corpo}"/>`,
    tracinho: x => `<rect x="${x - 5}" y="${y - 1.8}" width="10" height="3.6" rx="1.8" fill="${c}"/>`,
  }[r.tipo] || (() => "");
  const boca = d => `<path d="${d}" ${traco} stroke-width="2.6"/>`;
  const olhos = {
    ouvindo: () => `<g transform="translate(30 37) scale(1.14) translate(-30 -37)">${par(normais)}</g>`,
    pensando: () => `<g transform="translate(3 -3)">${par(normais)}</g>`,
    falando: () => `<g transform="translate(0 -2.500)">${par(normais)}</g><rect class="boca" x="26" y="46" width="8" height="3.4" rx="1.700" fill="${c}"/>`,
    feliz: () => par(x => `<path d="M${x - 5} ${y + 3}Q${x} ${y - 8} ${x + 5} ${y + 3}" ${traco}/>`),
    rindo: () => `<path d="M17.500 33l7 4-7 4M42.500 33l-7 4 7 4" ${traco}/>` + boca("M26 45q4 5 8 0"),
    carinho: () => par(x => `<path d="M${x} ${y + 6}l-5.500-5.500a3.500 3.500 0 0 1 5.500-4.500 3.500 3.500 0 0 1 5.500 4.500z" fill="#ff4b8a"/>`),
    descolado: () => `<path d="M12 31h36v3q-1 9-8.500 9T31 35h-2q-1 8-8.500 8T12 34z" fill="${visor ? "#ffffff" : "#0b0b10"}"/><path d="M16 34l4 5M36 34l4 5" stroke="${visor ? "#0b0b10" : "#ffffff"}" stroke-width="1.800" stroke-linecap="round"/>`,
    surpreso: () => par(x => `<circle cx="${x}" cy="${y - 1}" r="5.600" ${traco}/>`) + `<ellipse cx="30" cy="46" rx="2.600" ry="3" fill="${c}"/>`,
    bravo: () => par(normais) + `<path d="M15 28l10 4.500M45 28l-10 4.500" fill="none" stroke="${visor ? c : "#0b0b10"}" stroke-width="3.400" stroke-linecap="round"/>`,
    chorando: () => par(x => `<path d="M${x - 5} ${y - 3}Q${x} ${y + 5} ${x + 5} ${y - 3}" ${traco}/>`) + par(x => `<path class="lagrima" d="M${x} ${y + 4}q4 6 0 8q-4-2 0-8z" fill="#38c6f4"/>`),
    dormindo: () => par(x => `<path d="M${x - 5} ${y}h10" ${traco}/>`) + `<g class="zzz" fill="none" stroke="#9fb6ff" stroke-width="2.200" stroke-linecap="round" stroke-linejoin="round"><path d="M46 12h5l-5 6h5"/><path d="M54 2h4l-4 5h4"/></g>`,
    tonto: () => par(x => `<path d="M${x - 4} ${y - 4}l8 8M${x + 4} ${y - 4}l-8 8" ${traco}/>`) + boca("M24 47q3-3 6 0t6 0"),
    conseguiu: () => par(x => `<path d="M${x} ${y - 7}l2 5h5l-4 3.400 1.600 5.600-4.600-3.400-4.600 3.400 1.600-5.600-4-3.400h5z" fill="${visor ? "#ffd52e" : "#ff9d00"}"/>`),
  }[exp] || (() => par(normais));
  const atras = {fones: `<path d="M5 37a25 25 0 0 1 50 0" fill="none" stroke="#3b3b47" stroke-width="4.500"/>`, chifres: `<path d="M12 22Q6 12 10 6q3 8 12 11zM48 22q6-10 2-16-3 8-12 11z" fill="#ff4b40"/>`}[r.acessorio] || "";
  const frente = {
    festa: `<path d="M20 19L30-5l10 24z" fill="#ff5ca8"/><path d="M24.500 9l9 4M22 15l12 4" stroke="#ffd52e" stroke-width="2.600"/><circle cx="30" cy="-5" r="3.400" fill="#38c6f4"/>`,
    coroa: `<path d="M16 19L13.500 3l8.500 7 8-10 8 10 8.500-7L44 19z" fill="#ffc21f"/><path d="M16 19h28v-3.500H15.500z" fill="#e79a00"/><circle cx="30" cy="11" r="2.300" fill="#ff4b40"/>`,
    fones: `<rect x="-1" y="29" width="8" height="17" rx="4" fill="#ff4b8a"/><rect x="53" y="29" width="8" height="17" rx="4" fill="#ff4b8a"/>`,
    laco: `<path d="M42 15L31 8v14zM42 15l11-7v14z" fill="#ff5ca8"/><circle cx="42" cy="15" r="3.400" fill="#d92f7f"/>`,
    gorro: `<path d="M11 21Q11 1 30 1t19 20z" fill="#2f7bff"/><rect x="8" y="16.500" width="44" height="6.500" rx="3.200" fill="#1c55c0"/><circle cx="30" cy="0" r="4.200" fill="#dbe8ff"/>`,
    bone: `<path d="M10 21Q10 3 30 3t20 18z" fill="#28b45a"/><path d="M30 17h27q4 5-1 6H30z" fill="#1a8b43"/><circle cx="30" cy="3" r="2.200" fill="#1a8b43"/>`,
    oculos: `<g fill="none" stroke="${visor ? "#ffffff" : "#33333f"}" stroke-width="2.400"><circle cx="21.600" cy="37" r="9"/><circle cx="38.400" cy="37" r="9"/><path d="M4 34l8.600 1.500M56 34l-8.600 1.500"/></g>`,
    aureola: `<ellipse cx="30" cy="7" rx="14" ry="4.300" fill="none" stroke="#ffd52e" stroke-width="3.200"/>`,
    flor: `<g transform="translate(44 16)">${[0, 72, 144, 216, 288].map(a => `<circle r="4.200" cy="-5" transform="rotate(${a})" fill="#ff9ad0"/>`).join("")}<circle r="3.400" fill="#ffd52e"/></g>`,
    natal: `<path d="M10 20Q13 2 31 0q15-1 24 14l-6 3q-3-6-7-7l5 11z" fill="#e5303a"/><rect x="7" y="16" width="46" height="7" rx="3.500" fill="#fff"/><circle cx="53" cy="17" r="4.500" fill="#fff"/>`,
  }[r.acessorio] || "";
  const antena = r.antena ? `<path d="M45 20l5-12" stroke="${corpo}" stroke-width="3" stroke-linecap="round"/><circle cx="51" cy="5" r="4.200" fill="${c === "#0b0b10" ? "#ff7d47" : c}"/>` : "";
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="-4 -10 68 70" aria-hidden="true">${atras}${antena}<rect x="4" y="18" width="52" height="38" rx="14" fill="${corpo}"/>${visor ? `<rect x="10" y="24.500" width="40" height="27" rx="12" fill="${visor}"/>` : ""}<g class="olhos">${olhos()}</g>${frente}</svg>`;
}

/* ---------- expressão do momento ---------- */
let expBase = "repouso", expTemp = "", expRelogio = 0, sono = false, mexeuEm = Date.now(), brincouEm = Date.now();
const expAtual = () => expTemp || (expBase === "repouso" && sono ? "dormindo" : expBase);
function pintaRobo() {
  const e = expAtual();
  for (const s of document.querySelectorAll(".rosto")) {
    const quer = s.dataset.exp || e, d = desenhoRobo(s.robo || robo, quer);
    if (s.desenho !== d) { s.desenho = d; s.innerHTML = d; s.className = "rosto e-" + quer + (s.classList.contains("mini") ? " mini" : ""); }
  }
  document.body.classList.toggle("semAnimar", !robo.animar);
  document.body.dataset.tam = robo.tamanho;
  document.body.classList.toggle("chapeu", robo.antena || !["nenhum", "fones", "oculos"].includes(robo.acessorio)); // desce um pouco para caber
  if (solto) medirSolto();
}
function expressar(e, ms = 2500) {
  clearTimeout(expRelogio); expTemp = e; pintaRobo();
  expRelogio = setTimeout(() => { expTemp = ""; pintaRobo(); }, ms);
}
function faseDoRobo(f) { expBase = ["ouvindo", "pensando", "falando"].includes(f) ? f : "repouso"; if (expBase !== "repouso") acordar(); pintaRobo(); }
function acordar() { mexeuEm = Date.now(); if (sono) { sono = false; pintaRobo(); } }
addEventListener("pointerdown", acordar, true); addEventListener("keydown", acordar, true);
setInterval(() => {
  if (!robo.brincar || !robo.animar || expBase !== "repouso" || solto || aberto) return;
  const agora = Date.now();
  if (!sono && agora - mexeuEm > 300000) { sono = true; pintaRobo(); }
  if (!sono && agora - brincouEm > 40000) { brincouEm = agora; expressar(["feliz", "pensando", "rindo", "descolado"][Math.floor(Math.random() * 4)], 1800); }
}, 5000);
/* Animação infinita obriga o Edge a redesenhar a janela 60 vezes por segundo, mesmo sem nada se mexer.
   Por isso piscar, roncar e as barrinhas da música são movimentos curtos, com a janela quieta entre eles. */
function porInstante(classe, ms) { document.body.classList.add(classe); setTimeout(() => document.body.classList.remove(classe), ms); }
/* Parado, o piscar tem poucos quadros: em um monitor de 180 Hz, a animação do Edge desenharia 50. Ouvindo ou com o painel aberto, é liso. */
async function piscar() {
  const olhos = todos(".v.on .e-repouso .olhos,.v.on .e-ouvindo .olhos,#solto:not([hidden]) .olhos"), passo = expAtual() === "ouvindo" || aberto ? 16 : 40, inicio = performance.now();
  for (let p = 0; p < 1; await espera(passo), p = (performance.now() - inicio) / 280) for (const o of olhos) o.style.transform = `scaleY(${(1 - .88 * Math.sin(Math.PI * Math.max(p, .1)) ** 1.5).toFixed(2)})`;
  for (const o of olhos) o.style.transform = "";
}
setInterval(() => { if (robo.animar && robo.piscar && !calmo.matches && ["repouso", "ouvindo"].includes(expAtual())) piscar(); }, 4600);
setInterval(() => { if (robo.animar && !calmo.matches && expAtual() === "dormindo") porInstante("roncando", 2450); }, 15000);
setInterval(() => {
  if (calmo.matches) return;
  for (const b of document.querySelectorAll(".v.on:not(.parada) .eq i, #tocando:not(.parada) .eq i")) if (b.offsetParent) b.style.transform = `scaleY(${(.25 + Math.random() * .75).toFixed(2)})`;
}, 300);
function mudarRobo(m) { robo = {...robo, ...m}; localStorage.setItem("robo", JSON.stringify(robo)); pintaRobo(); pintaOficina(); }

/* ---------- página Meu Kon ---------- */
let expVista = "repouso";
function pintaOficina() {
  const cores = (id, lista, campo) => {
    const livre = Object.assign(document.createElement("input"), {type: "color", value: robo[campo] || "#0b0b10", title: "Outra cor", ariaLabel: "Outra cor", oninput: e => { robo[campo] = e.target.value; pintaRobo(); }, onchange: e => mudarRobo({[campo]: e.target.value})});
    livre.className = lista.includes(robo[campo]) ? "" : "on";
    $(id).replaceChildren(...lista.map(c => Object.assign(cria("button", {type: "button", className: "bola" + (c === robo[campo] ? " on" : "") + (c ? "" : " sem"), title: c ? "Cor " + c : "Sem visor", ariaLabel: c ? "Cor " + c : "Sem visor", ariaPressed: String(c === robo[campo]), onclick: () => mudarRobo({[campo]: c})}), {style: c ? "background:" + c : ""})), livre);
  };
  const tipos = (id, lista, campo) => $(id).replaceChildren(...Object.entries(lista).map(([k, nome]) => {
    const s = cria("span", {className: "rosto mini"}); s.robo = {...robo, [campo]: k}; s.dataset.exp = "repouso";
    return cria("button", {type: "button", className: "tipo" + (robo[campo] === k ? " on" : ""), ariaPressed: String(robo[campo] === k), onclick: () => mudarRobo({[campo]: k})}, s, nome);
  }));
  cores("oCorpo", CORES_CORPO, "corpo"); cores("oVisor", CORES_VISOR, "visor"); cores("oCor", CORES_OLHOS, "cor");
  tipos("oOlhos", OLHOS, "tipo"); tipos("oAcessorios", ACESSORIOS, "acessorio");
  $("oExp").replaceChildren(...Object.entries(EXPRESSOES).map(([k, n]) => cria("button", {type: "button", className: "pil" + (k === expVista ? " cheia" : ""), textContent: n, onclick: () => { expVista = k; $("oVista").dataset.exp = k; pintaOficina(); }})));
  $("oTam").replaceChildren(...[["P", "Pequeno"], ["M", "Médio"], ["G", "Grande"]].map(([k, n]) => cria("button", {type: "button", className: "pil" + (k === robo.tamanho ? " cheia" : ""), textContent: n, onclick: () => mudarRobo({tamanho: k})})));
  for (const k of ["antena", "animar", "piscar", "brincar"]) { $("o-" + k).checked = robo[k]; $("o-" + k).onchange = e => mudarRobo({[k]: e.target.checked}); }
  pintaRobo();
}

/* ---------- cliques demais ---------- */
let toques = [];
addEventListener("click", e => {
  if (!e.target.closest?.("#ilha .fila .rosto")) return;
  if (acabouDeArrastar) { e.stopPropagation(); e.preventDefault(); return; }
  const agora = Date.now(); toques = [...toques.filter(t => agora - t < 2600), agora];
  if (toques.length < 4) return;
  e.stopPropagation(); e.preventDefault();
  if (toques.length === 4) cancelar();
  toques.length >= 9 ? expressar("tonto", 4000) : expressar("bravo", 2600);
}, true);

/* ---------- passeio fora da ilha ---------- */
let solto = null, acabouDeArrastar = false, mandandoSolto = false, faltaSolto = false;
const L_SOLTO = 84, A_SOLTO = 61;
/* Faixas visíveis do desenho, linha a linha, para o Windows recortar bem na silhueta. */
async function medirSolto() {
  const dono = solto, svg = desenhoRobo(robo, expAtual());
  if (dono.svg === svg) return;
  dono.svg = svg;
  const k = L_SOLTO / 52 * devicePixelRatio, l = Math.round(68 * k), a = Math.round(70 * k), img = new Image();
  img.src = "data:image/svg+xml," + encodeURIComponent(svg.replace("<svg ", `<svg width="${l}" height="${a}" `));
  try { await img.decode(); } catch { return; }
  if (solto !== dono || dono.svg !== svg) return;
  const t = document.createElement("canvas"); t.width = l; t.height = a;
  const c = t.getContext("2d", {willReadFrequently: true}); c.drawImage(img, 0, 0);
  const p = c.getImageData(0, 0, l, a).data, faixas = [];
  let antes = [];
  for (let y = 0; y < a; y++) {
    const linha = [];
    for (let x = 0; x < l; x++) { if (p[(y * l + x) * 4 + 3] < 140) continue; const i = x; while (x < l && p[(y * l + x) * 4 + 3] >= 140) x++; linha.push([i, x - i]); }
    if (linha.length === antes.length && linha.every((f, i) => f[0] === antes[i][0] && f[1] === antes[i][2])) antes.forEach(f => f[3]++);
    else { antes = linha.map(f => [f[0], y, f[1], 1]); faixas.push(...antes); }
  }
  dono.faixas = faixas; mandarSolto();
}
function mandarSolto() {
  if (!est?.ilha || !naJanela) return;
  if (mandandoSolto) { faltaSolto = true; return; }
  mandandoSolto = true; faltaSolto = false;
  const d = devicePixelRatio, s = solto, soltos = [];
  if (s) {
    const k = L_SOLTO / 52, x0 = Math.round((s.x - (26 + 8) * k) * d), y0 = Math.round((s.y - (19 + 28) * k) * d);
    soltos.push(...s.faixas.map(f => [f[0] + x0, f[1] + y0, f[2], f[3]]));
    soltos.push(...degraus(s).map(r => r.map(v => Math.round(v * d))));
  }
  api("ilha", {soltos}).catch(() => {}).finally(() => { mandandoSolto = false; if (faltaSolto) mandarSolto(); });
}
function degraus(s) { // [x, y, largura, altura] da escada
  if (!s.escada) return [];
  const {x, topo, base} = s.escada, r = [[x - 24, topo, 6, base - topo], [x + 18, topo, 6, base - topo]];
  for (let y = topo + 10; y < base - 5; y += 18) r.push([x - 18, y, 36, 5]);
  return r;
}
function porSolto() {
  const s = solto, e = $("solto");
  e.style.transform = `translate(${s.x - L_SOLTO / 2}px,${s.y - A_SOLTO / 2}px)`;
  $("escada").replaceChildren(...degraus(s).map(([x, y, l, a]) => Object.assign(cria("i"), {style: `left:${x}px;top:${y}px;width:${l}px;height:${a}px`})));
  mandarSolto();
}
const limitar = (v, a, b) => Math.max(a, Math.min(b, v));
function levar(ev) { solto.x = limitar(ev.clientX, 50, innerWidth - 50); solto.y = limitar(ev.clientY, 60, innerHeight - 42); porSolto(); }
function pegar(ev, alvo) {
  const x = ev.clientX, y = ev.clientY;
  let indo = !!solto;
  if (solto) { solto.vez++; solto.escada = null; }
  alvo.setPointerCapture(ev.pointerId);
  const mexe = e => {
    if (!indo) {
      if (Math.hypot(e.clientX - x, e.clientY - y) < 12) return;
      indo = true; if (fase !== "parado") cancelar();
      solto = {x, y, vez: 0, faixas: [], escada: null, svg: ""};
      document.body.classList.add("fugiu"); $("solto").hidden = false;
    }
    if (expTemp !== "surpreso") expressar("surpreso", 60000);
    levar(e);
  };
  const larga = () => {
    alvo.removeEventListener("pointermove", mexe); alvo.removeEventListener("pointerup", larga); alvo.removeEventListener("pointercancel", larga);
    if (!indo) return;
    acabouDeArrastar = true; setTimeout(() => { acabouDeArrastar = false; }, 60);
    voltarParaCasa();
  };
  alvo.addEventListener("pointermove", mexe); alvo.addEventListener("pointerup", larga); alvo.addEventListener("pointercancel", larga);
}
addEventListener("pointerdown", e => {
  if (e.button) return;
  const r = e.target.closest?.("#solto,#vRepouso .rosto,#vMini .rosto,#vFala .rosto");
  if (r) pegar(e, r);
}, true);
async function voltarParaCasa() {
  const s = solto, vez = ++s.vez, valendo = () => solto === s && s.vez === vez;
  const passo = (ms, f) => new Promise(ok => { const t0 = performance.now(), q = t => { if (!valendo()) return ok(false); const p = Math.min(1, (t - t0) / ms); f(p); porSolto(); p < 1 ? requestAnimationFrame(q) : ok(true); }; requestAnimationFrame(q); });
  expressar("tonto", 900); await espera(900);
  if (!valendo()) return;
  const casa = $("ilha").getBoundingClientRect(), alvo = casa.x + casa.width / 2, fim = casa.bottom + A_SOLTO / 2 - 16, x0 = s.x, y0 = s.y, rapido = calmo.matches || !robo.animar;
  expressar("feliz", 60000);
  if (!await passo(rapido ? 1 : Math.max(200, Math.abs(alvo - x0) / 0.5), p => { s.x = x0 + (alvo - x0) * p; s.y = y0 - Math.abs(Math.sin(p * Math.abs(alvo - x0) / 32)) * 9; })) return;
  if (y0 > fim + 30) {
    const base = Math.min(innerHeight - 4, y0 + A_SOLTO / 2 + 10);
    if (!await passo(rapido ? 1 : 420, p => { s.escada = {x: alvo, topo: casa.bottom - 2, base: casa.bottom - 2 + (base - casa.bottom) * p}; })) return;
    if (!await passo(rapido ? 1 : (y0 - fim) / 0.26, p => { s.y = y0 + (fim - y0) * p; s.x = alvo + Math.sin(p * (y0 - fim) / 11) * 3; })) return;
  }
  solto = null; $("solto").hidden = true; $("escada").replaceChildren(); document.body.classList.remove("fugiu");
  mandarSolto(); expressar("conseguiu", 1800);
}
