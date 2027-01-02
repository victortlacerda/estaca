"""Verificação da seção de concreto armado da estaca pela NBR 6118:2023: flexão composta (17.2), cortante (17.4.2.2, modelo I)
e taxa de armadura (17.3.5). É a verificação que o GEO5 faz no quadro Horizontal cap. com a configuração Brasil."""
from __future__ import annotations

import math

import numpy as np

ES_ACO = 210e3           # MPa, NBR 6118, 8.3.5


def fctm(fck):
    return 0.3 * fck ** (2 / 3) if fck <= 50 else 2.12 * math.log(1 + 0.11 * fck)


def ecm(fck):
    """Módulo do concreto do catálogo NBR 6118 do GEO5 (Ecm), MPa: módulo inicial da tabela 8.1, em GPa inteiros."""
    return round(ecs(fck, inicial=True) / 1e3) * 1e3


def ecs(fck, alfa_e=1.0, inicial=False):
    """Módulo de elasticidade secante, ou inicial (NBR 6118, 8.2.8), MPa."""
    eci = alfa_e * 5600 * math.sqrt(fck) if fck <= 50 else 21.5e3 * alfa_e * (fck / 10 + 1.25) ** (1 / 3)
    return eci if inicial else min(0.8 + 0.2 * fck / 80, 1.0) * eci


def altura_flexao(sec):
    """O GEO5 verifica a seção quadrada na diagonal, a direção mais fraca: altura a·√2. Conferido em testes_geo5/k8.py."""
    return sec["d"] if sec["tipo"] == "circular" else sec["altura"] * math.sqrt(2)


def _fibras(sec, n=240):
    """Faixas da seção de concreto na direção da flexão: altura y (m, para cima do centro) e área (m²)."""
    h = altura_flexao(sec)
    y = (np.arange(n) + .5) / n * h - h / 2
    if sec["tipo"] == "circular":
        r = sec["d"] / 2
        b = 2 * np.sqrt(np.maximum(r * r - y * y, 0))
        if sec.get("di"):
            ri = sec["di"] / 2
            b = b - 2 * np.sqrt(np.maximum(ri * ri - y * y, 0))
    else:
        b = h - 2 * np.abs(y)
    return y, b * h / n


def posicoes(sec, arm):
    """Posições (x, y) e diâmetro das barras (m), a partir do centro da seção."""
    fi, cob = arm["fi"] / 1000, arm["cob"] / 1000
    if sec["tipo"] == "circular":
        n = int(arm["n"])
        r, t = sec["d"] / 2 - cob - fi / 2, 2 * math.pi * np.arange(n) / n
        return np.c_[r * np.sin(t), r * np.cos(t), np.full(n, fi)]
    B, H, fc, m = sec["largura"] / 2, sec["altura"] / 2, arm["fi_canto"] / 1000, int(arm["n_lado"])
    cx, cy, lx, ly = B - cob - fc / 2, H - cob - fc / 2, B - cob - fi / 2, H - cob - fi / 2
    out = [(sx * cx, sy * cy, fc) for sx in (-1, 1) for sy in (-1, 1)]                 # cantos (d1)
    for k in range(1, m + 1):                                                         # lados (d2), igualmente espaçadas entre os cantos
        p = 2 * k / (m + 1) - 1
        out += [(p * cx, ly, fi), (p * cx, -ly, fi), (lx, p * cy, fi), (-lx, p * cy, fi)]
    return np.array(out)


def barras(sec, arm):
    """Altura y (m) e área (m²) de cada barra."""
    p = posicoes(sec, arm)
    return p[:, 1], math.pi * p[:, 2] ** 2 / 4


def texto_barras(arm, br):
    if arm.get("fi_canto") is None:
        return f"{arm['n']} ϕ {br(arm['fi'], 1)} mm"
    return f"4 ϕ {br(arm['fi_canto'], 1)} mm nos cantos" + (f" e {arm['n_lado']} ϕ {br(arm['fi'], 1)} mm por lado" if arm["n_lado"] else "")


def eta_c(fck):
    """Redutor ηc do concreto acima de 40 MPa (NBR 6118:2023, 8.2.10.1)."""
    return 1.0 if fck <= 40 else (40 / fck) ** (1 / 3)


