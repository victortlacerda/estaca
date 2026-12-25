"use strict";
const $ = (id) => document.getElementById(id), $$ = (s) => [...document.querySelectorAll(s)];
const br = (v, c = 2) => v == null ? "–" : Number(v).toLocaleString("pt-BR", { minimumFractionDigits: c, maximumFractionDigits: c });
const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
let cat = null, caso = null, exemplos = [], pedido = 0, relogio = null;

async function api(url, corpo) {
  const r = await fetch(url, corpo === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) });
  const d = await r.json();
  if (!r.ok || d.erro && url !== "/api/estado") throw new Error(d.erro || r.statusText);
  return d;
}
const valor = (el) => el.type === "checkbox" ? el.checked : el.type === "number" ? (el.value === "" ? null : Number(el.value)) : el.value;
const opcoes = (o) => Object.entries(o).map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join("");

// ---------------------------------------------------------------- solo e cargas
// coluna: chave, título, explicação, quando aparece
const met = (...m) => () => m.includes(caso.metodo), mod = (p) => () => cat.parametros[caso.modelo_kh].includes(p);
const SOLO = [
  ["nome", "Nome", null, () => true], ["espessura", "esp. (m)", "espessura da camada (Thickness)", () => true],
  ["gamma", "γ (kN/m³)", "peso específico (Unit weight)", () => true], ["gamma_sat", "γ<sub>sat</sub> (kN/m³)", "peso específico saturado (Saturated unit weight)", () => true],
  ["nu", "ν", "coeficiente de Poisson (Poisson's ratio)", () => true],
  ["Eoed", "E<sub>oed</sub> (MPa)", "módulo edométrico (Oedometric modulus); dá o módulo de deformação E<sub>def</sub> do k<sub>h</sub>", () => true],
  ["Es", "E<sub>s</sub> (MPa)", "módulo secante do solo, usado no recalque (Settlement, E<sub>s</sub>)", () => true],
  ["drenado", "comportamento", "drenado: atrito pela tensão efetiva (cohesionless); não drenado: resistência c<sub>u</sub> (cohesive)", met("navfac")],
  ["phi", "φ′ (°)", "ângulo de atrito (Angle of internal friction)", met("navfac")],
  ["K", "K calc.", "coeficiente de empuxo lateral no fuste (Coeff. of lateral stress); vazio: (K<sub>a</sub> + K<sub>p</sub> + K<sub>0</sub>)/3", met("navfac")],
  ["delta", "δ (°) calc.", "atrito entre a estaca e o solo (Angle of friction pile-soil); vazio: 0,75·φ′", met("navfac")],
  ["cu", "c<sub>u</sub> (kPa)", "resistência não drenada (Undrained shear strength)", met("navfac", "tomlinson")],
  ["alfa", "α calc.", "adesão no fuste (Adhesion factor); vazio: gráfico do NAVFAC com c<sub>u</sub>", met("navfac", "tomlinson")],
  ["beta_p", "β<sub>p</sub>", "coeficiente do fuste do método das tensões efetivas (Pile bearing capacity coeff.)", met("effective")],
  ["coesivo", "tipo para k<sub>h</sub>", "coesivo ou granular, na CSN 73 1004", mod("coesivo")],
  ["beta", "β (°)", "ângulo de espraiamento da reação horizontal (Angle of dispersion)", mod("beta")],
  ["k", "k (MN/m³)", "coeficiente do modelo linear de Bowles (Coefficient k)", mod("k")],
  ["nh", "n<sub>h</sub> (MN/m³)", "módulo de compressibilidade horizontal do solo granular (Modulus of horizontal compressibility)", mod("nh")],
  ["E", "E (MPa)", "módulo de elasticidade do solo, no modelo de Vesić (Modulus of elasticity)", mod("E")]];
