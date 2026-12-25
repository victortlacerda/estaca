"""Caso de cálculo da estaca isolada: leitura e conferência dos valores.

Profundidades em metros a partir do terreno original (original grade, OG), z para baixo. Os campos do GEO5 têm duas casas;
o caso é arredondado do mesmo jeito para os dois cálculos usarem os mesmos números. Campo opcional vazio significa
"calcular pela regra do GEO5" e aparece assim na memória; valor obrigatório que falta vira erro."""
from __future__ import annotations

import json
import math
from pathlib import Path

from . import concreto, horizontal, vertical

SEM_AGUA = 1e3
SECOES = {"circular": ("circular", ("d",)), "pipe": ("tubular (pipe)", ("d", "t")), "square": ("quadrada (square)", ("a",))}
ROTULOS = {"d": "Diâmetro d", "t": "Espessura da parede t (Thickness)", "a": "Lado a (Pile width)", "l": "Comprimento da estaca l",
           "h": "Cabeça acima do terreno h (Pile head offset)", "hz": "Profundidade do terreno acabado hz (Depth of finished grade)"}
TECNOLOGIAS = {"escavada": "escavada (Bored piles)", "cravada": "cravada (Driven piles)"}
VERIFICACOES = {"SF": "fatores de segurança (Safety factors, ASD)", "LS": "estados limites (Limit states, LSD)"}


class ErroCaso(ValueError):
    pass


def _num(d, k, onde, padrao=None, minimo=None, positivo=False, opcional=False, casas=None):
    v = d.get(k)
    if v in (None, ""):
        if opcional:
            return None
        if padrao is None:
            raise ErroCaso(f"{onde}: falta o valor de {k}")
        v = padrao
    try:
        v = float(str(v).replace(",", "."))
    except ValueError:
        raise ErroCaso(f"{onde}: {k} não é um número ({v!r})") from None
    if not math.isfinite(v):
        raise ErroCaso(f"{onde}: {k} não é um número finito")
    if positivo and v <= 0:
        raise ErroCaso(f"{onde}: {k} tem de ser maior que zero")
    if minimo is not None and v < minimo:
        raise ErroCaso(f"{onde}: {k} tem de ser pelo menos {minimo:g}")
    return v if casas is None else round(v, casas)


def secao(g):
    """Propriedades da seção. d: largura que recebe a reação do solo (diâmetro ou lado); d_eq: diâmetro do círculo de mesma área,
    que entra nos ábacos de recalque. No recalque o GEO5 toma a estaca tubular como cheia, com a área A_base."""
    t = g["secao"]
    if t in ("circular", "pipe"):
        d, di = g["d"], (g["d"] - 2 * g["t"] if t == "pipe" else 0.0)
        A, I = math.pi / 4 * (d * d - di * di), math.pi / 64 * (d ** 4 - di ** 4)
        return {"tipo": "circular", "d": d, "di": di, "altura": d, "largura": d, "A": A, "I": I, "A_base": math.pi * d * d / 4,
                "perimetro": math.pi * d, "d_eq": d}
    a = b = g["a"]
    return {"tipo": "retangular", "d": a, "di": 0.0, "altura": b, "largura": a, "A": a * b, "I": a * b ** 3 / 12, "A_base": a * b,
            "perimetro": 2 * (a + b), "d_eq": math.sqrt(4 * a * b / math.pi)}