def bloco(fck, circular, como_geo5=False):
    """NBR 6118, 17.2.2-e: bloco retangular de tensões, altura λ·x e tensão αc·ηc·fcd (10 % menor quando a largura da seção
    diminui a partir da linha neutra para a borda comprimida, como na seção circular).
    como_geo5: sem o ηc, só para a comparação."""
    lam = 0.8 if fck <= 50 else 0.8 - (fck - 50) / 400
    ac = 0.85 if fck <= 50 else 0.85 * (1 - (fck - 50) / 200)
    return lam, ac * (0.9 if circular else 1.0) * (1.0 if como_geo5 else eta_c(fck))


def diagrama(sec, arm, fck, fyk, gc, gs, n=400, como_geo5=False):
    """Pontos (N, M) resistentes de cálculo (kN, kN·m), compressão positiva, da tração simples à compressão simples."""
    y, A = _fibras(sec, 1200)
    p = posicoes(sec, arm)
    yb, Ab = p[:, 1] if sec["tipo"] == "circular" else (p[:, 0] + p[:, 1]) / math.sqrt(2), math.pi * p[:, 2] ** 2 / 4
    fcd, fyd, h = fck / gc, fyk / gs, altura_flexao(sec)
    ecu = 0.0035 if fck <= 50 else 0.0026 + 0.035 * ((90 - fck) / 100) ** 4
    ec2 = 0.002 if fck <= 50 else 0.002 + 0.000085 * (fck - 50) ** .53
    ds = h / 2 - yb.min()                            # altura útil até a barra mais afastada
    lam, ac = bloco(fck, sec["tipo"] == "circular", como_geo5)
    defs = [(e, (e + 0.01) / ds) for e in np.linspace(-0.01, ecu, n // 2)]                          # domínios 1 e 2 (topo, curvatura)
    defs += [(ecu, (ecu - e) / ds) for e in np.linspace(-0.01, ecu * (h - ds) / h, n // 4)]        # 3, 4 e 4a
    yp = h * (ecu - ec2) / ecu                                                                        # 5: gira em torno de ε = εc2
    for eb in np.linspace(0, ec2, n // 4):
        k = (ec2 - eb) / (h - yp)
        defs.append((ec2 + k * yp, k))
    out = []
    for et, k in defs:
        x = et / k if k > 1e-12 else 1e9 if et > 0 else 0.0
        s = np.where(h / 2 - y <= lam * x, ac * fcd, 0.0) if x > 0 else np.zeros_like(y)
        sb = np.clip((et - k * (h / 2 - yb)) * ES_ACO, -fyd, fyd)
        out.append((1e3 * ((s * A).sum() + (sb * Ab).sum()), 1e3 * ((s * A * y).sum() + (sb * Ab * yb).sum())))
    return np.array(out)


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
    """NBR 6118, 17.4.2.2. Na seção circular, retângulo equivalente bw = 0,88·D e d = 0,80·D
    (é o que o GEO5 usa em "Circle pile shear: simplified method", lido dos relatórios dele)."""
    fcd, ftd = fck / gc, 0.7 * round(fctm(fck), 2) / gc
    if sec["tipo"] == "circular":
        bw, d = 0.88 * sec["d"] - (sec.get("di") or 0), 0.8 * sec["d"]
    else:
        bw, d = sec["largura"], altura_util(sec, arm)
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


TAXAS = {"column": "pilar (column), NBR 6118, 17.3.5.3", "beam": "viga (beam), NBR 6118, 17.3.5.2"}
RHO_VIGA = ((20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90),              # NBR 6118:2014, tabela 17.3 (%)
            (.150, .150, .150, .164, .179, .194, .208, .211, .219, .226, .233, .239, .245, .251, .256))


def taxa(sec, arm, Nd, fck, fyk, gs, tipo):
    """Taxa de armadura longitudinal e limites, na opção escolhida em Reinf. ratio."""
    y, a = barras(sec, arm)
    As, Ac = float(a.sum()), sec["A"]
    rho, mx = As / Ac, 0.08
    if tipo == "column":
        mn = max(0.15 * max(Nd, 0) / 1e3 / (fyk / gs * Ac), 0.004)
    else:
        rho, mn, mx = 0.5 * rho, float(np.interp(fck, *RHO_VIGA)) / 100, 0.04
    return {"tipo": tipo, "As": As * 1e4, "rho": rho, "min": mn, "max": mx, "ok": mn <= rho + 1e-9 and rho <= mx}