const LIGA = { drenado: ["drenado", "não drenado"], coesivo: ["coesivo", "granular"] };
function celula(cm, k, n) {                                       // célula do parâmetro k da camada cm
  const td = document.createElement("td"), rot = `${k}, camada ${n + 1}`;
  if (LIGA[k]) {
    td.innerHTML = `<select aria-label="${rot}"><option value="1">${LIGA[k][0]}</option><option value="0">${LIGA[k][1]}</option></select>`;
    td.firstChild.value = cm[k] === false ? "0" : "1";
  } else {
    const fora = caso.metodo === "navfac" && (["phi", "K", "delta"].includes(k) && cm.drenado === false || ["cu", "alfa"].includes(k) && cm.drenado !== false);
    const ult = k === "espessura" && n === caso.camadas.length - 1;
    td.innerHTML = `<input ${k === "nome" ? 'type="text"' : 'type="number" step="any"'} ${fora || ult ? "disabled" : ""} placeholder="${ult ? "até o fim" : fora ? "não usa" : ["K", "delta", "alfa"].includes(k) ? "calc." : ""}" aria-label="${rot}">`;
    td.firstChild.value = fora || ult ? "" : cm[k] ?? "";
  }
  td.firstChild.addEventListener("input", (e) => { cm[k] = LIGA[k] ? e.target.value === "1" : valor(e.target); if (LIGA[k]) mostrarCamadas(); mudou(); });
  return td;
}
function mostrarCamadas() {
  document.querySelector("#camadas tbody").replaceChildren(...SOLO.filter((s) => s[3]()).map(([k, titulo, expl]) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `<th scope="row">${titulo.replace(" calc.", "")}${expl ? `<span class="dica">${expl}</span>` : ""}</th>`;
    tr.append(...caso.camadas.map((cm, n) => celula(cm, k, n))); return tr;
  }));
  const tr = document.createElement("tr"); tr.innerHTML = "<th></th>";
  caso.camadas.forEach((cm, n) => {
    const td = document.createElement("td"), b = document.createElement("button"); b.type = "button"; b.textContent = "tirar"; b.disabled = caso.camadas.length < 2; b.setAttribute("aria-label", `tirar a camada ${n + 1}`);
    b.onclick = () => { caso.camadas.splice(n, 1); mostrarCamadas(); mudou(); }; td.append(b); tr.append(td);
  });
  document.querySelector("#camadas tbody").append(tr);
}
function linhaCarga(q) {
  const tr = document.createElement("tr");
  tr.innerHTML = `<td><input type="text" aria-label="nome" data-q="nome" value="${esc(q.nome ?? "")}"></td><td><select aria-label="tipo" data-q="tipo"><option value="design">projeto (Design)</option><option value="service">serviço (Service)</option></select></td>` +
    ["N", "Mx", "My", "Hx", "Hy"].map((k) => `<td><input type="number" step="any" aria-label="${k}" data-q="${k}" value="${q[k] ?? 0}"></td>`).join("") + '<td><button type="button" aria-label="tirar carga">×</button></td>';
  tr.querySelector("select").value = q.tipo || "design";
  tr.querySelector("button").onclick = () => { if (caso.cargas.length > 1) { caso.cargas.splice(caso.cargas.indexOf(q), 1); mostrarCargas(); mudou(); } };
  tr.addEventListener("input", (e) => { const k = e.target.dataset.q; if (k) { q[k] = valor(e.target); mudou(); } });
  return tr;
}
const mostrarCargas = () => document.querySelector("#cargas tbody").replaceChildren(...caso.cargas.map(linhaCarga));

