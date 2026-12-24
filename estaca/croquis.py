"""Figuras da memória (PNG, coloridas): corte cotado, tensão e atrito no fuste, curva carga-recalque, esforços, interação N-M e vista 3D."""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from . import concreto, vertical  # noqa: E402

plt.rcParams.update({"font.family": "Times New Roman", "mathtext.fontset": "stix", "font.size": 10})
SOLOS = ("#f6dd8a", "#dcb98a", "#c9d3a0", "#d9c3d6", "#b9cfd9", "#e6c4b0")
CONCRETO, CARGA, AGUA, VERDE, AZUL = "#b8bcc2", "#c62828", "#1565c0", "#1b7a3d", "#155a8a"


def br(v, casas=2):
    if v is None or math.isinf(v):
        return "∞" if v else "–"
    t = f"{v:.{casas}f}"
    if t.startswith("-") and not t.strip("-0."):
        t = t[1:]
    return t.replace(".", ",").replace("-", "−")


def _salvar(fig, arq):
    fig.savefig(arq, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return str(arq)


def _cota(ax, a, b, txt, vert=False):
    ax.annotate("", a, b, arrowprops=dict(arrowstyle="<->", color="black", lw=0.8, shrinkA=0, shrinkB=0, mutation_scale=8), zorder=8)
    x, z = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    ax.text(x, z, txt, rotation=90 if vert else 0, ha="center", va="center", fontsize=9, zorder=9, bbox=dict(facecolor="white", edgecolor="none", alpha=.85, pad=.8))


def corte(c, r, arq):
    g, s = c["geometria"], r["secao"]
    topo, base, L = g["hz"] - g["h"], g["hz"] - g["h"] + g["l"], g["l"]
    zt, zb = min(0, topo), base + 0.16 * L
    ex = max(1.0, 0.05 * L / s["altura"])                # estaca muito esbelta: largura exagerada no desenho
    e, X = s["altura"] * ex / 2, 0.42 * L
    fig, ax = plt.subplots(figsize=(6.6, 6.2))
    for i, cm in enumerate(c["camadas"]):
        a, b = cm["z_topo"], min(cm["z_base"], zb)
        if a >= zb:
            break
        ax.fill_between([-X, X], a, b, color=SOLOS[i % 6], lw=0, zorder=1)
        ax.plot([-X, X], [a, a], color="#8a6d3b", lw=.7, zorder=2)
        par = [f"γ = {br(cm['gamma'], 1)}"]
        if c["metodo"] == "effective":
            par.append(f"βp = {br(cm['beta_p'])}")
        else:
            par.append(f"φ′ = {br(cm['phi'], 1)}°" if cm["drenado"] else f"cu = {br(cm['cu'], 0)} kPa")
        ax.text(X * 1.03, (max(a, g["hz"] if i == 0 else a) + b) / 2, cm["nome"] + "\n" + "  ".join(par), va="center", fontsize=9)
    if g["hz"] > 0:
        ax.fill_between([-X, X], 0, g["hz"], color="white", alpha=.75, zorder=3)
        ax.text(-X, -0.012 * L, "terreno original (OG)", fontsize=8, va="bottom")
        _cota(ax, (-.86 * X, 0), (-.86 * X, g["hz"]), f"hz = {br(g['hz'])}", True)
    ax.plot([-X, X], [0, 0], color="#2e7d32", lw=1.2, ls=(0, (6, 3)), zorder=4)
    ax.plot([-X, X], [g["hz"]] * 2, color="#7b1f1f", lw=1.6, zorder=4)
    ax.text(X, g["hz"] - .012 * L, "terreno acabado (FG)", fontsize=8, va="bottom", ha="right")
    if c["na"] < zb:
        ax.plot([-X, X], [c["na"]] * 2, color=AGUA, lw=1.1, ls=(0, (6, 3)), zorder=4)
        ax.text(.62 * X, c["na"] + .01 * L, f"NA {br(c['na'])} m", color=AGUA, va="top", fontsize=9, zorder=6)
    ax.add_patch(plt.Rectangle((-e, topo), 2 * e, L, facecolor=CONCRETO, edgecolor="black", lw=1.2, zorder=5))
    if s["di"]:
        k = s["di"] / s["d"] * e
        ax.add_patch(plt.Rectangle((-k, topo), 2 * k, L, facecolor="white", edgecolor="black", lw=.6, zorder=5))
    _cota(ax, (-.38 * X, topo), (-.38 * X, base), f"l = {br(L)}", True)
    if g["h"] > 0:
        _cota(ax, (.3 * X, topo), (.3 * X, g["hz"]), f"h = {br(g['h'])}", True)
    _cota(ax, (-e, base + .05 * L), (e, base + .05 * L), "")
    nome = {"circular": f"d = {br(s['d'])}", "pipe": f"d = {br(s['d'])}; t = {br(g.get('t'))}", "square": f"a = {br(s['d'])}",
            "rectangle": f"b = {br(s['altura'])}; a = {br(s['largura'])}"}[g["secao"]]
    ax.text(0, base + .07 * L, nome, ha="center", va="top", fontsize=9, zorder=9, bbox=dict(facecolor="white", edgecolor="none", alpha=.85, pad=.8))
    q = next(q for q in c["cargas"] if q["tipo"] == "design")
    seta = dict(arrowstyle="-|>", color=CARGA, lw=1.6, mutation_scale=12)
    if q["N"]:
        a, b = (0, topo - .14 * L), (0, topo - .003 * L)
        ax.annotate("", *((b, a) if q["N"] > 0 else (a, b)), arrowprops=seta, zorder=9)
        ax.text(.02 * L, topo - .12 * L, f"N = {br(q['N'], 0)} kN", color=CARGA, fontsize=9)
    if q["Hx"]:
        sx = math.copysign(1, q["Hx"])
        ax.annotate("", (-sx * e, topo + .012 * L), (-sx * (e + .15 * L), topo + .012 * L), arrowprops=seta, zorder=9)
        ax.text(-sx * (e + .15 * L), topo - .008 * L, f"Hx = {br(q['Hx'], 0)} kN", color=CARGA, ha="center", va="bottom", fontsize=9, zorder=9)
    if q["My"]:
        ax.text(.02 * L, topo - .07 * L, f"My = {br(q['My'], 0)} kN·m" + (" (alivia Hx)" if q["My"] * q["Hx"] > 0 else ""), color=CARGA, fontsize=9)
    ax.set_xlim(-X * 1.02, X * 1.02)
    ax.set_ylim(zb, zt - .17 * L)
    ax.set_aspect("equal")
    ax.axis("off")
    return _salvar(fig, arq)


def fuste(c, r, arq):
    v = r["vertical"]
    fig, axs = plt.subplots(1, 2, figsize=(6.4, 3.6), sharey=True)
    z = np.linspace(0, v["l"], 200)
    axs[0].plot([vertical.tensao(c, q) for q in z], z, color=AZUL, lw=1, ls="--", label="σ′v")
    if v["dc"] is not None:
        axs[0].plot([vertical.tensao(c, min(q, v["dc"])) for q in z], z, color=AZUL, lw=1.6, label="σ′v limitada em dc")
        axs[0].legend(fontsize=8, frameon=False)
    for t in v["trechos"]:
        axs[1].fill_betweenx([t["z0"], t["z1"]], 0, t["fs"], color=VERDE, alpha=.3, lw=0)
        axs[1].plot([0, t["fs"], t["fs"], 0], [t["z0"], t["z0"], t["z1"], t["z1"]], color=VERDE, lw=1)
        axs[1].text(t["fs"] * 1.03, (t["z0"] + t["z1"]) / 2, br(t["fs"], 1), va="center", fontsize=9)
    axs[1].set_xlim(0, 1.25 * max(t["fs"] for t in v["trechos"]))
    for ax, tx in zip(axs, ("Tensão vertical efetiva (kPa)", "Atrito unitário no fuste fs (kPa)")):
        ax.set_xlabel(tx)
        ax.xaxis.set_label_position("top")
        ax.xaxis.tick_top()
        ax.grid(alpha=.3)
    axs[0].set_ylabel("profundidade abaixo do terreno acabado (m)")
    axs[0].set_ylim(v["l"], 0)
    axs[0].set_xlim(left=0)
    fig.tight_layout()
    return _salvar(fig, arq)


def recalque(c, r, arq):
    a = r["recalque"]
    fig, ax = plt.subplots(figsize=(6, 3.2))
    x, y = zip(*a["pontos"])
    ax.plot(x, y, color=AZUL, lw=1.8, marker="o", ms=4)
    for p, q in a["pontos"][1:]:
        ax.annotate(f"{br(p, 0)} kN; {br(q, 1)} mm", (p, q), (-6, -4), textcoords="offset points", ha="right", va="top", fontsize=9)
    for q in a["cargas"]:
        if q["N"] > 0 and q["s"] <= 1.1 * a["slim"]:
            ax.plot([0, q["N"], q["N"]], [q["s"], q["s"], 0], color=CARGA, lw=1, ls="--")
            ax.plot(q["N"], q["s"], "o", color=CARGA, ms=4)
    ax.set_xlim(0, 1.1 * max(x))
    ax.set_ylim(1.12 * a["slim"], 0)
    ax.set_xlabel("Carga na cabeça R (kN)")
    ax.xaxis.set_label_position("top")
    ax.xaxis.tick_top()
    ax.set_ylabel("Recalque s (mm)")
    ax.grid(alpha=.3)
    return _salvar(fig, arq)


def esforcos(h, eixo, arq):
    p = h[eixo]
    fig, axs = plt.subplots(1, 4, figsize=(6.8, 3.8), sharey=True)
    z = np.array(p["z"])
    n = len(p["kh"])
    axs[0].stairs(p["kh"], z[0] + (z[-1] - z[0]) * np.arange(n + 1) / n, orientation="horizontal", color="#7a5c1e", fill=True, alpha=.35)
    for ax, k, t, cor in zip(axs[1:], ("u", "V", "M"), ("u (mm)", "V (kN)", "M (kN·m)"), (AZUL, VERDE, CARGA)):
        v = np.array(p[k])
        ax.fill_betweenx(z, 0, v, color=cor, alpha=.18, lw=0)
        ax.plot(v, z, color=cor, lw=1.4)
        i = int(np.argmax(np.abs(v)))
        ax.plot(v[i], z[i], "o", color=cor, ms=3.5)
        ax.set_title(f"máx. {br(v[i])}", fontsize=9, y=-.09)
        m = 1.15 * max(abs(v).max(), 1e-9)
        ax.set_xlim(-m if v.min() < -.01 * m else 0, m if v.max() > .01 * m else 0)
        ax.axvline(0, color="black", lw=.8)
        ax.set_xlabel(t)
    axs[0].set_xlabel("kh (MN/m³)")
    axs[0].set_ylim(z[-1], z[0])
    axs[0].set_ylabel("profundidade a partir da cabeça (m)")
    for ax in axs:
        ax.xaxis.set_label_position("top")
        ax.xaxis.tick_top()
        ax.tick_params(labelsize=8)
        ax.grid(alpha=.3)
    fig.tight_layout()
    return _salvar(fig, arq)


def armacao(c, r, arq):
    s, a = r["secao"], c["armadura"]
    fig, axs = plt.subplots(1, 2, figsize=(6.6, 3.1), gridspec_kw={"width_ratios": [1, 1.5]})
    ax, H, B = axs[0], s["altura"], s["largura"]
    if s["tipo"] == "circular":
        ax.add_patch(plt.Circle((0, 0), H / 2, facecolor="#dcdee2", edgecolor="black"))
        if s["di"]:
            ax.add_patch(plt.Circle((0, 0), s["di"] / 2, facecolor="white", edgecolor="black"))
        rb = H / 2 - a["cob"] / 1000 - a["fi"] / 2000
        t = 2 * math.pi * np.arange(a["n"]) / a["n"]
        xy = np.c_[rb * np.sin(t), rb * np.cos(t)]
    else:
        ax.add_patch(plt.Rectangle((-B / 2, -H / 2), B, H, facecolor="#dcdee2", edgecolor="black"))
        xy = concreto.posicoes(s, a)
    for x, y in xy:
        ax.add_patch(plt.Circle((x, y), max(a["fi"] / 2000, .008 * H), color=CARGA))
    ax.set_xlim(-.56 * max(B, H), .56 * max(B, H))
    ax.set_ylim(-.56 * max(B, H), .56 * max(B, H))
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"{a['n']} ϕ {br(a['fi'], 1)} mm, cobrimento {br(a['cob'], 0)} mm", fontsize=9)
    ax = axs[1]
    d = np.array(r["horizontal"]["diagrama"])
    ax.plot(d[:, 1], d[:, 0], color=AZUL, lw=1.6)
    for q in r["horizontal"]["cargas"]:
        if "uso_flexao" in q:
            ax.plot(q["M"], q["N"], "o", color=CARGA, ms=5)
            ax.plot([0, q["R_NM"][1]], [0, q["R_NM"][0]], color=CARGA, lw=.8, ls="--")
    ax.set_xlabel("MRd (kN·m)")
    ax.set_ylabel("NRd (kN), compressão positiva")
    ax.set_xlim(left=0)
    ax.grid(alpha=.3)
    fig.tight_layout()
    return _salvar(fig, arq)


