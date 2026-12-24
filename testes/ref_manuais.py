"""Exemplos resolvidos dos manuais de engenharia da Fine (EM13, EM14 e EM16), refeitos com o cálculo próprio."""
import math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from estaca import horizontal as Hz
CS = {"Eoed": 8.0, "nu": .35, "beta": 10, "k": 60, "coesivo": True, "nh": 0, "E": 5.0}
SF = {"Eoed": 21.0, "nu": .30, "beta": 15, "k": 150, "coesivo": False, "nh": 4.5, "E": 15.5}
sec = {"d": 1.0, "I": math.pi / 64}
for E in (30000, 29000, 27000):
  for m, alvo in (("constant", (4.2, 120)), ("linear", (6.4, 174.44)), ("csn", (5.6, 149.87)), ("vesic", (9.3, 120))):
    for s in (1, -1):
        r = Hz.calcular(m, lambda z: CS if z < 6 else SF, {"l": 12.0, "h": 0, "hz": 0}, sec, E, 85.0, s * 120.0)
        print(E, m, s, alvo, [round(r[k], 2) for k in ("umax", "Mmax", "Vmax")], round(min(r["u"]), 2), round(max(r["u"]), 2), round(min(r["M"]), 2), round(max(r["M"]), 2), round(min(r["V"]), 2))
from estaca import vertical as V
def caso(m, **k):
    c = {"metodo": m, "kdc": 1.0, "Nq": 10.0, "Np": 30.0, "Nc": None, "na": 1e3, "gamma_w": 10.0,
     "geometria": {"l": 12.0, "h": 0.0, "hz": 0.0, "tecnologia": "escavada"},
     "camadas": [dict(CS, nome="CS", z_topo=0, z_base=6.0, gamma=18.5, gamma_sat=20.5, drenado=False, phi=24.5, cu=50, alfa=.6, K=None, delta=None, beta_p=.30),
                 dict(SF, nome="S-F", z_topo=6.0, z_base=1e9, gamma=17.5, gamma_sat=19.5, drenado=True, phi=29.5, cu=0, alfa=0, K=None, delta=None, beta_p=.45)]}
    return {**c, **k}
s1 = {"d": 1.0, "perimetro": math.pi, "A_base": math.pi / 4}
for m, alvo in (("navfac", (676.82, 1542.24)), ("effective", (1546.09, 4626.71))):
    r = V.calcular(caso(m), s1); print(m, alvo, round(r["Rs"] / 1.1, 2), round(r["Rb"] / 1.1, 2))