// ---------------------------------------------------------------- formulário
const medidas = () => [...cat.secoes[caso.geometria.secao].campos, "l", "h", "hz"];
function mostrarMedidas() {
  $("medidas").innerHTML = medidas().map((k) => `<label>${esc(cat.rotulos[k])} (m)<input type="number" step="any" data-g="${k}" value="${caso.geometria[k] ?? ""}"></label>`).join("");
  const o = caso.otimizador || {};
  document.querySelector("#faixas tbody").innerHTML = medidas().slice(0, -2).map((c) => `<tr><td>${esc(cat.rotulos[c])}</td><td>${br(caso.geometria[c])}</td>` +
    ["min", "max", "passo"].map((k) => `<td><input type="number" step="any" aria-label="${c} ${k}" data-o="${c}_${k}" value="${o[c + "_" + k] ?? ""}"></td>`).join("") + "</tr>").join("");
}
const DICA = { navfac: "Fuste com K·σ′·tan δ em solo drenado ou α·cu em solo não drenado; ponta com Nq ou Nc.", effective: "Fuste com βp·σ′ e ponta com Np·σ′.", tomlinson: "Análise não drenada: todo o fuste com α·cu e a ponta com 9·cu." };
function condicoes() {
  $$("[data-ve]").forEach((l) => { l.hidden = l.dataset.ve !== caso.verificacao; });
  $$("[data-me]").forEach((l) => { l.hidden = l.dataset.me !== caso.metodo; });
  $("campo-c").hidden = caso.geometria.secao !== "pipe";
  const quad = caso.geometria.secao === "square"; $$("[data-quad]").forEach((l) => { l.hidden = !quad; }); $$("[data-circ]").forEach((l) => { l.hidden = quad; });
  $("dica-metodo").textContent = DICA[caso.metodo];
}
function preencher(at, o) { $$(`[data-${at}]`).forEach((i) => { if (i.type === "checkbox") i.checked = !!o[i.dataset[at]]; else i.value = o[i.dataset[at]] ?? ""; }); }
function abrir(c) {
  caso = structuredClone(c);
  caso.metodo ||= "navfac"; caso.modelo_kh ||= "constant"; caso.verificacao ||= "SF";
  caso.geometria = { secao: "circular", tecnologia: "escavada", h: 0, hz: 0, eta_g: 1, c_base: 1, ...(caso.geometria || {}) }; caso.material ??= {}; caso.armadura = { taxa: "beam", ...(caso.armadura || {}) };
  if (caso.na >= 1000) caso.na = null;
  caso.camadas.forEach((cm, i) => { if (i === caso.camadas.length - 1) cm.espessura = null; if (cm.alfa_calc) cm.alfa = null; });
  preencher("c", caso); preencher("m", caso.material); preencher("a", caso.armadura);
  mostrarMedidas(); preencher("g", caso.geometria); mostrarCamadas(); mostrarCargas(); condicoes(); mudou();
}
document.addEventListener("input", (e) => {
  const d = e.target.dataset; if (!caso || !d) return;
  const v = valor(e.target);
  if (d.c) { caso[d.c] = v; if (["metodo", "modelo_kh"].includes(d.c)) mostrarCamadas(); }
  else if (d.g) { caso.geometria[d.g] = v; if (d.g === "secao") { completarSecao(); mostrarMedidas(); } }
  else if (d.m) caso.material[d.m] = v; else if (d.a) caso.armadura[d.a] = v;
  else if (d.o) { (caso.otimizador ??= {})[d.o] = v; return; } else return;
  condicoes(); mudou();
});
function completarSecao() {                                       // troca de seção: aproveita a medida que já existe
  const g = caso.geometria, x = g.d ?? g.a;
  for (const k of cat.secoes[g.secao].campos) if (g[k] == null) g[k] = k === "t" ? +(0.15 * x).toFixed(2) : x;
  const a = caso.armadura;
  if (g.secao === "square") { a.fi_canto ??= a.fi; a.n_lado ??= Math.max(0, Math.round((a.n - 4) / 4)); } else a.n ??= 4 + 4 * a.n_lado;
  preencher("a", a);
}