def tres_d(c, r, arq):
    """Bloco de solo com um quarto retirado e a estaca inteira, na mesma vista da interface."""
    g, s = c["geometria"], r["secao"]
    hz, L, topo, base = g["hz"], g["l"], g["hz"] - g["h"], g["hz"] - g["h"] + g["l"]
    D = max(s["altura"], s["largura"])
    R, zb = max(1.8 * D, .3 * L), base + .14 * L
    gi, al = math.radians(35), math.radians(24)
    cg, sg, ca, sa = math.cos(gi), math.sin(gi), math.cos(al), math.sin(al)
    P = lambda x, y, z: (y * cg - x * sg, z * ca + (x * cg + y * sg) * sa)  # noqa: E731
    fig, ax = plt.subplots(figsize=(4.6, 5.4))

    def face(pts, cor, k=1.0, borda="#8a6d3b", lw=.7):
        rgb = [int(cor[i:i + 2], 16) / 255 * k for i in (1, 3, 5)]
        ax.add_patch(plt.Polygon([P(*p) for p in pts], closed=True, facecolor=rgb, edgecolor=borda or rgb, lw=lw))
    cam = [(max(cm["z_topo"], hz), min(cm["z_base"], zb), SOLOS[i % 6]) for i, cm in enumerate(c["camadas"])]
    cam = [q for q in cam if q[1] > q[0]]
    for a, b, cor in cam:
        face([(0, 0, a), (0, R, a), (0, R, b), (0, 0, b)], cor)
        face([(0, 0, a), (R, 0, a), (R, 0, b), (0, 0, b)], cor, .9)
    face([(0, 0, zb), (R, 0, zb), (R, R, zb), (0, R, zb)], cam[-1][2], .82)
    for a, b, cor in cam:
        face([(R, 0, a), (R, -R, a), (R, -R, b), (R, 0, b)], cor)
        face([(0, R, a), (-R, R, a), (-R, R, b), (0, R, b)], cor, .9)
    face([(-R, -R, hz), (R, -R, hz), (R, 0, hz), (0, 0, hz), (0, R, hz), (-R, R, hz)], "#efe0a8")
    if hz < c["na"] < zb:
        ax.plot(*zip(P(0, R, c["na"]), P(0, 0, c["na"]), P(R, 0, c["na"])), color=AGUA, lw=1.2, ls="--")
    if s["tipo"] == "circular":
        t = np.linspace(0, 2 * math.pi, 61)[:-1]
        cont = [(s["d"] / 2 * math.cos(q), s["d"] / 2 * math.sin(q)) for q in t]
    else:
        a, b = s["altura"] / 2, s["largura"] / 2
        cont = [(a, -b), (a, b), (-a, b), (-a, -b)]
    for p, q in zip(cont, cont[1:] + cont[:1]):
        nx, ny = q[1] - p[1], p[0] - q[0]
        v = (nx * cg + ny * sg) / math.hypot(nx, ny)
        if v > 0:
            face([(*p, topo), (*q, topo), (*q, base), (*p, base)], "#d8d8dc", .62 + .38 * v, None if s["tipo"] == "circular" else "#444444")
    face([(*p, topo) for p in cont], "#dcdee2", 1, "#d32f2f", 1.2)
    if s["di"]:
        face([(p[0] * s["di"] / s["d"], p[1] * s["di"] / s["d"], topo) for p in cont], "#6d6f74", 1, "#d32f2f", 1)
    q, t = next(q for q in c["cargas"] if q["tipo"] == "design"), .16 * L + .4 * D
    seta = dict(arrowstyle="-|>", color=CARGA, lw=1.6, mutation_scale=12)
    for v, a, b, nome in ((q["N"], (0, 0, topo - t), (0, 0, topo), "N"), (q["Hx"], (0, 0, topo), (t, 0, topo), "Hx"), (q["Hy"], (0, 0, topo), (0, t, topo), "Hy")):
        if v:
            if v < 0:
                a, b = ((b, a) if nome == "N" else (a, tuple(topo if i == 2 else -w for i, w in enumerate(b))))
            ax.annotate("", P(*b), P(*a), arrowprops=seta)
            ax.text(P(*b)[0] + .02 * L, (P(*a) if nome == "N" else P(*b))[1], nome, color=CARGA)
    ax.autoscale_view()
    ax.set_ylim(max(ax.get_ylim()), min(min(ax.get_ylim()), P(0, 0, topo - t)[1]) - .03 * L)
    ax.set_aspect("equal")
    ax.axis("off")
    return _salvar(fig, arq)


def tudo(c, r, pasta):
    p = Path(pasta) / "figuras"
    p.mkdir(parents=True, exist_ok=True)
    f = {"corte": corte(c, r, p / "corte.png"), "3d": tres_d(c, r, p / "vista3d.png"), "fuste": fuste(c, r, p / "fuste.png"),
         "recalque": recalque(c, r, p / "recalque.png"), "armacao": armacao(c, r, p / "armacao.png")}
    h = max((q for q in r["horizontal"]["cargas"] if q["tipo"] == "design"), key=lambda q: q["M"])
    for e in "xy":
        if h[e]["Vmax"] > 1e-6 or h[e]["Mmax"] > 1e-6:
            f["esf_" + e] = esforcos(h, e, p / f"esforcos_{e}.png")
    return f
