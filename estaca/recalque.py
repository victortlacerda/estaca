"""Curva carga-recalque linear de Poulos e Davis (1980), como no quadro Settlement do GEO5 (linear, Poulos).

Os fatores saem dos ábacos do livro reproduzidos na ajuda do GEO5 (figuras 5.11 a 5.22), lidos ponto a ponto."""
from __future__ import annotations

import math

import numpy as np

LD = (2, 3, 4, 5, 7.5, 10, 15, 20, 25, 30, 35, 40, 45, 50)
BETA0 = (.273, .227, .196, .173, .135, .112, .083, .068, .058, .0505, .0454, .0413, .0382, .0362)     # db/d = 1
I0 = (.356, .290, .246, .214, .166, .138, .105, .0878, .0741, .0646, .0575, .0517, .0469, .0426)
K_ = (10, 15, 20, 30, 50, 70, 100, 150, 200, 300, 500, 700, 1000, 2000, 5000, 10000)
CK = {2: (.613, .700, .759, .832, .903, .938, .959, .975, .983, .989, .994, .996, .998, 1, 1, 1),
      5: (.456, .5375, .6205, .7375, .844, .894, .927, .952, .964, .978, .988, .992, .996, 1, 1, 1),
      10: (.243, .309, .371, .478, .684, .775, .843, .900, .927, .953, .975, .984, .990, .997, 1, 1),
      25: (.060, .104, .142, .207, .329, .435, .550, .670, .7525, .836, .905, .938, .962, .985, .996, 1),
      50: (.022, .037, .050, .075, .118, .165, .235, .360, .4505, .590, .753, .827, .881, .953, .990, 1)}
RK = {1: (1.111, 1.085, 1.066, 1.044, 1.022, 1.014, 1.009, 1.004, 1.002, 1, 1, 1, 1, 1, 1, 1),
      2: (1.228, 1.1625, 1.128, 1.093, 1.063, 1.047, 1.030, 1.018, 1.012, 1.006, 1.002, 1, 1, 1, 1, 1),
      5: (1.554, 1.428, 1.362, 1.286, 1.210, 1.168, 1.130, 1.095, 1.074, 1.050, 1.026, 1.016, 1.009, 1.003, 1, 1),
      10: (2.276, 2.046, 1.880, 1.675, 1.473, 1.372, 1.288, 1.218, 1.176, 1.130, 1.083, 1.057, 1.030, 1.010, 1.002, 1),
      25: (4.0, 3.52, 3.20, 2.814, 2.373, 2.110, 1.872, 1.659, 1.537, 1.400, 1.267, 1.201, 1.145, 1.075, 1.022, 1.005),
      50: (6.5, 5.7, 5.1, 4.35, 3.55, 3.17, 2.824, 2.460, 2.218, 1.931, 1.6505, 1.506, 1.381, 1.209, 1.072, 1.025)}
EB = (1, 1.2, 1.5, 2, 3, 5, 7, 10, 20, 30, 50, 100, 200, 500, 1000)
CB = {5: {100: (1, 1.13, 1.354, 1.633, 2.02, 2.45, 2.69, 2.93, 3.275, 3.405, 3.516, 3.599, 3.6105, 3.629, 3.639),
          1000: (1, 1.13, 1.354, 1.633, 2.02, 2.466, 2.73, 3.0, 3.473, 3.649, 3.803, 3.922, 3.965, 3.985, 4.0)},
      10: {100: (1, 1.40, 1.90, 2.62, 3.68, 4.85, 5.50, 6.0, 6.647, 6.9275, 7.1925, 7.398, 7.504, 7.539, 7.553),
           1000: (1, 1.40, 1.90, 2.62, 3.68, 4.874, 5.556, 6.31, 7.459, 7.95, 8.366, 8.759, 8.958, 9.09, 9.09)}}
RB = {5: {100: (1, .945, .8796, .7984, .7095, .6137, .5597, .5076, .4304, .3935, .3517, .3086, .2808, .2622, .2581),
          1000: (1, .927, .8462, .7386, .6041, .456, .3738, .2981, .1952, .1516, .1094, .0689, .0453, .0304, .0288)},
      10: {100: (1, .9504, .9041, .8386, .7618, .6841, .6407, .6012, .5429, .5167, .4912, .4685, .4567, .4509, .4484),
           1000: (1, .935, .85, .755, .635, .51, .445, .395, .285, .242, .195, .135, .11, .082, .080)}}
NU = (0, .1, .2, .3, .35, .4, .45, .5)
CV = {100: (.632, .692, .7336, .780, .811, .854, .916, 1), 1000: (.7155, .7414, .7646, .797, .826, .869, .926, 1)}
RV = {100: .873, 500: .825}                                                        # valor em ν = 0; reta até 1 em ν = 0,5


def _log(x, xs, ys):
    return float(np.interp(math.log10(x), np.log10(xs), ys))


def _familia(fam, chave, valor, log=False):
    """Interpola entre curvas: fam[chave_i] -> função valor(curva). Fora da faixa fica na curva do extremo."""
    ks = sorted(fam)
    v = [valor(fam[k]) for k in ks]
    return _log(max(chave, 1e-9), ks, v) if log else float(np.interp(chave, ks, v))


def fatores(ld, K, EbEs, nu):
    f = {"beta0": float(10 ** np.interp(ld, LD, np.log10(BETA0))), "I0": float(10 ** np.interp(ld, LD, np.log10(I0)))}
    f["Ck"] = _familia(CK, ld, lambda c: _log(K, K_, c))
    f["Rk"] = _familia(RK, ld, lambda c: _log(K, K_, c))
    e = max(EbEs, 1.0)
    f["Cb"] = _familia(CB, ld, lambda q: _familia(q, K, lambda c: _log(e, EB, c), True))
    f["Rb"] = _familia(RB, ld, lambda q: _familia(q, K, lambda c: _log(e, EB, c), True))
    f["Cv"] = _familia(CV, K, lambda c: float(np.interp(nu, NU, c)), True)
    f["Rv"] = _familia(RV, K, lambda a: a + (1 - a) * nu / .5, True)
    f["beta"] = f["beta0"] * f["Ck"] * f["Cb"] * f["Cv"]
    f["I"] = f["I0"] * f["Rk"] * f["Rb"] * f["Rv"]
    return f


def curva(Rs, Rb, l, d, Ep, Ra, Es, Eb, nu, slim):
    """Rs e Rb em kN (sem fatores de segurança); módulos em MPa; slim em mm."""
    K = Ep * Ra / Es
    f = fatores(l / d, K, Eb / Es, nu)
    b = f["beta"]
    Rsy = Rs / (1 - b)
    sy = f["I"] * Rsy / (d * Es)                        # kN/(m·MPa) = mm
    Pu = Rs + Rb
    su = sy + (Pu - Rsy) * f["I"] / (b * d * Es)        # depois de Rsy só a ponta recebe carga
    R = lambda s: s / sy * Rsy if s <= sy else min(Rsy + (s - sy) * b * d * Es / f["I"], Pu)  # noqa: E731
    rec = lambda P: P / Rsy * sy if P <= Rsy else sy + (P - Rsy) * f["I"] / (b * d * Es) if P <= Pu else math.inf  # noqa: E731
    return {**f, "K": K, "Es": Es, "Eb": Eb, "nu": nu, "Rsy": Rsy, "sy": sy, "Pu": Pu, "su": su, "slim": slim, "R_slim": R(slim), "R": R, "recalque": rec}
