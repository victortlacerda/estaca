"""Exemplos resolvidos dos manuais de engenharia da Fine (EM13 e EM16), refeitos com o cálculo próprio. python testes/ref_manuais.py"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from estaca import horizontal as Hz, vertical as V  # noqa: E402

CS = {"Eoed": 8.0, "nu": .35, "beta": 10, "k": 60, "coesivo": True, "nh": 0, "E": 5.0}
SF = {"Eoed": 21.0, "nu": .30, "beta": 15, "k": 150, "coesivo": False, "nh": 4.5, "E": 15.5}
sec = {"d": 1.0, "I": math.pi / 64, "perimetro": math.pi, "A_base": math.pi / 4}
falhas = 0


def conferir(nome, x, alvo, tol):
    global falhas
    ok = abs(x - alvo) <= tol
    falhas += not ok
    print(f"{'ok ' if ok else 'ERRO'} {nome}: {x:.2f} (manual {alvo})")


for m, u, M in (("constant", 4.2, 120), ("linear", 6.4, 174.44), ("csn", 5.6, 149.87), ("vesic", 9.3, 120)):
    r = Hz.calcular(m, lambda z: CS if z < 6 else SF, {"l": 12.0, "h": 0, "hz": 0}, sec, 30000, 85.0, -120.0)
    conferir(f"EM16 {m}, deslocamento (mm)", r["umax"], u, .06)
    conferir(f"EM16 {m}, momento (kN·m)", r["Mmax"], M, .005 * M)
base = {"kdc": 1.0, "Nq": 10.0, "Np": 30.0, "Nc": None, "na": 1e3, "gamma_w": 10.0, "geometria": {"l": 12.0, "h": 0.0, "hz": 0.0, "tecnologia": "escavada"},
        "camadas": [dict(CS, nome="CS", z_topo=0, z_base=6.0, gamma=18.5, gamma_sat=20.5, drenado=False, phi=24.5, cu=50, alfa=.6, K=None, delta=None, beta_p=.30),
                    dict(SF, nome="S-F", z_topo=6.0, z_base=1e9, gamma=17.5, gamma_sat=19.5, drenado=True, phi=29.5, cu=0, alfa=0, K=None, delta=None, beta_p=.45)]}
for m, rs, rb in (("navfac", 676.82, 1542.24), ("effective", 1546.09, 4626.71)):
    r = V.calcular({**base, "metodo": m}, sec)
    conferir(f"EM13 {m}, fuste (kN)", r["Rs"] / 1.1, rs, .02)
    conferir(f"EM13 {m}, ponta (kN)", r["Rb"] / 1.1, rb, .02)
sys.exit(1 if falhas else 0)
