"""Cálculo manual da estaca isolada: capacidade vertical, recalque (Poulos), carga horizontal e seção de concreto."""
from __future__ import annotations

import math

from . import caso as C, concreto, horizontal, recalque, vertical


def peso(c, s, como_geo5=False):
    """Peso próprio da estaca com o empuxo da água abaixo do NA, com a área real da seção. No tubo o GEO5 usa o círculo cheio."""
    g = c["geometria"]
    topo, base = g["hz"] - g["h"], g["hz"] - g["h"] + g["l"]
    sub = min(max(base - max(c["na"], topo), 0.0), g["l"])
    return s["A_base" if como_geo5 else "A"] * (c["material"]["gamma"] * g["l"] - c["gamma_w"] * sub)


def verificar_vertical(c, v, Wp):
    out, eta = [], c["geometria"]["eta_g"]
    for q in c["cargas"]:
        N = q["N"]                                   # o GEO5 verifica todas as cargas, de projeto e de serviço
        W = Wp if c["peso_proprio"] else min(Wp, max(-N, 0.0))        # na tração o peso próprio sempre alivia a carga
        S = N + W
        trac = S < 0 or (N < 0 and not c["peso_proprio"])
        r = {"carga": q["nome"], "N": N, "Wp": W, "S": S, "tracao": trac}
        if c["verificacao"] == "SF":
            r["R"] = eta * (v["Rs"] if trac else v["Rs"] + v["Rb"])
            r["exigido"] = c["SFtp"] if trac else c["SFcp"]
            r["FS"] = r["R"] / abs(S) if abs(S) > 1e-9 else math.inf
            r["ok"] = r["FS"] >= r["exigido"]
        else:
            r["R"] = eta * (v["Rs"] / c["gama_st"] if trac else v["Rs"] / c["gama_s"] + v["Rb"] / c["gama_b"])
            r["exigido"], r["FS"] = 1.0, r["R"] / abs(S) if abs(S) > 1e-9 else math.inf
            r["ok"] = r["R"] >= abs(S)
        out.append(r)
    return out


def media(c, campo):
    """Média ponderada pela espessura ao longo do fuste enterrado, e o valor na camada da ponta."""
    g = c["geometria"]
    z0, z1, s = g["hz"], g["hz"] + g["l"] - g["h"], 0.0
    for cm in c["camadas"]:
        s += cm[campo] * max(min(cm["z_base"], z1) - max(cm["z_topo"], z0), 0)
    return s / (z1 - z0), vertical.camada(c, z1)[campo]


def assentamento(c, v, s, Ep, como_geo5=False):
    g = c["geometria"]
    Es, _ = media(c, "Es")
    Edm, Edb = media({**c, "camadas": [{**q, "Edef": horizontal.edef(q["Eoed"], q["nu"])} for q in c["camadas"]]}, "Edef")
    nu, _ = media(c, "nu")
    cv = recalque.curva(v["Rs"], v["Rb"], v["l"], s["d_eq"], Ep, s["A_base" if como_geo5 else "A"], Es, Edb / Edm, nu, c["slim"], g["eta_g"])
    cg = []
    for q in c["cargas"]:
        if q["tipo"] == "service":
            x = cv["recalque"](max(q["N"], 0.0))
            cg.append({"carga": q["nome"], "N": q["N"], "s": x, "ok": x <= c["slim"]})
    pts = [(0.0, 0.0), (cv["Rsy"], cv["sy"]), (cv["R_slim"], c["slim"])] if cv["sy"] < c["slim"] else [(0.0, 0.0), (cv["R_slim"], c["slim"])]
    if cv["su"] < c["slim"]:
        pts.insert(2, (cv["Pu"], cv["su"]))
    return {**{k: x for k, x in cv.items() if not callable(x)}, "cargas": cg, "pontos": pts}


def kh_do_acabado(c):
    """Há escavação e kh cresce com a profundidade em alguma camada: o resultado difere da regra do GEO5."""
    m = c["modelo_kh"]
    return c["geometria"]["hz"] > 0 and m in horizontal.CRESCENTES and (m != "csn" or any(not q["coesivo"] for q in c["camadas"]))


