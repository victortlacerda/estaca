"""Verificação da seção de concreto armado da estaca pela NBR 6118: flexão composta (17.2), cortante (17.4.2.2, modelo I)
e taxa de armadura (17.3.5). É a verificação que o GEO5 faz no quadro Horizontal cap. com a configuração Brasil."""
from __future__ import annotations

import math

import numpy as np

ES_ACO = 210e3           # MPa, NBR 6118, 8.3.5


def fctm(fck):
    return 0.3 * fck ** (2 / 3) if fck <= 50 else 2.12 * math.log(1 + 0.11 * fck)


def ecs(fck, alfa_e=1.0):
    """Módulo de elasticidade secante (NBR 6118, 8.2.8), MPa."""
    eci = alfa_e * 5600 * math.sqrt(fck) if fck <= 50 else 21.5e3 * alfa_e * (fck / 10 + 1.25) ** (1 / 3)
    return min(0.8 + 0.2 * fck / 80, 1.0) * eci


def _fibras(sec, n=240):
    """Faixas horizontais da seção de concreto: altura y (m, para cima do centro) e área (m²)."""
    h = sec["altura"]
    y = (np.arange(n) + .5) / n * h - h / 2
    if sec["tipo"] == "circular":
        r = sec["d"] / 2
        b = 2 * np.sqrt(np.maximum(r * r - y * y, 0))
        if sec.get("di"):
            ri = sec["di"] / 2
            b = b - 2 * np.sqrt(np.maximum(ri * ri - y * y, 0))
    else:
        b = np.full(n, sec["largura"])
    return y, b * h / n


def posicoes(sec, arm):
    """Posições (x, y) das barras (m), a partir do centro da seção."""
    fi, cob, n = arm["fi"] / 1000, arm["cob"] / 1000, int(arm["n"])
    if sec["tipo"] == "circular":
        r, t = sec["d"] / 2 - cob - fi / 2, 2 * math.pi * np.arange(n) / n
        return np.c_[r * np.sin(t), r * np.cos(t)]
    hx, hy = sec["largura"] / 2 - cob - fi / 2, sec["altura"] / 2 - cob - fi / 2
    P, out = 4 * (hx + hy), []                       # barras igualmente espaçadas no perímetro
    for s in np.arange(n) * P / n:
        if s <= 2 * hx:
            out.append((-hx + s, hy))
        elif s <= 2 * hx + 2 * hy:
            out.append((hx, hy - (s - 2 * hx)))
        elif s <= 4 * hx + 2 * hy:
            out.append((hx - (s - 2 * hx - 2 * hy), -hy))
        else:
            out.append((-hx, -hy + s - 4 * hx - 2 * hy))
    return np.array(out)


def barras(sec, arm):
    """Altura y (m) e área (m²) de cada barra."""
    y = posicoes(sec, arm)[:, 1]
    return y, np.full(len(y), math.pi * (arm["fi"] / 1000) ** 2 / 4)


def _sigma_c(e, fcd, fck):
    ec2 = 0.002 if fck <= 50 else 0.002 + 0.000085 * (fck - 50) ** .53
    n = 2 if fck <= 50 else 1.4 + 23.4 * ((90 - fck) / 100) ** 4
    s = 0.85 * fcd * (1 - (1 - np.clip(e / ec2, 0, 1)) ** n)
    return np.where(e <= 0, 0, s)


