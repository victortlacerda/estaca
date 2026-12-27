# -*- coding: utf-8 -*-
"""O Output que cai no meio da leitura: abre de novo uma vez e, se cair outra vez, o resultado sai como INCOMPLETO.
plxscripting e quedas são FALSOS; não testa o PLAXIS."""
import contextlib
import io
import json
import sys
import tempfile
import threading
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ), str(RAIZ / "testes_plaxis3d" / "fakes")]
import plxscripting.easy as F  # noqa: E402
from estaca.plaxis3d import api, entrada as E, linha_comando as P, resultados as R, servidor as S  # noqa: E402

api.donos_da_porta = lambda p: ["C:\\Plaxis3DInput.exe" if p == 10000 else "C:\\Plaxis3DOutput.exe"]
falhas = []
ARQ = str(RAIZ / "exemplos" / "plaxis3d" / "grupo_2x2_bloco.json")
ID = E.ler(ARQ)["id"]


def checar(cond, msg):
    print(("ok    " if cond else "FALHA ") + msg)
    if not cond:
        falhas.append(msg)


class RedeCaiu(OSError):
    """Como requests.exceptions.ConnectionError: não é a ConnectionError do Python, só tem o mesmo nome."""


RedeCaiu.__name__ = "ConnectionError"
CAI = {"em": None, "n": 0, "volta": True, "chamadas": 0, "aberturas": 0}


def talvez_caia(f, tipo):
    def g(self, *a):
        CAI["chamadas"] += 1
        if CAI["em"] == tipo:
            CAI["n"] -= 1
            if CAI["n"] < 0:
                raise RedeCaiu("Max retries exceeded: WinError 10061")
        return f(self, *a)
    return g


def ver(self, fase, _ver=F.Input.view):
    CAI["aberturas"] += 1
    if CAI["aberturas"] > 1 and CAI["volta"]:
        CAI["em"] = None
    porta = _ver(self, fase)
    return 0 if CAI["aberturas"] > 1 and CAI["volta"] is None else porta      # None: o Output não reabre


marcar = F.Output.addcurvepoint
F.Output.getcurveresults = talvez_caia(F.Output.getcurveresults, "curva")
F.Output.getresults = talvez_caia(F.Output.getresults, "forca")
F.Input.view = ver


def preparar(em, n, volta, reler=False):
    CAI.update(em=em, n=n, volta=volta, chamadas=0, aberturas=0)
    F.LOG.clear()
    if not reler:               # ao reler, os pontos de curva marcados na montagem continuam no projeto
        F.SAIDA = None
    der = E.derivados(E.ler(ARQ))
    F.GEOM[:] = [(e["x"], e["y"], e["z_topo"], e["z_ponta"]) for e in der["estacas"]]
    return der


def linha(em=None, n=0, volta=True, reler=False):
    """Roda --caso (ou --resultados, na mesma pasta) e devolve (código de saída, texto)."""
    preparar(em, n, volta, reler)
    with contextlib.redirect_stdout(io.StringIO()) as s:
        if reler:
            cod = R.main(["--pasta", str(Path(PASTA) / ID), "--senha", "x"])
        else:
            cod = P.main(["--caso", ARQ, "--senha", "x", "--pasta", PASTA, "--sim"])
    return cod, s.getvalue()


def app(em=None, n=0, volta=True):
    """O mesmo pela interface: devolve o resultado.json."""
    der = preparar(em, n, volta)
    t = object.__new__(S.Trabalho)
    t.plaxis_python, t.dizer, t.lock = None, lambda x: None, threading.Lock()
    t._rodar(E.ler(ARQ), der, [], 10000, "x", True)
    return json.loads((S.RESULTADOS / ID / "resultado.json").read_text(encoding="utf-8"))