// ---------------------------------------------------------------- desenho e cálculo ao vivo
function mudou() { clearTimeout(relogio); relogio = setTimeout(atualizar, 300); }
async function atualizar() {
  const n = ++pedido;
  try {
    const m = await api("/api/croqui", { caso });
    if (n !== pedido) return;
    $("erro").hidden = true; Vista3D.desenhar($("v3d"), m); secao(m);
    const r = await api("/api/calcular", { caso });
    if (n === pedido) mostrarResultado(r);
  } catch (e) {
    if (n !== pedido) return;
    $("erro").hidden = false; $("erro").textContent = e.message; $("resultado").innerHTML = ""; $("veredito").textContent = "";
  }
}
// Corte com as cotas editáveis, como no GEO5: verde = medida que se digita no desenho.
let ultimo = null;
function secao(m) {
  ultimo = m;
  const div = $("secao"), W = Math.max(300, div.clientWidth), C = [], V = "#1b7a3d", D = m.s.altura, L = m.g.l, hz = m.g.hz;
  const z0 = Math.min(0, m.topo), zb = m.base + 0.14 * L, TOPO = 104, k = 360 / (zb - z0), Hh = Math.round(TOPO + 360 + 34);
  const kx = Math.min(k, 90 / D), xc = Math.round(W * 0.47), pz = (z) => TOPO + (z - z0) * k, e = D * kx / 2;       // a largura pode ficar em outra escala
  let s = `<svg viewBox="0 0 ${W} ${Hh}" width="${W}" height="${Hh}" font-family="Segoe UI,Arial" font-size="11"><defs><marker id="mv" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 1L7 4L0 7" fill="none" stroke="context-stroke"/></marker></defs>`;
  const linha = (x, z, u, v, cor = V, lw = 1, dupla = true) => { s += `<line x1="${x}" y1="${z}" x2="${u}" y2="${v}" stroke="${cor}" stroke-width="${lw}" ${dupla ? 'marker-start="url(#mv)"' : ""} marker-end="url(#mv)"/>`; };
  const guia = (x, z, u, v) => { s += `<line x1="${x}" y1="${z}" x2="${u}" y2="${v}" stroke="${V}" stroke-width=".6"/>`; };
  const caixa = (id, x, z, v, antes = "", casas = 2) => C.push({ id, x, z, v, antes, casas });
  const xa = 8, xb = W - 8, xl = xb - 40;
  m.camadas.forEach((c, i) => {
    const t = Math.max(i ? c.z_topo : 0, 0), b = Math.min(c.z_base, zb); if (b <= t) return;
    s += `<rect x="${xa}" y="${pz(t)}" width="${xb - xa}" height="${(b - t) * k}" fill="${Vista3D.SOLOS[i % 6]}" stroke="#a58a55" stroke-width=".6"/>`;
    if (i < m.camadas.length - 1 && c.z_base < zb) { linha(xl, pz(t), xl, pz(b)); caixa(`e.${i}`, xl, (pz(t) + pz(b)) / 2, c.z_base - c.z_topo); }
    if (b > hz) s += `<text x="${xl - 34}" y="${pz(Math.max(t, hz)) + 15}" text-anchor="end">${esc(c.nome)}</text>`;
  });
  if (hz > 0) s += `<rect x="${xa}" y="${pz(0)}" width="${xl - 30 - xa}" height="${hz * k}" fill="#fff" opacity=".8"/>`;
  s += `<line x1="${xa}" y1="${pz(0)}" x2="${xb}" y2="${pz(0)}" stroke="#2e7d32" stroke-width="1.6" stroke-dasharray="7 4"/><text x="${xa + 4}" y="${pz(0) - 5}">terreno original (OG)</text>`;
  s += `<line x1="${xa}" y1="${pz(hz)}" x2="${xl - 30}" y2="${pz(hz)}" stroke="#7b1f1f" stroke-width="2"/>`;
  if (hz > 0) s += `<text x="${xa + 4}" y="${pz(hz) + 14}">terreno acabado (FG)</text>`;
  if (m.na < zb) s += `<line x1="${xa}" y1="${pz(m.na)}" x2="${xb}" y2="${pz(m.na)}" stroke="#1565c0" stroke-width="1.4" stroke-dasharray="7 4"/>`;
  if (m.na < zb) caixa("c.na", xa + 36, pz(m.na) + 12, m.na, "NA ");
  s += `<rect x="${xc - e}" y="${pz(m.topo)}" width="${2 * e}" height="${L * k}" fill="#c9ccd1" stroke="#6a1b7a" stroke-width="1.8"/>`;
  if (m.s.di) s += `<rect x="${xc - e * m.s.di / m.s.d}" y="${pz(m.topo)}" width="${2 * e * m.s.di / m.s.d}" height="${L * k}" fill="#fff" stroke="#6a1b7a" stroke-dasharray="4 3"/>`;
  const zs = pz((Math.max(m.topo, hz) + m.base) / 2);              // seção rebatida, como no GEO5
  s += m.s.tipo === "circular" ? `<circle cx="${xc}" cy="${zs}" r="${e}" fill="#8f939a" stroke="#6a1b7a"/>` + (m.s.di ? `<circle cx="${xc}" cy="${zs}" r="${e * m.s.di / m.s.d}" fill="#fff" stroke="#6a1b7a"/>` : "")
    : `<rect x="${xc - e}" y="${zs - e * m.s.largura / D}" width="${2 * e}" height="${2 * e * m.s.largura / D}" fill="#8f939a" stroke="#6a1b7a"/>`;
  // cotas da estaca
  const cw = { circular: "d", pipe: "d", square: "a" }[m.g.secao], zw = pz(m.base) + 18;
  guia(xc - e, pz(m.base), xc - e, zw + 3); guia(xc + e, pz(m.base), xc + e, zw + 3); linha(xc - e, zw, xc + e, zw); caixa("g." + cw, xc, zw + 14, m.g[cw], cw + " ");
  if (m.g.secao === "pipe") caixa("g.t", xc + e + 34, zs, m.g.t, "t ");
  const xL = xc - e - 26; guia(xc - e, pz(m.topo), xL - 3, pz(m.topo)); guia(xc - e, pz(m.base), xL - 3, pz(m.base)); linha(xL, pz(m.topo), xL, pz(m.base)); caixa("g.l", xL, pz(m.topo + 0.62 * L), L, "l ");
  if (m.g.h > 0) { const x = xc + e + 14; guia(xc + e, pz(m.topo), x + 3, pz(m.topo)); linha(x, pz(m.topo), x, pz(hz)); caixa("g.h", x + 32, pz((m.topo + hz) / 2), m.g.h, "h "); }
  if (hz > 0) { const x = xL - 60; linha(x, pz(0), x, pz(hz)); caixa("g.hz", x, pz(hz / 2), hz, "hz "); }
  // cargas de projeto
  const q = m.carga, zt = pz(m.topo), VM = "#b3261e", iq = caso.cargas.findIndex((x) => x.nome === q.nome);
  if (q.N) { q.N > 0 ? linha(xc, zt - 52, xc, zt - 2, VM, 2, false) : linha(xc, zt - 2, xc, zt - 52, VM, 2, false); caixa(`q.${iq}.N`, xc, zt - 64, q.N, "N ", 0); }
  if (q.Hx) { q.Hx > 0 ? linha(xc - 74 - e, zt - 10, xc - e - 4, zt - 10, VM, 2, false) : linha(xc + 74 + e, zt - 10, xc + e + 4, zt - 10, VM, 2, false); caixa(`q.${iq}.Hx`, xc - Math.sign(q.Hx) * (e + 44), zt - 25, q.Hx, "Hx ", 0); }
  if (q.My) { const a = q.My > 0 ? "0" : "1"; s += `<path d="M${xc + (q.My > 0 ? 20 : -20)} ${zt - 14}A21 21 0 0 ${a} ${xc + (q.My > 0 ? -20 : 20)} ${zt - 14}" fill="none" stroke="${VM}" stroke-width="1.8" marker-end="url(#mv)"/>`; caixa(`q.${iq}.My`, xc + 62, zt - 44, q.My, "My ", 0); }
  if (kx < k) s += `<text x="${xa + 4}" y="${Hh - 6}" fill="#5b6875">largura da estaca fora de escala</text>`;
  const postas = [];
  for (const c of C) {
    c.w = 44 + 6 * c.antes.length; c.x = Math.max(c.w / 2 + 2, Math.min(W - c.w / 2 - 2, c.x));
    for (const [dx, dz] of [[0, 0], [0, -20], [0, 20], [c.w, 0], [-c.w, 0], [0, -40], [0, 40], [c.w, 20], [-c.w, 20]]) {
      const x = c.x + dx, z = c.z + dz;
      if (x >= c.w / 2 && x <= W - c.w / 2 && z > 8 && z < Hh - 8 && !postas.some((p) => Math.abs(p.x - x) < (p.w + c.w) / 2 && Math.abs(p.z - z) < 20)) { [c.x, c.z] = [x, z]; break; }
    }
    postas.push(c);
  }
  const ed = document.activeElement, foco = ed?.dataset?.cota, texto = ed?.value, sel = foco && [ed.selectionStart, ed.selectionEnd];
  div.style.height = Hh + "px";
  div.innerHTML = s + "</svg>" + C.map((c) => `<label class="cota" style="left:${c.x}px;top:${c.z}px" title="${esc(nomeCota(c.id))}">${c.antes}<input inputmode="decimal" data-cota="${c.id}" aria-label="${esc(nomeCota(c.id))}" value="${br(c.v, c.v % 1 ? 2 : c.casas)}"></label>`).join("");
  if (foco) { const i = div.querySelector(`[data-cota="${foco}"]`); if (i) { i.focus(); i.value = texto; i.setSelectionRange(...sel); } }
}
function nomeCota(id) {
  const [o, f, g] = id.split(".");
  return o === "g" ? cat.rotulos[f] + " (m)" : o === "e" ? `Espessura da camada ${+f + 1} (m)` : o === "q" ? `${g} da ${caso.cargas[f]?.nome ?? "carga"} (${g[0] === "M" ? "kN·m" : "kN"})` : "Nível d'água abaixo do terreno original (m)";
}
$("secao").addEventListener("change", (e) => {
  const id = e.target.dataset.cota; if (!id) return;
  const v = Number(e.target.value.trim().replace(/\.(?=\d{3}(\D|$))/g, "").replace(",", ".")), [o, f, g] = id.split(".");
  if (e.target.value.trim() === "" || !isFinite(v)) { secao(ultimo); return; }
  if (o === "g") { caso.geometria[f] = v; mostrarMedidas(); } else if (o === "e") { caso.camadas[f].espessura = v; mostrarCamadas(); }
  else if (o === "q") { caso.cargas[f][g] = v; mostrarCargas(); } else { caso[f] = v; preencher("c", caso); }
  mudou();
});
$("secao").addEventListener("keydown", (e) => { if (e.key === "Enter") e.target.dispatchEvent(new Event("change", { bubbles: true })); });
$("secao").addEventListener("focusin", (e) => { if (e.target.select) e.target.select(); });
let larg = 0;
new ResizeObserver(() => { const w = $("secao").clientWidth; if (w !== larg) { larg = w; if (ultimo) secao(ultimo); } }).observe($("secao"));
const situacao = (b) => `<span class="${b ? "ok" : "nok"}">${b ? "atende" : "não atende"}</span>`;

