"""γc da NBR 6122 no projeto e γc = 1,40 (configuração Brasil) só na comparação com o GEO5. python testes/teste_gama_c.py"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from estaca import calculo, caso, conferir  # noqa: E402

c = caso.ler(RAIZ / "exemplos/exemplo_escavada_12m.json")
assert c["gama_c"] == 3.1
r, r14 = calculo.calcular(c), calculo.calcular({**c, "gama_c": 1.4})
p, q = (next(x for x in k["horizontal"]["cargas"] if x["tipo"] == "design") for k in (r, r14))
assert p["uso_flexao"] > q["uso_flexao"] and not r["avisos"]
assert any("NBR 6122" in a for a in r14["avisos"])


class Geo(dict):
    def __missing__(self, k):
        return None


geo = Geo(NRd=q["R_NM"][0], MRd=q["R_NM"][1], VRd=q["cortante"]["VRd"], umax=None)
k = conferir.comparar(c, r, geo)
assert k["confere"] and "1,40" in k["nota"] and any(x["nome"].startswith("MRd") for x in k["linhas"]), k
print("teste_gama_c: OK")