with tempfile.TemporaryDirectory() as PASTA:
    S.RESULTADOS = Path(PASTA) / "app"
    cod, txt = linha()
    certo = (Path(PASTA) / ID / "estacas_resumo.csv").read_text(encoding="utf-8-sig")
    checar(cod == 0 and txt.rstrip().endswith("OK") and "INCOMPLETO" not in txt, "sem queda: OK")
    cod, txt = linha("curva", 5, True)
    checar(cod == 0 and CAI["aberturas"] == 2 and txt.rstrip().endswith("OK")
           and (Path(PASTA) / ID / "estacas_resumo.csv").read_text(encoding="utf-8-sig") == certo, "cai uma vez na curva: abre de novo e lê tudo")
    cod, txt = linha("curva", 5, False)
    checar(cod == 1 and "INCOMPLETO" in txt and "a curva carga" in txt and "parou de responder" in txt and "\nOK" not in txt
           and CAI["chamadas"] < 10, f"cai de vez na curva: INCOMPLETO, saída 1, e para logo ({CAI['chamadas']} leituras)")
    cod, txt = linha("curva", 5, None)
    checar(cod == 1 and "INCOMPLETO" in txt and "devolveu a porta 0" in (Path(PASTA) / ID / "extracao_log.json").read_text(encoding="utf-8"),
           "Output que não reabre (porta 0): INCOMPLETO, com a causa no log")
    cod, txt = linha("forca", 2, False)
    checar(cod == 1 and "a força normal nas estacas" in txt and "a curva carga" not in txt.split("INCOMPLETO")[1], "cai depois da curva: acusa só a força normal")
    cod, txt = linha("forca", 2, False, reler=True)
    checar(cod == 1 and "INCOMPLETO" in txt, "--resultados com queda: INCOMPLETO, saída 1")
    cod, txt = linha(reler=True)
    checar(cod == 0 and "INCOMPLETO" not in txt, "--resultados de novo, sem queda: completa")

    r = app()
    checar(r["ok"] and not r["incompleto"] and r["erro"] is None, "interface sem queda: ok")
    r = app("curva", 5, False)
    checar(not r["ok"] and r["incompleto"] and "a curva carga" in r["erro"] and r["projeto"], "interface com queda na curva: incompleto")
    r = app("forca", 2, False)
    checar(not r["ok"] and r["incompleto"] and "força normal" in r["erro"] and r["curva"], "interface com queda na força normal: incompleto, com a curva lida")

    # leitura cortada sem queda: um ponto recusado (não é conexão) no fim da curva de uma estaca
    ler0 = F.Output.getcurveresults
    F.Output.getcurveresults = lambda self, no, passo, tipo: (_ for _ in ()).throw(RuntimeError("recusado")) \
        if no is self.Nodes[1] and float(passo.Reached.SumMstage) > .5 else ler0(self, no, passo, tipo)
    r = app()
    checar(r["incompleto"] and "E5 (até 50 % da carga)" in r["erro"], "curva cortada em um ponto: diz qual e até onde")
    F.Output.getcurveresults = ler0

    # cálculo que para antes (ruptura) com leitura completa não é "incompleto"
    fase0 = F.Phase.__init__
    F.Phase.__init__ = lambda self, nome: (fase0(self, nome), self._p.__setitem__("LogInfo", F.Valor(101)))[0]
    r = app()
    checar(not r["ok"] and not r["incompleto"] and "LogInfo" in r["erro"], "ruptura do solo: falha do cálculo, não da leitura")
    F.Phase.__init__ = fase0

    # a janela de pontos de curva fecha durante a montagem: calcula, mas não dá OK
    F.Output.addcurvepoint = lambda self, *a: (_ for _ in ()).throw(RedeCaiu("fechou"))
    cod, txt = linha()
    checar(cod == 1 and "INCOMPLETO" in txt and "janela de pontos" in txt, "janela de pontos de curva fechou: calcula e sai como INCOMPLETO")
    F.Output.addcurvepoint = marcar

    # o Input cai no cálculo: não há o que ler
    calc0 = F.Input.calculate
    F.Input.calculate = lambda self: (_ for _ in ()).throw(RedeCaiu("fechou"))
    cod, txt = linha()
    checar(cod == 1 and "\nOK" not in txt, "Input cai no cálculo: não dá OK")
    F.Input.calculate = calc0

print(f"\n{len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
