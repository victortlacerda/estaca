# -*- coding: utf-8 -*-
"""PLAXIS 3D - estacas: lê o Output do projeto calculado (aberto no Input) e grava CSV e gráficos.

    python programa_plaxis3d.py --resultados                                    caso mais recente
    python programa_plaxis3d.py --resultados --pasta resultados\\plaxis3d\\<id>
Opções: --porta 10000, --senha X, --plaxis-python <site-packages>, --abrir (abre o .p3d do caso no Input antes)

Saídas na pasta do caso: estacas_curva.csv/.png (carga × recalque), estacas_N.csv/.png (N ao longo das estacas),
estacas_resumo.csv (N no topo e na ponta, atrito mobilizado, comparação com R_lateral + R_ponta) e extracao_log.json.
"""
import argparse
import glob
import json
import os
from pathlib import Path

from . import api
from .extrair import Extrator

RAIZ = Path(__file__).resolve().parents[2]


def ler(g_i, senha, info, pasta):
    """Lê o Output do caso aberto no Input e grava os arquivos em `pasta`. Confira ex.faltas: se houver, é incompleto."""
    ex = Extrator(g_i, senha, info)
    arqs = ex.extrair(pasta)
    for k, v in arqs.items():
        print(f"  {k}: {v}")
    ruins = [x for x in ex.log if x.startswith("[ignorado]")]
    if ruins:
        print(f"{len(ruins)} leitura(s) falharam (veja extracao_log.json):")
        for x in ruins[:10]:
            print("  - " + x[:200])
    falta = ex.aviso_incompleto()
    if falta:
        print(f"\nINCOMPLETO: {falta}.")
        print(f"Para ler de novo sem recalcular: python programa_plaxis3d.py --resultados --abrir --pasta \"{pasta}\"")
    return ex


def main(argv=None, s_i=None, g_i=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pasta")
    ap.add_argument("--porta", type=int, default=10000)
    ap.add_argument("--senha")
    ap.add_argument("--plaxis-python")
    ap.add_argument("--abrir", action="store_true")
    a = ap.parse_args(argv)
    pasta = a.pasta
    if not pasta:
        cands = sorted(glob.glob(str(RAIZ / "resultados" / "plaxis3d" / "*" / "ultimo_modelo_estacas.json")), key=os.path.getmtime)
        if not cands:
            print("Nenhum caso em resultados/plaxis3d/. Rode um caso antes.")
            return 2
        pasta = os.path.dirname(cands[-1])
    with open(os.path.join(pasta, "ultimo_modelo_estacas.json"), encoding="utf-8") as fh:
        info = json.load(fh)
    print(f"Caso: {info['id']}  ({pasta})")
    try:
        if g_i is None:
            api.garantir_plxscripting(a.plaxis_python)
        senha = api.ler_senha(a.senha)
        if g_i is None:
            s_i, g_i = api.conectar(a.porta, senha)
    except Exception as e:  # noqa: BLE001
        print(f"Não conectei ao PLAXIS 3D: {e}")
        return 3
    if a.abrir:
        api.tentar([], "abrir projeto", lambda: s_i.open(info["projeto"]))
    try:
        return 1 if ler(g_i, senha, info, pasta).faltas else 0
    except Exception as e:  # noqa: BLE001
        print(f"\nINCOMPLETO: a leitura dos resultados falhou: {e}")
        return 1