def _camadas(c, metodo, kh):
    if not c.get("camadas"):
        raise ErroCaso("O caso não tem camadas de solo.")
    out, z = [], 0.0
    for i, cm in enumerate(c["camadas"], 1):
        onde, ult = f"camada {i}", i == len(c["camadas"])
        d = {"nome": str(cm.get("nome") or f"Camada {i}").strip()}
        d["espessura"] = 0.0 if ult else _num(cm, "espessura", onde, positivo=True, casas=2)
        d["gamma"], d["gamma_sat"] = _num(cm, "gamma", onde, positivo=True, casas=2), _num(cm, "gamma_sat", onde, positivo=True, casas=2)
        d["nu"], d["Eoed"], d["Es"] = _num(cm, "nu", onde, minimo=0, casas=2), _num(cm, "Eoed", onde, positivo=True, casas=2), _num(cm, "Es", onde, positivo=True, casas=2)
        if d["nu"] >= .5:
            raise ErroCaso(f"{onde}: ν tem de ser menor que 0,5")
        d["drenado"] = bool(cm.get("drenado", True))
        if metodo == "tomlinson":
            d["drenado"] = False
        d["phi"] = _num(cm, "phi", onde, minimo=0, opcional=not d["drenado"] or metodo != "navfac", casas=2)
        d["cu"] = _num(cm, "cu", onde, positivo=True, opcional=d["drenado"], casas=2)
        for k in ("alfa", "K", "delta"):
            d[k] = _num(cm, k, onde, minimo=0, opcional=True, casas=2)
        d["alfa_calc"] = d["alfa"] is None
        if d["alfa"] is None and d["cu"]:
            d["alfa"] = round(vertical.alfa_navfac(d["cu"], "concreto"), 2)
        d["beta_p"] = _num(cm, "beta_p", onde, minimo=0, opcional=metodo != "effective", casas=2)
        d["coesivo"] = bool(cm.get("coesivo", not d["drenado"]))
        prec = horizontal.PARAMETROS[kh]
        for k in ("beta", "k", "nh", "E"):
            falta = k in prec and not (kh == "csn" and k == "nh" and d["coesivo"])
            d[k] = _num(cm, k, onde, minimo=0, opcional=not falta, casas=2)
        d["z_topo"], z = z, 1e9 if ult else round(z + d["espessura"], 2)
        d["z_base"] = z
        out.append(d)
    nomes = [d["nome"] for d in out]
    if len(set(nomes)) != len(nomes):
        raise ErroCaso("Duas camadas têm o mesmo nome; use nomes diferentes.")
    return out


def _cargas(c):
    if not c.get("cargas"):
        raise ErroCaso("O caso não tem cargas (Load).")
    out = []
    for i, q in enumerate(c["cargas"], 1):
        d = {"nome": str(q.get("nome") or f"Carga {i}").strip(), "tipo": q.get("tipo") or "design"}
        if d["tipo"] not in ("design", "service"):
            raise ErroCaso(f"carga {i}: o tipo é projeto (Design) ou serviço (Service)")
        for k in ("N", "Mx", "My", "Hx", "Hy"):
            d[k] = _num(q, k, f"carga {i}", padrao=0.0, casas=2)
        out.append(d)
    if not any(q["tipo"] == "design" for q in out):
        raise ErroCaso("cargas: falta uma carga de projeto (Design), usada na capacidade vertical e horizontal")
    if len({q["nome"] for q in out}) != len(out):
        raise ErroCaso("Duas cargas têm o mesmo nome; use nomes diferentes.")
    return out