def lateral(c, s, Ep, como_geo5=False):
    out = []
    g, arm, mt = c["geometria"], c["armadura"], c["material"]
    diag = concreto.diagrama(s, arm, mt["fck"], mt["fyk"], c["gama_c"], c["gama_sa"], como_geo5=como_geo5)
    est = {"fi": arm["estribo_fi"], "s": arm["estribo_s"] / 1000} if arm["estribo_fi"] and arm["estribo_s"] else None
    perfil = lambda z: vertical.camada(c, z)  # noqa: E731
    for q in c["cargas"]:
        r = {}
        for eixo, H, M in (("x", q["Hx"], q["My"]), ("y", q["Hy"], q["Mx"])):
            se = s if eixo == "x" or s["tipo"] == "circular" else {**s, "d": s["altura"], "altura": s["largura"], "largura": s["altura"],
                                                                    "I": s["altura"] * s["largura"] ** 3 / 12}
            # no GEO5, momento positivo com força positiva alivia a flexão: gira a cabeça contra o sentido da força
            r[eixo] = horizontal.calcular(c["modelo_kh"], perfil, g, se, Ep, H, -M if eixo == "x" else M, limites=[cm["z_topo"] for cm in c["camadas"]],
                                          base_engastada=c["base_engastada"], cabeca_sem_giro=c["cabeca_sem_giro"], como_geo5=como_geo5)
        u = max(math.hypot(a, b) for a, b in zip(r["x"]["u"], r["y"]["u"]))
        V = max(math.hypot(a, b) for a, b in zip(r["x"]["V"], r["y"]["V"]))
        Mr = [math.hypot(a, b) for a, b in zip(r["x"]["M"], r["y"]["M"])]
        i = max(range(len(Mr)), key=Mr.__getitem__)
        d = {"carga": q["nome"], "tipo": q["tipo"], "N": q["N"], **r, "u": u, "V": V, "M": Mr[i], "zM": r["x"]["z"][i]}
        if q["tipo"] == "design":
            d["uso_flexao"], d["R_NM"] = concreto.uso(diag, q["N"], Mr[i])
            d["cortante"] = concreto.cortante(s, arm, V, mt["fck"], mt["fyk"], c["gama_c"], c["gama_sa"], est)
            d["taxa"] = concreto.taxa(s, arm, q["N"], mt["fck"], mt["fyk"], c["gama_sa"], arm["taxa"])
            d["ok"] = d["uso_flexao"] <= 1 and d["cortante"]["uso"] <= 1 and d["taxa"]["ok"]
        if c["u_adm"] and (q["tipo"] == "service" or not any(p["tipo"] == "service" for p in c["cargas"])):
            d["ok_u"] = u <= c["u_adm"]
        out.append(d)
    return {"cargas": out, "diagrama": diag.tolist()}


def calcular(c, como_geo5=False):
    """como_geo5: só para a comparação, com as regras do GEO5: tubo maciço no peso próprio e no recalque, ponta do NAVFAC sem o limite
    de 20 diâmetros, kh crescente a partir do terreno original e concreto sem o redutor ηc."""
    s = C.secao(c["geometria"])
    mt = c["material"]
    Ep = mt["Ecm"] or concreto.ecm(mt["fck"])
    v = vertical.calcular(c, s, como_geo5)
    Wp = peso(c, s, como_geo5)
    vv = verificar_vertical(c, v, Wp)
    a = assentamento(c, v, s, Ep, como_geo5)
    h = lateral(c, s, Ep, como_geo5)
    ver = {"vertical": all(q["ok"] for q in vv), "recalque": all(q["ok"] for q in a["cargas"]),
           "secao": all(q["ok"] for q in h["cargas"] if "ok" in q), "deslocamento": all(q["ok_u"] for q in h["cargas"] if "ok_u" in q)}
    av = []
    if not a["cargas"]:
        av.append("Sem carga de serviço (Service): o recalque da estaca não foi verificado.")
    if a["fora"]:
        av.append("Recalque: " + ", ".join(a["fora"]) + " fora da faixa em que a leitura dos ábacos foi conferida com o GEO5 (l/d de 3 a 40, K de 100 a 10000, Eb/Ef até 20).")
    if c["geometria"]["tecnologia"] == "escavada" and c["gama_c"] < 1.6:
        av.append(f"γc = {c['gama_c']:.2f}".replace(".", ",") + " vale só para estaca pré-moldada. A NBR 6122 pede mais para estaca moldada no solo: de 1,6 (raiz) a 3,1 (escavada sem fluido, C25) ou 5,0 (C40).")
    if s["di"]:
        av.append("Estaca tubular: o app usa a área real da parede no peso próprio e no recalque. O GEO5 usa a estaca maciça, com peso de "
                  + f"{s['A_base'] / s['A']:.1f}".replace(".", ",") + " vezes o da parede"
                  + ("; na tração, o fator de segurança do GEO5 sai maior que o real." if any(q["tracao"] for q in vv) else "."))
    if "z_lim" in v["base"]:
        b = v["base"]
        n = lambda x, k: f"{x:.{k}f}".replace(".", ",")  # noqa: E731
        av.append(f"Ponta a {n(v['l'], 2)} m, mais de 20 diâmetros: pelo NAVFAC, a tensão na ponta fica limitada à da profundidade de {n(b['z_lim'], 2)} m, "
                  f"{n(b['sigma'], 1)} kPa em vez de {n(b['sigma_ponta'], 1)} kPa. O GEO5 usa a tensão inteira.")
    if kh_do_acabado(c):
        av.append("Há escavação: o módulo de reação que cresce com a profundidade conta a partir do terreno acabado. O GEO5 conta do terreno original, e o deslocamento dele sai menor.")
    if not c["u_adm"]:
        av.append("Sem deslocamento horizontal admissível: o deslocamento é calculado, mas não é verificado.")
    if vertical.camada(c, c["geometria"]["hz"] + v["l"])["z_topo"] > c["geometria"]["hz"] + v["l"] - 1e-9:
        av.append("A ponta da estaca fica exatamente no limite entre duas camadas; a ponta usa a camada de baixo.")
    return {"secao": s, "Ep": Ep, "vertical": v, "Wp": Wp, "Wp_geo5": peso(c, s, True), "ver_vertical": vv, "recalque": a, "horizontal": h, "verificacoes": ver,
            "ok": all(ver.values()), "avisos": av}
