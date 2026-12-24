"""Fluxo completo: cálculo manual, otimizador, GEO5 e memória."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

from . import calculo, caso as C, conferir, croquis, memoria, otimizador

RAIZ = Path(__file__).resolve().parent.parent
RESULTADOS = RAIZ / "resultados"


def _pasta(nome):
    limpo = re.sub(r"[^\w\-]+", "_", nome, flags=re.UNICODE).strip("_")[:60] or "estaca"
    d = RESULTADOS / f"{time.strftime('%Y%m%d_%H%M%S')}_{limpo}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def executar(entrada, geo5=True, otimizar=False, formatos=("pdf", "docx"), pasta_exe=None, log=print):
    """entrada: caminho de JSON ou dicionário do caso."""
    if isinstance(entrada, (str, Path)):
        entrada = json.loads(Path(entrada).read_text(encoding="utf-8"))
    c, otim = C.normalizar(entrada), None
    dest = _pasta(c["nome"])
    if otimizar:
        log("Otimizador: calculando as estacas")
        otim = otimizador.buscar(c, log=log)
        if not otim["alternativas"]:
            raise C.ErroCaso("otimizador: nenhuma estaca das faixas passa em todas as verificações. Reprovas: "
                             + ", ".join(f"{k} {n}" for k, n in sorted(otim["reprovas"].items(), key=lambda t: -t[1]) if n))
        c = C.normalizar({**entrada, "geometria": otim["alternativas"][0]["geometria"]})
        log("Estaca adotada: " + ", ".join(f"{k} = {c['geometria'][k]:g} m" for k in otim["campos"]))
    (dest / "caso.json").write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")
    log("Cálculo manual")
    r = calculo.calcular(c)
    geo = comp = None
    if geo5:
        from .geo5 import pile
        geo = pile.rodar(c, dest / "geo5", pasta_exe=pasta_exe, log=log)
        comp = conferir.comparar(c, r, geo)
        log("GEO5: confere" if comp["confere"] else "GEO5: diferença em " + "; ".join(comp["fora"]))
    log("Figuras e memória")
    figs = croquis.tudo(c, r, dest)
    arqs = memoria.gerar(c, r, figs, dest, geo, comp, otim, formatos, log)
    res = {"ok": r["ok"], "verificacoes": r["verificacoes"], "comparacao": comp, "otimizador": otim, "arquivos": arqs, "pasta": str(dest)}
    (dest / "resultado.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    log(f"Pronto: {arqs.get('pdf') or arqs['html']}")
    return res