def normalizar(c):
    m = c.get("metodo") or "navfac"
    kh = c.get("modelo_kh") or "constant"
    if m not in vertical.METODOS or kh not in horizontal.MODELOS:
        raise ErroCaso("configuração: método desconhecido")
    g0 = c.get("geometria") or {}
    t = g0.get("secao") or "circular"
    if t not in SECOES:
        raise ErroCaso("geometria: seção desconhecida")
    g = {"secao": t, "tecnologia": g0.get("tecnologia") or "escavada"}
    if g["tecnologia"] not in TECNOLOGIAS:
        raise ErroCaso("geometria: tecnologia desconhecida")
    for k in SECOES[t][1] + ("l",):
        g[k] = _num(g0, k, "geometria", positivo=True, casas=4 if k == "t" else 2)
    g["h"], g["hz"] = _num(g0, "h", "geometria", padrao=0.0, casas=2), _num(g0, "hz", "geometria", padrao=0.0, minimo=0, casas=2)
    g["eta_g"] = _num(g0, "eta_g", "geometria", padrao=1.0, positivo=True, casas=2)
    g["c_base"] = _num(g0, "c_base", "geometria", padrao=1.0, positivo=True, casas=2)
    if t == "pipe" and 2 * g["t"] >= g["d"]:
        raise ErroCaso("geometria: a parede do tubo não cabe no diâmetro")
    if g["h"] >= g["l"]:
        raise ErroCaso("geometria: a estaca não chega ao terreno (h maior ou igual a l)")
    out = {"nome": str(c.get("nome") or "Estaca isolada"), "obra": str(c.get("obra") or ""), "autor": str(c.get("autor") or ""),
           "metodo": m, "modelo_kh": kh, "geometria": g, "camadas": _camadas(c, m, kh), "cargas": _cargas(c)}
    out["gamma_w"] = 10.0                                            # o do GEO5
    out["na"] = _num(c, "na", "água", padrao=SEM_AGUA, minimo=0, casas=2)
    out["peso_proprio"] = bool(c.get("peso_proprio"))
    v = c.get("verificacao") or "SF"
    if v not in VERIFICACOES:
        raise ErroCaso("configuração: metodologia de verificação desconhecida")
    out["verificacao"] = v
    for k in (("SFcp", "SFtp") if v == "SF" else ("gama_b", "gama_s", "gama_st")):
        out[k] = _num(c, k, "configuração", positivo=True, casas=2)
    out["kdc"] = _num(c, "kdc", "capacidade vertical", positivo=True, opcional=m != "navfac", casas=2)
    for k in ("Nq", "Nc"):
        out[k] = _num(c, k, "capacidade vertical", positivo=True, opcional=True, casas=2)
    out["Np"] = _num(c, "Np", "capacidade vertical", positivo=True, opcional=m != "effective", casas=2)
    out["slim"] = _num(c, "slim", "recalque", positivo=True, casas=1)
    out["u_adm"] = _num(c, "u_adm", "carga horizontal", positivo=True, opcional=True, casas=1)
    out["base_engastada"], out["cabeca_sem_giro"] = bool(c.get("base_engastada")), bool(c.get("cabeca_sem_giro"))
    mt = c.get("material") or {}
    out["material"] = {"gamma": _num(mt, "gamma", "material", positivo=True, casas=2), "fck": _num(mt, "fck", "material", positivo=True, casas=1),
                       "Ecm": _num(mt, "Ecm", "material", positivo=True, opcional=True), "fyk": _num(mt, "fyk", "material", positivo=True, casas=1)}
    a = c.get("armadura") or {}
    quad = t == "square"                                             # quadrada, como no GEO5: 4 barras de canto e n2 barras por lado
    lado = int(_num(a, "n_lado", "armadura (barras por lado, n2)", minimo=0)) if quad else None
    out["armadura"] = {"n": 4 + 4 * lado if quad else int(_num(a, "n", "armadura", minimo=4)), "n_lado": lado,
                       "fi_canto": _num(a, "fi_canto", "armadura (barra de canto, d1)", positivo=True, casas=1) if quad else None, "fi": _num(a, "fi", "armadura", positivo=True, casas=1),
                       "cob": _num(a, "cob", "armadura", positivo=True, casas=1), "estribo_fi": _num(a, "estribo_fi", "armadura", positivo=True, opcional=True, casas=1),
                       "estribo_s": _num(a, "estribo_s", "armadura", positivo=True, opcional=True, casas=1)}
    out["armadura"]["taxa"] = a.get("taxa") or "beam"
    if out["armadura"]["taxa"] not in concreto.TAXAS:
        raise ErroCaso("armadura: opção de taxa desconhecida")
    for k in ("gama_c", "gama_sa"):
        out[k] = _num(c, k, "concreto", positivo=True, casas=2)
    if c.get("otimizador"):
        out["otimizador"] = c["otimizador"]
    return out


def ler(caminho):
    return normalizar(json.loads(Path(caminho).read_text(encoding="utf-8")))
