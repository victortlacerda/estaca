"""Regras em que o app difere do GEO5: ponta do NAVFAC limitada a 20 diâmetros, kh a partir do terreno acabado e ηc acima de 40 MPa.
Na comparação, as três voltam à regra do GEO5. python testes/teste_regras_proprias.py"""
import copy
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from estaca import calculo, caso, concreto, conferir, horizontal, vertical  # noqa: E402


def ler(nome, **geo):
    d = json.loads((RAIZ / "exemplos" / f"{nome}.json").read_text(encoding="utf-8"))
    d["geometria"].update(geo)
    return d


class Geo(dict):
    def __missing__(self, k):
        return None


def falso(r):
    """O que o GEO5 devolveria com as regras dele."""
    h, v = r["horizontal"]["cargas"], r["vertical"]
    return Geo(ver_comp=Geo(R=r["ver_vertical"][0]["R"]), Rs=v["Rs"], Rb=v["Rb"], Nq=v["base"]["N"], umax=max(q["u"] for q in h),
               Vmax=max(q["V"] for q in h), Mmax=max(q["M"] for q in h))


perto = lambda a, b, t=1e-9: abs(a - b) <= t * max(abs(b), 1)  # noqa: E731

# ponta a mais de 20 diâmetros
c = caso.normalizar(ler("exemplo_tubular_cravada"))
r, g = calculo.calcular(c), calculo.calcular(c, como_geo5=True)
b, d, l = r["vertical"]["base"], r["secao"]["d"], r["vertical"]["l"]
print(f"tubular d = {d} m, l = {l} m: FS {g['ver_vertical'][0]['FS']:.2f} (regra do GEO5) e {r['ver_vertical'][0]['FS']:.2f} (app)")
assert l > 20 * d and perto(b["z_lim"], 20 * d) and perto(b["sigma"], vertical.tensao(c, 20 * d)) and perto(b["sigma_ponta"], vertical.tensao(c, l))
assert perto(r["vertical"]["Rb"] / g["vertical"]["Rb"], b["sigma"] / b["sigma_ponta"]) and perto(r["vertical"]["Rs"], g["vertical"]["Rs"])
assert any("20 diâmetros" in a for a in r["avisos"])
k = conferir.comparar(c, r, falso(g))
assert k["confere"] and "20 diâmetros" in k["nota"], k
# até 20 diâmetros nada muda
c = caso.normalizar(ler("exemplo_escavada_12m"))
r, g = calculo.calcular(c), calculo.calcular(c, como_geo5=True)
assert r["vertical"] == g["vertical"] and r["horizontal"] == g["horizontal"] and "regras do GEO5" not in conferir.comparar(c, r, falso(g))["nota"]

# escavação: o resultado é o da mesma estaca num terreno que já começa na cota acabada
e = ler("exemplo_tubular_cravada", hz=5.0)
c = caso.normalizar(e)
assert c["modelo_kh"] in horizontal.CRESCENTES
r, g = calculo.calcular(c), calculo.calcular(c, como_geo5=True)
h, hg = (max(x["horizontal"]["cargas"], key=lambda q: q["u"]) for x in (r, g))
print(f"5 m escavados: u {hg['u']:.1f} e {h['u']:.1f} mm; M {hg['M']:.0f} e {h['M']:.0f} kN·m")
f = copy.deepcopy(e)
f["geometria"]["hz"], resta = 0.0, 5.0
while f["camadas"][0].get("espessura") and f["camadas"][0]["espessura"] <= resta + 1e-9:
    resta -= f["camadas"].pop(0)["espessura"]
if resta > 1e-9 and f["camadas"][0].get("espessura"):
    f["camadas"][0]["espessura"] -= resta
if f.get("na") is not None:
    f["na"] = max(f["na"] - 5.0, 0.0)
q = max(calculo.calcular(caso.normalizar(f))["horizontal"]["cargas"], key=lambda q: q["u"])
assert h["u"] > hg["u"] and perto(h["u"], q["u"], 1e-6) and perto(h["M"], q["M"], 1e-6), (h["u"], q["u"])
assert any("terreno acabado" in a for a in r["avisos"])
k = conferir.comparar(c, r, falso(g))
assert k["confere"] and "terreno original" in k["nota"], k

# ηc
assert concreto.eta_c(40) == 1 and perto(concreto.eta_c(50), .8 ** (1 / 3)) and perto(concreto.eta_c(60), (2 / 3) ** (1 / 3))
for fck in (25, 40, 45, 50, 60):
    lam, s = concreto.bloco(fck, False)
    assert perto(s, concreto.bloco(fck, False, True)[1] * concreto.eta_c(fck))
    print(f"C{fck}: ηc = {concreto.eta_c(fck):.3f}")
e = ler("exemplo_escavada_12m")
for fck in (40, 50):
    c = caso.normalizar({**e, "material": {**e["material"], "fck": fck}})
    r, g = calculo.calcular(c), calculo.calcular(c, como_geo5=True)
    u, ug = (next(q for q in x["horizontal"]["cargas"] if q["tipo"] == "design")["uso_flexao"] for x in (r, g))
    assert math.isclose(u, ug) if fck == 40 else u > ug, (fck, u, ug)
    assert ("redutor ηc" in conferir.comparar(c, r, falso(g))["nota"]) == (fck > 40)
print("teste_regras_proprias: OK")
