"""Busca de estacas: varre as medidas da seção e o comprimento nas faixas que o usuário informou (sem faixa, a medida fica fixa) e
devolve as que passam em tudo, da de menor volume de concreto para a de maior."""
from __future__ import annotations

import itertools
import math

from . import calculo
from .caso import SECOES, ErroCaso, _num, normalizar

MAX_COMB = 3000


def faixa(o, k):
    a, b, p = (_num(o, f"{k}_{x}", f"otimizador, {k}", minimo=0.0) for x in ("min", "max", "passo"))
    if b < a or (b > a and p <= 0):
        raise ErroCaso(f"otimizador: a faixa de {k} precisa de mínimo ≤ máximo e passo maior que zero")
    n = 0 if b == a else int((b - a) / p + 1e-6)
    return [round(a + i * p, 2) for i in range(n + 1)]


def buscar(c, quantas=6, log=lambda *_: None):
    o = c.get("otimizador") or {}
    campos = [k for k in SECOES[c["geometria"]["secao"]][1] + ("l",) if any(o.get(f"{k}_{x}") not in (None, "") for x in ("min", "max", "passo"))]
    if not campos:
        raise ErroCaso("otimizador: informe a faixa (mínimo, máximo e passo) de pelo menos uma medida da estaca")
    fx = {k: faixa(o, k) for k in campos}
    n = math.prod(len(v) for v in fx.values())
    if n > MAX_COMB:
        raise ErroCaso(f"otimizador: {n} combinações; aumente os passos (limite {MAX_COMB})")
    bons, reprovas, invalidas = [], {}, 0
    for vals in itertools.product(*fx.values()):
        try:
            d = normalizar({**c, "geometria": {**c["geometria"], **dict(zip(campos, vals))}, "otimizador": None})
            r = calculo.calcular(d)
        except (ErroCaso, ArithmeticError, ValueError):
            invalidas += 1
            continue
        if not r["ok"]:
            for v, ok in r["verificacoes"].items():
                reprovas[v] = reprovas.get(v, 0) + (not ok)
            continue
        h = r["horizontal"]["cargas"]
        bons.append({"geometria": d["geometria"], "volume": r["secao"]["A"] * d["geometria"]["l"], "FS": min(q["FS"] for q in r["ver_vertical"]),
                     "s": max((q["s"] for q in r["recalque"]["cargas"]), default=None), "u": max(q["u"] for q in h),
                     "uso": max(max(q["uso_flexao"], q["cortante"]["uso"]) for q in h if "ok" in q)})
    bons.sort(key=lambda t: t["volume"])
    log(f"{n} estacas calculadas, {len(bons)} passam em todas as verificações")
    return {"campos": campos, "combinacoes": n, "invalidas": invalidas, "passam": len(bons), "reprovas": reprovas, "alternativas": bons[:quantas]}