def diagrama(sec, arm, fck, fyk, gc, gs, n=400):
    """Pontos (N, M) resistentes de cálculo (kN, kN·m), compressão positiva, da tração simples à compressão simples."""
    y, A = _fibras(sec)
    yb, Ab = barras(sec, arm)
    fcd, fyd, h = fck / gc, fyk / gs, sec["altura"]
    ecu = 0.0035 if fck <= 50 else 0.0026 + 0.035 * ((90 - fck) / 100) ** 4
    ec2 = 0.002 if fck <= 50 else 0.002 + 0.000085 * (fck - 50) ** .53
    ds = h / 2 - yb.min()                            # altura útil até a barra mais afastada
    defs = [(e, -0.01) for e in np.linspace(-0.01, ecu, n // 2)]                       # domínios 1 e 2 (topo, barra)
    defs += [(ecu, e) for e in np.linspace(-0.01, ecu * (h - ds) / h, n // 4)]         # 3, 4 e 4a
    out = []
    for et, es in defs:
        k = (et - es) / ds
        e = lambda q: et - k * (h / 2 - q)  # noqa: E731
        out.append(_esf(e, y, A, yb, Ab, fcd, fck, fyd))
    yp = h * (ecu - ec2) / ecu                       # domínio 5: gira em torno do ponto com ε = εc2
    for eb in np.linspace(0, ec2, n // 4):
        k = (ec2 - eb) / (h - yp)
        e = lambda q: ec2 + k * (yp - (h / 2 - q))  # noqa: E731
        out.append(_esf(e, y, A, yb, Ab, fcd, fck, fyd))
    return np.array(out)


def _esf(e, y, A, yb, Ab, fcd, fck, fyd):
    s = _sigma_c(e(y), fcd, fck) * 1e3
    eb = e(yb)
    sb = (np.clip(eb * ES_ACO, -fyd, fyd) - _sigma_c(eb, fcd, fck)) * 1e3          # desconta o concreto que a barra ocupa
    return (s * A).sum() + (sb * Ab).sum(), (s * A * y).sum() + (sb * Ab * yb).sum()


def uso(diag, N, M):
    """|OL|/|OR| com a excentricidade constante (como o GEO5). N de compressão positivo."""
    M = abs(M)
    if abs(N) < 1e-9 and M < 1e-9:
        return 0.0, (0.0, 0.0)
    melhor = None
    for (n0, m0), (n1, m1) in zip(diag, diag[1:]):
        dn, dm = n1 - n0, m1 - m0
        det = N * -dm + M * dn
        if abs(det) < 1e-12:
            continue
        t = (n0 * -dm + m0 * dn) / det               # λ·(N, M) = (n0, m0) + w·(dn, dm)
        w = (t * N - n0) / dn if abs(dn) > abs(dm) else (t * M - m0) / dm
        if t > 0 and -1e-9 <= w <= 1 + 1e-9 and (melhor is None or t > melhor):
            melhor = t
    return (1 / melhor, (melhor * N, melhor * M)) if melhor else (math.inf, (0.0, 0.0))


def cortante(sec, arm, V, fck, fyk, gc, gs, estribo=None):
    """NBR 6118, 17.4.2.2. Na seção circular, bw = d (diâmetro) e altura útil até o centro das barras tracionadas."""
    fcd, ftd = fck / gc, 0.7 * fctm(fck) / gc
    bw = sec["largura"] - (sec.get("di") or 0)
    d = altura_util(sec, arm)
    v1 = 0.6 * ftd * 1e3 * bw * d
    v2 = 0.27 * (1 - fck / 250) * fcd * 1e3 * bw * d
    asw = 2 * math.pi * (estribo["fi"] / 1000) ** 2 / 4 / estribo["s"] if estribo else 0.0        # 2 ramos, m²/m
    v3 = v1 + asw * 0.9 * min(fyk / gs, 435) * 1e3 * d
    vr = min(v2, v3) if estribo else min(v1, v2)
    return {"bw": bw, "d": d, "VRd1": v1, "VRd2": v2, "VRd3": v3, "asw": asw * 1e4, "VRd": vr, "uso": abs(V) / vr, "fctd": ftd}


def altura_util(sec, arm):
    y, a = barras(sec, arm)
    t = y < -1e-9
    return sec["altura"] / 2 + float((-(y[t]) * a[t]).sum() / a[t].sum())


TAXAS = {"pile": "estaca (pile), EN 1536", "column": "pilar (column), NBR 6118, 17.3.5.3", "beam": "viga (beam), NBR 6118, 17.3.5.2"}
RHO_VIGA = ((20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90),              # NBR 6118:2014, tabela 17.3 (%)
            (.150, .150, .150, .164, .179, .194, .208, .211, .219, .226, .233, .239, .245, .251, .256))


def taxa(sec, arm, Nd, fck, fyk, gs, tipo):
    """Taxa de armadura longitudinal e limites, na opção escolhida em Reinf. ratio."""
    y, a = barras(sec, arm)
    As, Ac = float(a.sum()), sec["A"]
    rho, mx = As / Ac, 0.08
    if tipo == "column":
        mn = max(0.15 * max(Nd, 0) / 1e3 / (fyk / gs * Ac), 0.004)
    elif tipo == "beam":
        rho, mn, mx = 0.5 * rho, float(np.interp(fck, *RHO_VIGA)) / 100, 0.04
    else:                                            # EN 1536: 0,5 %·Ac até 0,5 m²; 25 cm² até 1 m²; depois 0,25 %·Ac
        mn = (0.005 * Ac if Ac <= 0.5 else 0.0025 if Ac <= 1 else 0.0025 * Ac) / Ac
    return {"tipo": tipo, "As": As * 1e4, "rho": rho, "min": mn, "max": mx, "ok": mn <= rho + 1e-9 and rho <= mx}
