"""Curva carga-recalque linear de Poulos e Davis (1980), como no quadro Settlement do GEO5 (linear, Poulos).

O GEO5 não publica os pontos que lê dos ábacos (figuras 5.11 a 5.22 do livro), e a leitura dele se afasta das figuras em até 15 % nas
estacas longas. As tabelas abaixo foram ajustadas a 69 leituras feitas no próprio GEO5 (l/d de 3 a 40, K de 100 a 5600, ν de 0,10 a
0,45, Eb/Ef de 1 a 20): β e I ficam a menos de 1 % das dele. Medidas e ajuste: testes_geo5/medidas e testes_geo5/ajustar_abacos.py."""
from __future__ import annotations

import math

import numpy as np

LD = (2, 3, 5, 7.5, 10, 12, 15, 17.5, 20, 25, 30, 40, 50)                          # 2 e 50: tendência do ábaco, sem medida no GEO5
BETA0 = (.613, .510, .1804, .1410, .0997, .0942, .0856, .0757, .0706, .0613, .0514, .0413, .0362)
I0 = (.3265, .2660, .2001, .1750, .1499, .1299, .1001, .0926, .0852, .0711, .0651, .0519, .0428)
CK_K, RK_K = (100, 300, 1000, 3000, 10000), (100, 300, 1000, 1500, 3000, 10000)
CK = {5: (.927, .9348, .9775, 1, 1), 10: (.8072, .8726, .9474, .9722, 1), 15: (.6617, .7918, .9348, .9671, 1),
      25: (.4227, .6443, .9001, .9469, 1), 40: (.2831, .542, .8441, .9144, 1)}
RK = {5: (1.13, 1.0987, 1.026, 1, 1, 1), 10: (1.3047, 1.2029, 1.0415, 1.0017, 1.0013, 1), 15: (1.4576, 1.306, 1.1268, 1.0603, 1.0186, 1),
      25: (1.8035, 1.5112, 1.2998, 1.1764, 1.066, 1), 40: (2.5466, 1.8348, 1.3559, 1.2609, 1.135, 1)}
EB = (1, 1.2, 1.5, 2, 3, 6, 20)
CB = {5: (1, 1.1031, 1.3217, 1.5941, 2.3803, 2.494, 3.3199), 10: (1, 1.4361, 1.9316, 2.5246, 3.6266, 4.3191, 6.486),
      25: (1, 1.7084, 2.6444, 3.6504, 5.1561, 7.6809, 10.8948), 40: (1, 1.4672, 2.0057, 2.7157, 3.714, 5.346, 7.626)}   # K ≥ 1000
CB_100 = ((12, 25), (.9317, .7716))                                                # parte de Cb − 1 que vale em K = 100
NU = (0, .1, .2, .3, .35, .4, .45, .5)
CV = {100: (.632, .692, .7336, .7733, .8126, .854, .916, 1), 1000: (.7155, .746, .766, .801, .8304, .864, .926, 1)}
RV = {100: .8709, 1000: .7687}                                                     # valor em ν = 0; reta até 1 em ν = 0,5
FAIXA = {"l/d": (3, 40), "K": (100, 10000), "Eb/Ef": (0, 20)}


def _log(x, xs, ys):
    return float(np.interp(math.log10(x), np.log10(xs), ys))


def _familia(fam, chave, valor, log=False):
    """Interpola entre curvas: fam[chave_i] -> função valor(curva). Fora da faixa fica na curva do extremo."""
    ks = sorted(fam)
    v = [valor(fam[k]) for k in ks]
    return _log(max(chave, 1e-9), ks, v) if log else float(np.interp(chave, ks, v))


def fatores(ld, K, EbEs, nu):
    f = {"beta0": float(np.exp(np.interp(ld, LD, np.log(BETA0)))), "I0": float(np.exp(np.interp(ld, LD, np.log(I0))))}
    f["Ck"] = _familia(CK, ld, lambda c: _log(K, CK_K, c))
    f["Rk"] = _familia(RK, ld, lambda c: _log(K, RK_K, c))
    g = float(np.interp(ld, *CB_100))
    f["Cb"] = 1 + (_familia(CB, ld, lambda c: _log(max(EbEs, 1.0), EB, c)) - 1) * _log(K, (100, 1000), (g, 1))
    f["Cv"] = _familia(CV, K, lambda c: float(np.interp(nu, NU, c)), True)
    f["Rv"] = _familia(RV, K, lambda a: a + (1 - a) * nu / .5, True)
    f["beta"] = f["beta0"] * f["Ck"] * f["Cb"] * f["Cv"]
    f["I"] = f["I0"] * f["Rk"] * f["Rv"]
    f["fora"] = [n for (n, (a, b)), x in zip(FAIXA.items(), (ld, K, EbEs)) if not a - 1e-6 <= x <= b + 1e-6]
    return f


def curva(Rs, Rb, l, d, Ep, A, Es, razao, nu, slim, eta=1.0):
    """Rs e Rb em kN (sem fatores de segurança); módulos em MPa; d = diâmetro do círculo de mesma área
    externa e A = área do concreto (m²), que no tubo é a da parede; razao = Edef na ponta / Edef médio no fuste;
    slim em mm; eta = eficiência no grupo, que no GEO5 reduz só a resistência última."""
    Ra = A / (math.pi * d * d / 4)                      # razão de área de Poulos: 1 na estaca maciça
    K = Ep * Ra / Es
    f = fatores(l / d, K, razao, nu)
    b = f["beta"]
    Rsy = Rs / (1 - b)
    sy = f["I"] * Rsy / (d * Es)                        # kN/(m·MPa) = mm
    Rsy0, sy0 = Rsy, sy
    Pu = eta * (Rs + Rb)
    if Rsy > Pu:                                        # a ponta se esgota junto: a curva para em Ru
        Rsy, sy = Pu, sy * Pu / Rsy
    comp = max(Pu - Rsy, 0.0) * l / (A * Ep)            # encurtamento da estaca com a carga que passa de Rsy
    su = sy + (Rb * f["I"] / (b * d * Es) + comp if Pu > Rsy else 0.0)
    m = (Pu - Rsy) / (su - sy) if Pu > Rsy else 0.0     # depois de Rsy só a ponta recebe carga: reta até (su, Pu)
    R = lambda s: min(s / sy * Rsy if s <= sy else Rsy + (s - sy) * m, Pu)  # noqa: E731
    rec = lambda P: P / Rsy * sy if P <= min(Rsy, Pu) else sy + (P - Rsy) / m if P <= Pu else math.inf  # noqa: E731
    return {**f, "K": K, "Ra": Ra, "Es": Es, "razao": razao, "nu": nu, "Rsy": Rsy, "Rsy0": Rsy0, "sy0": sy0, "sy": sy, "Pu": Pu, "su": su, "comp": comp, "slim": slim, "R_slim": R(slim), "R": R, "recalque": rec}
