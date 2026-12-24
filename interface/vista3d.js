// Vista 3D da estaca no terreno, como a do GEO5: bloco de solo com um quarto retirado para mostrar a estaca inteira, as
// camadas, o nível d'água e as cargas. Canvas 2D com projeção própria. Vista3D.desenhar(canvas, modelo).
"use strict";
(function () {
  const SOLOS = ["#f6dd8a", "#dcb98a", "#c9d3a0", "#d9c3d6", "#b9cfd9", "#e6c4b0"];
  const st = { giro: 35, altura: 24, zoom: 1, m: null, cv: null };
  const rad = (g) => g * Math.PI / 180;

  function desenhar(cv, m) {
    if (!st.cv) {
      st.cv = cv; let ant = null;
      cv.addEventListener("pointerdown", (e) => { ant = [e.clientX, e.clientY]; cv.setPointerCapture(e.pointerId); });
      cv.addEventListener("pointermove", (e) => {
        if (!ant) return;
        st.giro = Math.max(8, Math.min(82, st.giro + (e.clientX - ant[0]) * 0.4));
        st.altura = Math.max(4, Math.min(75, st.altura + (e.clientY - ant[1]) * 0.4));
        ant = [e.clientX, e.clientY]; render();
      });
      cv.addEventListener("pointerup", () => { ant = null; });
      cv.addEventListener("wheel", (e) => { e.preventDefault(); st.zoom = Math.max(0.5, Math.min(5, st.zoom * (e.deltaY < 0 ? 1.1 : 0.9))); render(); }, { passive: false });
      cv.addEventListener("dblclick", () => { Object.assign(st, { giro: 35, altura: 24, zoom: 1 }); render(); });
      new ResizeObserver(render).observe(cv);
    }
    st.m = m; render();
  }

  // A câmera olha do quadrante x > 0, y > 0, que é o quarto retirado do bloco.
  function render() {
    const m = st.m, cv = st.cv; if (!m || !cv.clientWidth) return;
    const W = cv.clientWidth, H = cv.clientHeight, dpr = window.devicePixelRatio || 1;
    cv.width = W * dpr; cv.height = H * dpr;
    const g = cv.getContext("2d"); g.scale(dpr, dpr); g.lineJoin = "round";
    const hz = m.g.hz, L = m.g.l, D = Math.max(m.s.altura, m.s.largura), R = Math.max(1.8 * D, 0.24 * L), zb = m.base + 0.14 * L, topo = Math.min(m.topo, hz);
    const c = Math.cos(rad(st.giro)), s = Math.sin(rad(st.giro)), ca = Math.cos(rad(st.altura)), sa = Math.sin(rad(st.altura));
    const P = (x, y, z) => [y * c - x * s, z * ca + (x * c + y * s) * sa], F = [];
    const face = (pts, cor, borda = "#8a6d3b", lw = 0.8) => F.push({ pts: pts.map((p) => P(...p)), cor, borda, lw });
    const escuro = (h, k) => "#" + [1, 3, 5].map((i) => Math.round(parseInt(h.slice(i, i + 2), 16) * k).toString(16).padStart(2, "0")).join("");
    const cam = m.camadas.map((q, i) => ({ t: Math.max(i ? q.z_topo : hz, hz), b: Math.min(q.z_base, zb), cor: SOLOS[i % 6] })).filter((q) => q.b > q.t);
    for (const q of cam) {                                         // paredes do corte (x = 0 e y = 0)
      face([[0, 0, q.t], [0, R, q.t], [0, R, q.b], [0, 0, q.b]], q.cor); face([[0, 0, q.t], [R, 0, q.t], [R, 0, q.b], [0, 0, q.b]], escuro(q.cor, 0.9));
    }
    face([[0, 0, zb], [R, 0, zb], [R, R, zb], [0, R, zb]], escuro(cam.at(-1).cor, 0.82));
    for (const q of cam) {                                         // lados de fora do bloco
      face([[R, 0, q.t], [R, -R, q.t], [R, -R, q.b], [R, 0, q.b]], q.cor); face([[0, R, q.t], [-R, R, q.t], [-R, R, q.b], [0, R, q.b]], escuro(q.cor, 0.9));
    }
    face([[-R, -R, hz], [R, -R, hz], [R, 0, hz], [0, 0, hz], [0, R, hz], [-R, R, hz]], "#efe0a8");
    if (m.na < zb && m.na > hz) { F.push({ linha: [P(0, R, m.na), P(0, 0, m.na), P(R, 0, m.na)], borda: "#1565c0", lw: 1.6, dash: [6, 4] }); }
    // estaca: lados visíveis e topo
    const quad = m.s.tipo !== "circular", N = 40, borda = [];
    if (quad) { const a = m.s.altura / 2, b = m.s.largura / 2; borda.push([a, -b], [a, b], [-a, b], [-a, -b]); }
    else for (let i = 0; i < N; i++) borda.push([m.s.d / 2 * Math.cos(2 * Math.PI * i / N), m.s.d / 2 * Math.sin(2 * Math.PI * i / N)]);
    borda.forEach((p, i) => {
      const q = borda[(i + 1) % borda.length], nx = q[1] - p[1], ny = p[0] - q[0], v = (nx * c + ny * s) / Math.hypot(nx, ny);
      if (v > 0) { const t = Math.round(140 + 75 * v), cor = `rgb(${t},${t},${t + 4})`; face([[...p, topo], [...q, topo], [...q, m.base], [...p, m.base]], cor, quad ? "#444" : cor, quad ? 1 : 0.6); }
    });
    face(borda.map((p) => [...p, m.topo]), "#dcdee2", "#d32f2f", 1.5);
    if (m.s.di) face(borda.map((p) => [p[0] * m.s.di / m.s.d, p[1] * m.s.di / m.s.d, m.topo]), "#6d6f74", "#d32f2f", 1);
    const q = m.carga, seta = 0.16 * L + 0.4 * D, dz = 0.03 * L, setas = [];
    if (q.N) setas.push(q.N > 0 ? [[0, 0, m.topo - seta], [0, 0, m.topo - 0.1 * dz], "N"] : [[0, 0, m.topo], [0, 0, m.topo - seta], "N"]);
    if (q.Hx) setas.push([[0, 0, m.topo], [Math.sign(q.Hx) * seta, 0, m.topo], "Hx"]);
    if (q.Hy) setas.push([[0, 0, m.topo], [0, Math.sign(q.Hy) * seta, m.topo], "Hy"]);
    const todos = [...F.flatMap((f) => f.pts || f.linha), ...setas.flatMap((a) => [P(...a[0]), P(...a[1])])], X = todos.map((p) => p[0]), Y = todos.map((p) => p[1]);
    const [ax, bx, ay, by] = [Math.min(...X), Math.max(...X), Math.min(...Y), Math.max(...Y)];
    const k = st.zoom * Math.min((W - 30) / (bx - ax), (H - 24) / (by - ay)), S = ([x, y]) => [W / 2 + (x - (ax + bx) / 2) * k, H / 2 + (y - (ay + by) / 2) * k];
    for (const f of F) {
      g.beginPath(); (f.pts || f.linha).forEach((p, i) => { const [x, y] = S(p); i ? g.lineTo(x, y) : g.moveTo(x, y); });
      if (f.pts) { g.closePath(); g.fillStyle = f.cor; g.fill(); }
      g.setLineDash(f.dash || []); g.strokeStyle = f.borda; g.lineWidth = f.lw; g.stroke();
    }
    g.setLineDash([]); g.font = "12px Segoe UI, Arial"; g.strokeStyle = g.fillStyle = "#b3261e"; g.lineWidth = 2;
    for (const [a0, b0, nome] of setas) {
      const a = S(P(...a0)), b = S(P(...b0)), t = Math.atan2(b[1] - a[1], b[0] - a[0]);
      g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke();
      g.beginPath(); g.moveTo(...b); for (const u of [-0.4, 0.4]) g.lineTo(b[0] - 9 * Math.cos(t + u), b[1] - 9 * Math.sin(t + u)); g.fill();
      const o = nome === "N" && q.N > 0 ? a : b; g.fillText(nome, o[0] + 7, o[1] + 4);
    }
  }
  window.Vista3D = { desenhar, SOLOS };
})();
