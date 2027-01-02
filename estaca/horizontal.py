"""Estaca com carga horizontal: viga sobre base elástica (Winkler), por elementos finitos, como no quadro Horizontal cap.
do GEO5 com "Elastic subsoil (p-y method)". A malha tem nós nos limites das camadas e pelo menos 120 trechos; em cada um kh é constante.

Sinais: z para baixo a partir da cabeça da estaca; u positivo no sentido de H; M positivo traciona o lado de onde vem H
(na cabeça, M(0) = M aplicado) e V(0) = H.
"""
from __future__ import annotations

import math

import numpy as np

MODELOS = {"constant": "constante (constant)", "linear": "linear, Bowles (linear)", "csn": "CSN 73 1004 (according to CSN 73 1004)",
           "matlock": "Matlock e Reese (according to Matlock and Reese)", "vesic": "Vesić (according to Vesic)"}
CRESCENTES = ("linear", "csn", "matlock")         # modelos em que kh cresce com a profundidade (na ČSN, só o solo granular)
PARAMETROS = {"constant": ("beta",), "linear": ("beta", "k"), "csn": ("coesivo", "nh"), "matlock": ("nh",), "vesic": ("E",)}


def edef(E_oed, nu):
    """Módulo de deformação a partir do edométrico: Edef = Eoed·(1 − 2ν²/(1 − ν))."""
    return E_oed * (1 - 2 * nu * nu / (1 - nu))


def kh(modelo, cm, z, d, l, Ep, Ip, hz=0.0):
    """Módulo de reação horizontal kh (MN/m³) à profundidade z abaixo do terreno acabado. Ep em MPa, Ip em m⁴.
    hz: soma a escavação a z; só na comparação com o GEO5, em que o kh que cresce com a profundidade conta do terreno original."""
    if z < 0:
        return 0.0                                   # trecho livre, acima do terreno
    z += hz
    if modelo in ("constant", "linear"):
        r = d + 2 * d * math.tan(math.radians(cm["beta"]))
        if modelo == "constant":
            return 3 * edef(cm["Eoed"], cm["nu"]) / (2 * r)
        return cm["k"] * (0.308 + 1.584 * d / l) * z / (r * l)
    if modelo == "csn" and cm["coesivo"]:
        return 2 * edef(cm["Eoed"], cm["nu"]) / (3 * d)
    if modelo in ("csn", "matlock"):
        return cm["nh"] * z / d
    if modelo == "vesic":
        E = cm["E"]
        return 0.65 / d * (E * d ** 4 / (Ep * Ip)) ** (1 / 12) * E / (1 - cm["nu"] ** 2)
    raise ValueError(modelo)


def _elemento(h, EI, k):
    kb = EI / h ** 3 * np.array([[12, 6 * h, -12, 6 * h], [6 * h, 4 * h * h, -6 * h, 2 * h * h],
                                 [-12, -6 * h, 12, -6 * h], [6 * h, 2 * h * h, -6 * h, 4 * h * h]])
    kw = h / 420 * np.array([[156, 22 * h, 54, -13 * h], [22 * h, 4 * h * h, 13 * h, -3 * h * h],
                             [54, 13 * h, 156, -22 * h], [-13 * h, -3 * h * h, -22 * h, 4 * h * h]])
    return kb + k * kw


def malha(L, limites=(), n=120):
    """Nós da estaca: trechos de até L/n, com um nó em cada limite (de camada ou do trecho livre)."""
    b = sorted({0.0, float(L), *(float(x) for x in limites if 1e-6 < x < L - 1e-6)})
    z = [0.0]
    for i, f in zip(b, b[1:]):
        z += list(np.linspace(i, f, max(1, math.ceil((f - i) * n / L - 1e-9)) + 1)[1:])
    return np.array(z)


def resolver(L, EI, largura, ks, H, M, base_engastada=False, cabeca_sem_giro=False, hs=None):
    """ks: kh (kN/m³) de cada elemento; hs: comprimento de cada um (sem ele, iguais); EI em kN·m². Devolve z, u (m), giro (rad), V (kN) e M (kN·m) nos nós."""
    n = len(ks)
    hs = np.full(n, L / n) if hs is None else np.asarray(hs, float)
    K = np.zeros((2 * n + 2, 2 * n + 2))
    els = [_elemento(h, EI, k * largura) for h, k in zip(hs, ks)]
    for i, ke in enumerate(els):
        K[2 * i:2 * i + 4, 2 * i:2 * i + 4] += ke
    F = np.zeros(2 * n + 2)
    F[0], F[1] = H, M                                # giro = du/dz; M na cabeça gira a estaca no sentido de H (sinal abaixo)
    F[1] = -M
    livres = [i for i in range(2 * n + 2) if not (base_engastada and i >= 2 * n) and not (cabeca_sem_giro and i == 1)]
    u = np.zeros(2 * n + 2)
    u[livres] = np.linalg.solve(K[np.ix_(livres, livres)], F[livres])
    V, Mz = np.zeros(n + 1), np.zeros(n + 1)
    for i, ke in enumerate(els):
        f = ke @ u[2 * i:2 * i + 4]
        V[i], Mz[i] = f[0], -f[1]
        if i == n - 1:
            V[n], Mz[n] = -f[2], f[3]
    return np.concatenate([[0.0], np.cumsum(hs)]), u[0::2], u[1::2], V, Mz


def calcular(modelo, perfil_em, g, sec, Ep, H, M, n=120, limites=(), como_geo5=False, **apoio):
    """perfil_em(z): camada na profundidade z do terreno original; g: geometria normalizada; sec: seção (d, I);
    limites: profundidades dos limites das camadas no terreno original; como_geo5: z de kh a partir do terreno original, não do acabado."""
    L = g["l"]
    nos = malha(L, [g["h"], *(x - g["hz"] + g["h"] for x in limites)], n)
    ks = []
    for a, b in zip(nos, nos[1:]):
        z = (a + b) / 2 - g["h"]                     # profundidade do meio do trecho abaixo do terreno acabado
        ks.append(1e3 * kh(modelo, perfil_em(max(z, 0) + g["hz"]), z, sec["d"], L, Ep, sec["I"], g["hz"] if como_geo5 else 0.0))
    z, u, giro, V, Mz = resolver(L, Ep * 1e3 * sec["I"], sec["d"], ks, H, M, hs=np.diff(nos), **apoio)
    return {"z": z.tolist(), "u": (u * 1e3).tolist(), "giro": (giro * 1e3).tolist(), "V": V.tolist(), "M": Mz.tolist(),
            "kh": [k / 1e3 for k in ks], "umax": float(np.max(np.abs(u)) * 1e3), "Vmax": float(np.max(np.abs(V))),
            "Mmax": float(np.max(np.abs(Mz)))}
