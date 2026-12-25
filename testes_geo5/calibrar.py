"""Sessão do Pile com o exemplo do app: testa o preenchimento (pile.py) e lê os fatores de Poulos do GEO5 em vários casos.
Comandos extras: saida/cmd_NN.py (ver repl.py). uso: python testes_geo5/calibrar.py"""
import contextlib, io, json, sys, time, traceback
from pathlib import Path
import explorar as X
from estaca import caso as C
from estaca.geo5 import driver as G, pile as P
S, AQUI = X.S, Path(__file__).parent
OCIOSO = 200
for f in S.glob("cmd_*"): f.unlink()
c = C.ler(AQUI.parent / "exemplos" / "exemplo_escavada_12m.json")
import shutil
for k, f in enumerate(sys.argv[1:], 1): shutil.copy(AQUI / f, S / f"cmd_{k:02d}.py")
(S / "PRONTO").unlink(missing_ok=True)
with X.pile(xml=P.perfil(c, S / "perfil.xml")) as g:
    (S / "PRONTO").write_text("ok")
    amb = {"g": g, "X": X, "G": G, "P": P, "C": C, "c": c, "S": S, "time": time, "json": json, "t": P.Tela(g), "dump": lambda n: X.dump(g, n)}
    n, t0 = 1, time.time()
    while time.time() - t0 < OCIOSO:
        f = S / f"cmd_{n:02d}.py"
        if not f.exists():
            time.sleep(0.4); continue
        time.sleep(0.2); src = f.read_text(encoding="utf-8")
        if src.strip() == "FIM": break
        b = open(S / f"cmd_{n:02d}.log", "w", encoding="utf-8", buffering=1)
        with contextlib.redirect_stdout(b):
            try: exec(src, amb)
            except Exception:
                traceback.print_exc(file=b)
                try: X.dump(g, f"erro_{n:02d}")
                except Exception: pass
        b.close(); (S / f"cmd_{n:02d}.log").rename(S / f"cmd_{n:02d}.out"); n += 1; t0 = time.time()
(S / "PRONTO").unlink(missing_ok=True)
