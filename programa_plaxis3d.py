"""Estacas no PLAXIS 3D: locação, solo, cálculo e resultados.

    python programa_plaxis3d.py                          interface no navegador (recomendado)
    python programa_plaxis3d.py --caso x.json            roda um caso salvo ou o JSON baixado da interface
    python programa_plaxis3d.py --caso x.json --so-conferir     só o resumo e os avisos, sem abrir o PLAXIS
    python programa_plaxis3d.py --perguntar              pergunta os dados no terminal
    python programa_plaxis3d.py --resultados             lê o Output do caso mais recente

Mais opções: --caso x.json --help e --resultados --help.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def saida_utf8():
    """Com a saída redirecionada, o Windows usa cp1252, que não tem γ nem φ, e o print pararia o programa."""
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure") and not s.isatty():
            s.reconfigure(encoding="utf-8", errors="replace")


def main(argv=None):
    saida_utf8()
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--resultados" in argv:
        from estaca.plaxis3d import resultados
        argv.remove("--resultados")
        return resultados.main(argv)
    if any(a.split("=")[0] in ("--caso", "--locacao", "--perguntar") for a in argv):
        from estaca.plaxis3d import linha_comando
        return linha_comando.main([a for a in argv if a != "--perguntar"])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--porta", type=int, default=8770)
    ap.add_argument("--sem-navegador", action="store_true")
    ap.add_argument("--plaxis-python", help="pasta site-packages do Python do PLAXIS, se não for achada sozinha")
    a = ap.parse_args(argv)
    from estaca.plaxis3d import servidor
    servidor.servir(a.porta, abrir=not a.sem_navegador, plaxis_python=a.plaxis_python)
    return 0


if __name__ == "__main__":
    sys.exit(main())