// ---------------------------------------------------------------- resultados
function grafico(titulo, xs, zs, un, cor) {                       // diagrama ao longo da estaca
  const W = 150, H = 210, mx = Math.max(...xs.map(Math.abs)) || 1, L = zs.at(-1), X = (v) => W / 2 + v / mx * (W / 2 - 12), Z = (z) => 34 + z / L * (H - 44);
  const i = xs.reduce((a, v, j) => Math.abs(v) > Math.abs(xs[a]) ? j : a, 0);
  return `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" font-size="11" font-family="Segoe UI,Arial" role="img" aria-label="${titulo}, máximo ${br(xs[i])} ${un}"><text x="${W / 2}" y="11" text-anchor="middle" font-weight="600">${titulo}</text>` +
    `<text x="${W / 2}" y="25" text-anchor="middle" fill="#5b6875">máx. ${br(xs[i])} ${un}</text><path d="M${W / 2} ${Z(0)}${xs.map((v, j) => `L${X(v).toFixed(1)} ${Z(zs[j]).toFixed(1)}`).join("")}L${W / 2} ${Z(L)}Z" fill="${cor}" fill-opacity=".18" stroke="${cor}" stroke-width="1.5"/>` +
    `<line x1="${W / 2}" y1="${Z(0)}" x2="${W / 2}" y2="${Z(L)}" stroke="#333"/><circle cx="${X(xs[i])}" cy="${Z(zs[i])}" r="3" fill="${cor}"/></svg>`;
}
function curva(r) {
  const W = 460, H = 220, P = r.pontos, mx = P.at(-1)[0] * 1.08, my = P.at(-1)[1] * 1.12, X = (v) => 44 + v / mx * (W - 60), Y = (v) => 30 + v / my * (H - 44);
  let s = `<svg viewBox="0 0 ${W} ${H}" width="100%" style="max-width:${W}px" font-size="11" font-family="Segoe UI,Arial" role="img" aria-label="Curva carga-recalque"><line x1="44" y1="30" x2="${W - 8}" y2="30" stroke="#333"/><line x1="44" y1="30" x2="44" y2="${H - 8}" stroke="#333"/><text x="${W - 8}" y="12" text-anchor="end">carga R (kN)</text><text x="6" y="${H - 6}">s (mm)</text>`;
  s += `<path d="M${P.map((p) => `${X(p[0]).toFixed(1)} ${Y(p[1]).toFixed(1)}`).join("L")}" fill="none" stroke="#155a8a" stroke-width="2"/>`;
  for (const p of P.slice(1)) s += `<circle cx="${X(p[0])}" cy="${Y(p[1])}" r="3" fill="#155a8a"/><text x="${X(p[0]) - 6}" y="${Y(p[1]) + 14}" text-anchor="end">${br(p[0], 0)} kN; ${br(p[1], 1)} mm</text>`;
  for (const q of r.cargas) if (q.s != null && q.s <= my && q.N > 0) s += `<path d="M44 ${Y(q.s)}H${X(q.N)}V30" stroke="#b3261e" stroke-dasharray="4 3" fill="none"/><circle cx="${X(q.N)}" cy="${Y(q.s)}" r="3.5" fill="#b3261e"/>`;
  return s + "</svg>";
}
function mostrarResultado(r) {
  $("veredito").textContent = r.ok ? "atende a tudo" : "não atende"; $("veredito").className = r.ok ? "ok" : "nok";
  const L = [], lin = (n, a, b, ok) => L.push(`<tr><td>${n}</td><td>${a}</td><td>${b}</td><td>${ok == null ? "" : situacao(ok)}</td></tr>`), pct = (v) => v == null ? "∞" : br(100 * v, 1) + " %";
  const nome = (q, l) => l.length > 1 ? `, ${esc(q.carga)}` : "";
  for (const q of r.vertical) caso.verificacao === "SF" ? lin(`FS ${q.tracao ? "à tração" : "à compressão"}${nome(q, r.vertical)}`, br(q.FS), "≥ " + br(q.exigido), q.ok) : lin(`Resistência de cálculo (kN)${nome(q, r.vertical)}`, br(q.R, 1), "≥ " + br(Math.abs(q.S), 1), q.ok);
  for (const q of r.recalque.cargas) lin(`Recalque (mm)${nome(q, r.recalque.cargas)}`, q.s == null ? "ruptura" : br(q.s, 1), "≤ " + br(r.recalque.slim, 1), q.ok);
  const pj = r.horizontal.filter((q) => q.tipo === "design");
  for (const q of pj) { lin(`Flexão com N, uso da seção${nome(q, pj)}`, pct(q.uso_flexao), "≤ 100 %", q.uso_flexao != null && q.uso_flexao <= 1); lin(`Cortante, uso da seção${nome(q, pj)}`, pct(q.cortante.uso), "≤ 100 %", q.cortante.uso <= 1); }
  if (pj.length) lin("Taxa de armadura", br(100 * pj[0].taxa.rho, 2) + " %", `${br(100 * Math.max(...pj.map((q) => q.taxa.min)), 2)} a ${br(100 * pj[0].taxa.max, 1)} %`, pj.every((q) => q.taxa.ok));
  for (const q of r.horizontal) lin(`Deslocamento horizontal (mm), ${esc(q.carga)}`, br(q.u, 1), q.ok_u == null ? "sem limite" : "≤ " + br(caso.u_adm, 1), q.ok_u);
  let h = `<table><tr><th>Verificação</th><th>calculado</th><th>exigido</th><th></th></tr>${L.join("")}</table>`;
  h += `<p class="dica">Fuste R<sub>s</sub> = ${br(r.Rs, 1)} kN · ponta R<sub>b</sub> = ${br(r.Rb, 1)} kN · total R<sub>c</sub> = ${br(r.Rs + r.Rb, 1)} kN</p>`;
  h += `<h2>Curva carga-recalque</h2>${curva(r.recalque)}`;
  const nd = r.horizontal.find((q) => q.carga === r.perfil.carga);
  for (const [e, t] of [["x", "direção x (H<sub>x</sub>, M<sub>y</sub>)"], ["y", "direção y (H<sub>y</sub>, M<sub>x</sub>)"]]) {
    const p = r.perfil[e]; if (p.Mmax < 1e-6 && p.Vmax < 1e-6) continue;
    h += `<h2>Esforços ao longo da estaca <small>${esc(nd.carga)}, ${t}</small></h2>` + grafico("Deslocamento", p.u, p.z, "mm", "#155a8a") + grafico("Cortante", p.V, p.z, "kN", "#1b7a3d") + grafico("Momento", p.M, p.z, "kN·m", "#b3261e");
  }
  h += `<details><summary>Atrito no fuste por trecho</summary><table><tr><th>Solo</th><th>de (m)</th><th>até (m)</th><th>f<sub>s</sub> (kPa)</th><th>R<sub>s</sub> (kN)</th></tr>${r.trechos.map((t) => `<tr><td>${esc(t.solo)}</td><td>${br(t.z0)}</td><td>${br(t.z1)}</td><td>${br(t.fs)}</td><td>${br(t.Rs, 1)}</td></tr>`).join("")}</table></details>`;
  $("resultado").innerHTML = h + r.avisos.map((a) => `<p class="dica">${esc(a)}</p>`).join("");
}
// ---------------------------------------------------------------- otimizador e execução
$("otimizar").onclick = async () => {
  $("otimizar").disabled = true; $("msg-otim").textContent = "calculando"; $("alternativas").innerHTML = "";
  try {
    const o = await api("/api/otimizar", { caso });
    $("msg-otim").textContent = `${o.combinacoes} estacas calculadas, ${o.passam} passam em tudo.` + (o.invalidas ? ` ${o.invalidas} não formam uma estaca válida.` : "");
    if (!o.alternativas.length) { $("alternativas").innerHTML = '<p class="nok">Nenhuma estaca das faixas passa em tudo. Aumente os máximos.</p>'; return; }
    $("alternativas").innerHTML = `<table><tr>${o.campos.map((c) => `<th>${c} (m)</th>`).join("")}<th>volume (m³)</th><th>FS</th><th>recalque (mm)</th><th>desl. (mm)</th><th>uso da seção</th><th></th></tr>` +
      o.alternativas.map((a, i) => `<tr>${o.campos.map((c) => `<td>${br(a.geometria[c])}</td>`).join("")}<td>${br(a.volume)}</td><td>${br(a.FS)}</td><td>${br(a.s, 1)}</td><td>${br(a.u, 1)}</td><td>${br(100 * a.uso, 0)} %</td><td><button data-usar="${i}">Usar esta</button></td></tr>`).join("") + "</table>";
    $$("[data-usar]").forEach((b) => { b.onclick = () => { Object.assign(caso.geometria, o.alternativas[b.dataset.usar].geometria); mostrarMedidas(); mudou(); $("msg-otim").textContent = "Estaca levada para a aba Estaca."; }; });
  } catch (e) { $("msg-otim").innerHTML = `<span class="nok">${esc(e.message)}</span>`; } finally { $("otimizar").disabled = false; }
};
async function rodar(geo5) {
  $("msg-rodar").textContent = ""; $("arquivos").innerHTML = $("comparacao").innerHTML = "";
  try { await api("/api/executar", { caso, geo5, otimizar: $("usar-otim").checked }); acompanhar(); } catch (e) { $("msg-rodar").innerHTML = `<span class="nok">${esc(e.message)}</span>`; }
}
async function acompanhar() {
  const s = await api("/api/estado"), b = [$("so-memoria"), $("com-geo5")];
  b.forEach((x) => { x.disabled = s.rodando; });
  $("log").hidden = !s.log.length; $("log").textContent = s.log.join("\n"); $("log").scrollTop = 1e9;
  if (s.rodando) { $("msg-rodar").textContent = "Rodando"; setTimeout(acompanhar, 1200); return; }
  if (s.erro) { $("msg-rodar").innerHTML = `<span class="nok">${esc(s.erro)}</span>`; return; }
  if (!s.resultado) return;
  const r = s.resultado, nomes = { pdf: "Memória em PDF", docx: "Memória em Word", html: "Memória no navegador" };
  $("msg-rodar").innerHTML = r.ok ? '<span class="ok">A estaca atende a todas as verificações.</span>' : '<span class="nok">A estaca não atende a todas as verificações.</span>';
  $("arquivos").innerHTML = "<p>" + ["pdf", "docx", "html"].filter((k) => r.arquivos[k]).map((k) => `<a href="${r.arquivos[k]}" target="_blank">${nomes[k]}</a>`).join(" · ") + `</p><p class="dica">Pasta: ${esc(r.pasta)}</p>`;
  if (r.comparacao) $("comparacao").innerHTML = `<h2>Este cálculo × GEO5: ${r.comparacao.confere ? '<span class="ok">confere</span>' : '<span class="nok">há diferença</span>'}</h2><table><tr><th>Grandeza</th><th>este cálculo</th><th>GEO5</th><th>diferença</th></tr>` +
    r.comparacao.linhas.map((l) => `<tr><td>${l.nome}</td><td>${br(l.app, l.casas)}</td><td>${br(l.geo5, l.casas)}</td><td class="${l.ok ? "" : "nok"}">${br(l.dif, 1)} %</td></tr>`).join("") + `</table><p class="dica">${esc(r.comparacao.nota)}</p>`;
}
$("so-memoria").onclick = () => rodar(false); $("com-geo5").onclick = () => rodar(true);

