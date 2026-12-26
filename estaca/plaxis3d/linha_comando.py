# -*- coding: utf-8 -*-
"""PLAXIS 3D - estacas (embedded beam): monta, calcula e salva o modelo.

    python programa_plaxis3d.py --perguntar             pergunta tudo no terminal (Enter = padrão)
    python programa_plaxis3d.py --caso caso.json        roda um caso salvo ou o JSON baixado do app, sem perguntar
    python programa_plaxis3d.py --locacao obra_plaxis3d.json [--caso base.json]
                                                       estacas do JSON do app; solo e demais dados do --caso
Opções: --so-conferir (não abre o PLAXIS), --so-montar (não calcula), --porta 10000, --senha X (ou arquivo .txt),
        --plaxis-python <site-packages do Python do PLAXIS>, --pasta <pasta de resultados>

Também roda pelo executor externo do repositório (ele entrega s_i e g_i já conectados).
Resultados: resultados/plaxis3d/<id>/  (caso.json, <id>.p3d, modelo_info.json, ultimo_modelo_estacas.json)
Depois do cálculo lê o Output (curvas, N ao longo das estacas, resumo). Para reler: programa_plaxis3d.py --resultados.
"""
import argparse
import os
from pathlib import Path

from . import api
from . import entrada as E

RAIZ = Path(__file__).resolve().parents[2]


def main(argv=None, s_i=None, g_i=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--caso")
    ap.add_argument("--locacao")
    ap.add_argument("--so-conferir", action="store_true")
    ap.add_argument("--so-montar", action="store_true")
    ap.add_argument("--porta", type=int, default=10000)
    ap.add_argument("--senha")
    ap.add_argument("--plaxis-python")
    ap.add_argument("--pasta", default=str(RAIZ / "resultados" / "plaxis3d"))
    ap.add_argument("--sim", action="store_true", help="não pede confirmação")
    a = ap.parse_args(argv)

    try:
        caso = E.ler(a.caso) if a.caso else E.padrao()
        av = []
        if a.locacao:
            caso, av = E.de_locacao(a.locacao, caso if a.caso else None)
    except (OSError, ValueError) as e:          # inclui JSON inválido, ContratoInvalido e ErroEntrada
        print("ERRO ao ler os dados: " + str(e))
        return 2
    if a.locacao:
        for x in av:
            print("(aviso) " + x)
    if not a.caso and not a.locacao:
        from .terminal import perguntar
        caso = perguntar(caso)
    try:
        der = E.derivados(caso)
    except E.ErroEntrada as e:
        print("ERRO nos dados: " + str(e))
        return 2
    print("\n" + "=" * 72 + "\nRESUMO\n" + "=" * 72)
    print(E.resumo(caso, der))
    pasta = os.path.join(a.pasta, caso["id"])
    E.salvar(caso, os.path.join(pasta, "caso.json"))
    print(f"\nCaso salvo em {os.path.join(pasta, 'caso.json')}")
    if a.so_conferir:
        return 0
    if caso.get("solo_de_exemplo"):
        print("\nPAREI AQUI: o arquivo de locação não traz o solo e eu não calculo com o solo de exemplo.\n"
              "Preencha a aba Solo do app e exporte de novo, ou use --caso com um caso que tenha as camadas.")
        return 2
    if not a.sim and not (a.caso or a.locacao):
        from .terminal import sim
        if not sim("Criar o modelo no PLAXIS 3D agora?", True):
            return 0

    try:
        if g_i is None:
            p = api.garantir_plxscripting(a.plaxis_python)
            if p:
                print(f"plxscripting encontrado em {p}")
        senha = api.ler_senha(a.senha)
        if g_i is None:
            print(f"Conectando ao PLAXIS 3D Input (localhost:{a.porta})...")
            s_i, g_i = api.conectar(a.porta, senha)
    except Exception as e:  # noqa: BLE001
        print(f"\nNão conectei ao PLAXIS 3D: {e}")
        print("Confira: Input aberto, servidor de scripts ativo na porta, senha do 3D e o caminho do plxscripting.")
        print(f"O caso ficou salvo; para rodar de novo: python programa_plaxis3d.py --caso \"{os.path.join(pasta, 'caso.json')}\"")
        return 3
    from .modelo import rodar
    info = rodar(s_i, g_i, caso, der, pasta, senha=senha, calcular=not a.so_montar)
    if not info["ok"]:
        print(f"\nFALHOU: {info.get('erro', '')}")
    for x in info.get("avisos") or []:
        print("(aviso) " + x)
    print(f"Projeto: {info['projeto']}")
    print(f"Log dos comandos: {os.path.join(pasta, 'modelo_info.json')}")
    falhas = [x for x in info["log_api"] if x.startswith("[ignorado]") or "opção" in x]
    if falhas:
        print(f"{len(falhas)} passo(s) usaram grafia alternativa ou foram ignorados (veja log_api):")
        for x in falhas[:15]:
            print("  - " + x[:200])
    # como na interface: mesmo com ruptura na fase Carga há curva até o ponto em que parou
    if not a.so_montar and info.get("fases_calc"):
        print("\nLendo os resultados no Output...")
        from .resultados import ler
        try:
            if ler(g_i, senha, info, pasta).faltas:
                return 1
        except Exception as e:  # noqa: BLE001
            print(f"\nINCOMPLETO: o PLAXIS calculou, mas a leitura dos resultados falhou: {e}")
            print(f"Para tentar de novo: python programa_plaxis3d.py --resultados --abrir --pasta \"{pasta}\"")
            return 1
    if info["ok"]:
        print("\nOK")
    return 0 if info["ok"] else 1

