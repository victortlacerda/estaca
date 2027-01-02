"""Capacidade de carga vertical da estaca isolada pelos métodos analíticos do quadro Vertical cap. do GEO5:
NAVFAC DM 7.2, Effective stress e Tomlinson. Resistências em kN, tensões em kPa, comprimentos em m."""
from __future__ import annotations

import math

import numpy as np

METODOS = {"navfac": "NAVFAC DM 7.2", "effective": "Effective stress (tensões efetivas)", "tomlinson": "Tomlinson"}
# NAVFAC DM 7.2: Nq de estacas cravadas e escavadas (tabela da ajuda do GEO5)
NQ_PHI = (26, 28, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40)
NQ = {"cravada": (10, 15, 21, 24, 29, 35, 42, 50, 62, 77, 86, 120, 145), "escavada": (5, 8, 10, 12, 14, 17, 21, 25, 30, 38, 43, 60, 72)}
# NAVFAC: adesão α em função de cu (kPa), estacas de concreto e madeira ou de aço
ALFA_CU = (0, 12, 24, 48, 96, 192)
ALFA = {"concreto": (1.0, 1.0, .96, .75, .48, .33), "aco": (1.0, 1.0, .92, .70, .36, .19)}


K_PONTA = 20.0           # NAVFAC DM 7.2, cap. 5, figura 1: com D > 20B, a σ′v na ponta fica limitada à de D = 20B


def nq(phi, tecnologia):
    return float(np.interp(phi, NQ_PHI, NQ[tecnologia]))


def nc(ld):
    """Nc de fundação circular ou quadrada em função de l/d (gráfico do NAVFAC): 6,2 na superfície até 9 a partir de l/d = 4."""
    return float(np.interp(ld, (0, .5, 1, 1.5, 2, 3, 4), (6.2, 7.2, 7.8, 8.2, 8.45, 8.8, 9.0)))


def k_lateral(phi):
    s = math.sin(math.radians(phi))
    ka, kp, k0 = (1 - s) / (1 + s), (1 + s) / (1 - s), 1 - s
    return {"Ka": ka, "Kp": kp, "K0": k0, "K": (ka + kp + k0) / 3}


def alfa_navfac(cu, material):
    return float(np.interp(cu, ALFA_CU, ALFA["aco" if material == "aco" else "concreto"]))


def tensao(c, z):
    """Tensão vertical efetiva à profundidade z do terreno acabado (o solo acima dele foi retirado)."""
    hz, s = c["geometria"]["hz"], 0.0
    for cm in c["camadas"]:
        a, b = max(cm["z_topo"], hz), min(cm["z_base"], z + hz)
        if b <= a:
            continue
        w = min(max(c["na"], a), b)
        s += cm["gamma"] * (w - a) + (cm["gamma_sat"] - c["gamma_w"]) * (b - w)
    return s


def camada(c, z):
    for cm in c["camadas"]:
        if z < cm["z_base"] - 1e-9:
            return cm
    return c["camadas"][-1]


def _trechos(c, l, dc):
    """Trechos do fuste em profundidades do terreno acabado: mudam na camada, no NA e na profundidade crítica."""
    hz = c["geometria"]["hz"]
    pts = {0.0, l, *(cm["z_base"] - hz for cm in c["camadas"]), c["na"] - hz}
    if dc is not None:
        pts.add(dc)
    pts = sorted(p for p in pts if 0 <= p <= l)
    return [(a, b) for a, b in zip(pts, pts[1:]) if b - a > 1e-9]


def calcular(c, sec, como_geo5=False):
    """sec: seção (d, A_base, perimetro). Devolve Rs, Rb e o passo a passo por trecho.
    como_geo5: só para a comparação; a ponta drenada do NAVFAC usa a tensão inteira, sem o limite de 20 diâmetros."""
    g, m, lr = c["geometria"], c["metodo"], []
    l = g["l"] - g["h"]                                   # trecho enterrado (Pile head offset h: cabeça acima do terreno)
    dc = c["kdc"] * sec["d"] if m == "navfac" else None
    sig = lambda z: tensao(c, z if dc is None else min(z, dc))  # noqa: E731
    Rs = 0.0
    for a, b in _trechos(c, l, dc):
        cm = camada(c, (a + b) / 2 + g["hz"])
        As, s = sec["perimetro"] * (b - a), (sig(a) + sig(b)) / 2
        t = {"solo": cm["nome"], "z0": a, "z1": b, "As": As, "sigma": s, "tipo": "drenado"}
        if m == "navfac" and cm["drenado"]:
            k = k_lateral(cm["phi"])
            t["K"] = cm["K"] if cm["K"] is not None else k["K"]
            t["delta"] = cm["delta"] if cm["delta"] is not None else 0.75 * cm["phi"]
            t["fs"] = t["K"] * s * math.tan(math.radians(t["delta"]))
        elif m == "effective":
            t["beta_p"] = cm["beta_p"]
            t["fs"] = cm["beta_p"] * s
        else:
            t["tipo"], t["cu"], t["alfa"] = "não drenado", cm["cu"], cm["alfa"]
            t["fs"] = t["alfa"] * cm["cu"]
        t["Rs"] = t["fs"] * As
        Rs += t["Rs"]
        lr.append(t)
    cb = camada(c, l + g["hz"])
    base = {"solo": cb["nome"], "sigma": tensao(c, l), "tipo": "drenado"}
    if m == "navfac" and cb["drenado"]:
        base["N"], base["nome_N"] = c["Nq"] if c["Nq"] is not None else nq(cb["phi"], g["tecnologia"]), "Nq"
        base["sigma_ponta"], zl = base["sigma"], K_PONTA * sec["d"]
        if l > zl + 1e-9 and not como_geo5:
            base["z_lim"], base["sigma"] = zl, tensao(c, zl)
        base["q"] = base["N"] * base["sigma"]
    elif m == "effective":
        base["N"], base["nome_N"] = c["Np"], "Np"
        base["q"] = base["N"] * base["sigma"]
    else:
        base["tipo"], base["cu"], base["nome_N"] = "não drenado", cb["cu"], "Nc"
        base["N"] = 9.0 if m == "tomlinson" else c["Nc"] if c["Nc"] is not None else nc(l / sec["d"])
        base["q"] = base["N"] * cb["cu"]
    base["A"] = sec["A_base"] * (g["c_base"] if g.get("secao") == "pipe" else 1)
    base["Rb"] = base["q"] * base["A"]
    return {"trechos": lr, "base": base, "Rs": Rs, "Rb": base["Rb"], "dc": dc, "l": l}