// ---------------------------------------------------------------- abas, arquivos, início
$$("#abas button").forEach((b) => { b.onclick = () => { $$("#abas button").forEach((x) => x.classList.toggle("ativa", x === b)); $$(".aba").forEach((a) => { a.hidden = a.id !== "aba-" + b.dataset.aba; }); }; });
$("mais-camada").onclick = () => { const u = caso.camadas.at(-1); if (u.espessura == null) u.espessura = 3; caso.camadas.push({ ...u, espessura: null, nome: `Camada ${caso.camadas.length + 1}` }); mostrarCamadas(); mudou(); };
$("mais-carga").onclick = () => { caso.cargas.push({ nome: `Carga ${caso.cargas.length + 1}`, tipo: "design", N: 0, Mx: 0, My: 0, Hx: 0, Hy: 0 }); mostrarCargas(); mudou(); };
$("salvar").onclick = () => { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(caso, null, 1)], { type: "application/json" })); a.download = (caso.nome || "estaca").replace(/[^\p{L}\d-]+/gu, "_") + ".json"; a.click(); };
$("abrir").onclick = () => $("arquivo").click();
$("arquivo").onchange = async (e) => { try { abrir(JSON.parse(await e.target.files[0].text())); } catch (err) { $("erro").hidden = false; $("erro").textContent = "Não consegui ler o arquivo: " + err.message; } e.target.value = ""; };
$("exemplo").onchange = () => abrir(exemplos[$("exemplo").value].caso);
(async () => {
  [cat, exemplos] = await Promise.all([api("/api/catalogo"), api("/api/exemplos")]);
  document.querySelector('[data-c="metodo"]').innerHTML = opcoes(cat.metodos); document.querySelector('[data-c="modelo_kh"]').innerHTML = opcoes(cat.kh);
  document.querySelector('[data-g="secao"]').innerHTML = opcoes(Object.fromEntries(Object.entries(cat.secoes).map(([k, v]) => [k, v.nome]))); document.querySelector('[data-g="tecnologia"]').innerHTML = opcoes(cat.tecnologias);
  document.querySelector('[data-a="taxa"]').innerHTML = opcoes(cat.taxas);
  $("exemplo").innerHTML = exemplos.map((x, i) => `<option value="${i}">${esc(x.nome)}</option>`).join("");
  abrir(exemplos[0].caso); acompanhar();
})();
