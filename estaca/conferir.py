"""Compara o cálculo próprio com o relatório do GEO5 Pile."""
from __future__ import annotations

import math

from . import calculo

GAMA_GEO5 = (1.4, 1.15)                 # γc e γs da configuração Brasil do GEO5 (NBR 6118)
TOL, TOL_RECALQUE = 1.0, 3.0            # %; o recalque sai de ábacos, lidos ponto a ponto dos dois lados


def comparar(c, r, geo):
    """A coluna do app é refeita com as regras do GEO5 (ver calculo.calcular); o dimensionamento e a memória seguem com as do app."""
    tubo = bool(r["secao"]["di"])
    gamas = (c["gama_c"], c["gama_sa"])
    if gamas != GAMA_GEO5:
        c = {**c, "gama_c": GAMA_GEO5[0], "gama_sa": GAMA_GEO5[1]}
    regras = [t for t, x in (("estaca tubular maciça no peso próprio e no recalque, e não a área real da parede", tubo),
                             ("ponta do NAVFAC com a tensão inteira, sem o limite de 20 diâmetros", "z_lim" in r["vertical"]["base"]),
                             ("kh crescente contado do terreno original, e não do acabado", calculo.kh_do_acabado(c)),
                             ("concreto acima de 40 MPa sem o redutor ηc", c["material"]["fck"] > 40)) if x]
    if regras or gamas != GAMA_GEO5:
        r = calculo.calcular(c, como_geo5=True)
    linhas, fora = [], []

    def par(nome, a, b, casas=2, abs_=0.02, tol=TOL):
        if a is None or b is None:
            return
        dif = 0.0 if abs(a - b) < 1e-12 else 100 * (a - b) / b if b else math.inf
        ok = abs(a - b) <= abs_ or abs(dif) <= tol
        linhas.append({"nome": nome, "app": float(a), "geo5": float(b), "dif": float(dif) if math.isfinite(dif) else 0.0, "casas": casas, "ok": bool(ok)})
        if not ok:
            fora.append(nome)
    v, a, h = r["vertical"], r["recalque"], r["horizontal"]["cargas"]
    sf = c["verificacao"] == "SF"
    for trac, chave, nome in ((False, "comp", "compressão"), (True, "trac", "tração")):
        qs, g = [q for q in r["ver_vertical"] if q["tracao"] == trac and abs(q["S"]) > 1e-9], geo["ver_" + chave]
        if not qs or not g:
            continue
        pior = min(qs, key=lambda q: q["FS"])
        if trac:
            par("Resistência à tração (kN)", pior["R"], g["R"])
            par("Peso próprio Wp (kN)", pior["Wp"], g["wp"])
        else:
            par("Resistência do fuste Rs (kN)", v["Rs"] / (1 if sf else c["gama_s"]), geo["Rs"])
            par("Resistência da ponta Rb (kN)", v["Rb"] / (1 if sf else c["gama_b"]), geo["Rb"])
            if "Nq" == v["base"]["nome_N"]:
                par("Nq", v["base"]["N"], geo["Nq"], abs_=0.011)
            elif "Nc" == v["base"]["nome_N"] and geo["Nc"]:
                par("Nc", v["base"]["N"], geo["Nc"], abs_=0.011)
            par("Resistência total (kN)", pior["R"], g["R"])
        par(f"Carga vertical, {nome} (kN)", abs(pior["S"]), g["V"])
        if sf:
            par(f"Fator de segurança à {nome}", pior["FS"], g["FS"], abs_=0.011)
    par("Carga Rsy, fim do atrito do fuste (kN)", a["Rsy"], geo["Ryu"], tol=TOL_RECALQUE)
    par("Recalque sy (mm)", a["sy"], geo["sy"], 1, 0.11, TOL_RECALQUE)
    par(f"Carga para o recalque de {c['slim']:g} mm (kN)".replace(".", ","), a["R_slim"], geo["R25"], tol=TOL_RECALQUE)
    sv = [q["s"] for q in a["cargas"] if math.isfinite(q["s"])]
    if sv and geo["recalque_servico"] is not None:
        par("Recalque da carga de serviço (mm)", max(sv), geo["recalque_servico"], 1, 0.11, TOL_RECALQUE)
    par("Deslocamento horizontal máximo (mm)", max(q["u"] for q in h), geo["umax"], 1, 0.11)
    par("Cortante máximo (kN)", max(q["V"] for q in h), geo["Vmax"])
    par("Momento máximo (kN·m)", max(q["M"] for q in h), geo["Mmax"])
    pj = [q for q in h if q["tipo"] == "design"]
    if pj:                              # com várias cargas o GEO5 mostra só a mais desfavorável
        pior = max(pj, key=lambda q: q["uso_flexao"])
        par("NRd da seção (kN)", pior["R_NM"][0], geo["NRd"])
        par("MRd da seção (kN·m)", pior["R_NM"][1], geo["MRd"])
        par("VRd da seção (kN)", pj[0]["cortante"]["VRd"], geo["VRd"])
        if geo["rho"] is not None:
            par("Taxa de armadura (%)", 100 * pj[0]["taxa"]["rho"], geo["rho"], 3, 0.0015)
    return {"linhas": linhas, "fora": fora, "confere": not fora,
            "nota": f"Tolerância de {TOL:.0f} % ou do arredondamento do relatório do GEO5; {TOL_RECALQUE:.0f} % na curva de recalque, que sai de ábacos."
            + (" Nesta comparação o app segue as regras do GEO5: " + "; ".join(regras) + ". Por isso alguns valores diferem dos do resto da memória." if regras else "")
            + ("" if gamas == GAMA_GEO5 else " O GEO5, na configuração Brasil, usa γc = 1,40 e γs = 1,15 em qualquer estaca; nesta comparação a seção foi refeita com esses valores, e a verificação usa os informados.")}
