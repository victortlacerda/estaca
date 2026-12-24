"""Sessão do Pile comandada por arquivos: saida/cmd_NN.py são executados na ordem; a saída vai para saida/cmd_NN.out.
Fecha sozinha depois de OCIOSO segundos sem comando, para devolver o GEO5 à fila. Comando FIM encerra."""
import contextlib, io, sys, time, traceback
from pathlib import Path
import explorar as X
from estaca.geo5 import driver as G
OCIOSO = 240
S = X.S
for f in S.glob("cmd_*"): f.rename(S / ("velho_" + str(int(time.time())) + "_" + f.name))
import shutil
for k in range(1, 6): shutil.copy(Path(__file__).parent / f"passo{k}.py", S / f"cmd_{k:02d}.py")
with X.pile() as g:
    (S / "PRONTO").write_text("ok")
    amb = {"g": g, "X": X, "G": G, "time": time, "S": S, "dump": lambda n: X.dump(g, n), "item": lambda t, k: X.item(g, t, k)}
    n, t0 = 1, time.time()
    while time.time() - t0 < OCIOSO:
        f = S / f"cmd_{n:02d}.py"
        if not f.exists():
            time.sleep(0.5); continue
        time.sleep(0.2); src = f.read_text(encoding="utf-8")
        if src.strip() == "FIM": break
        b = io.StringIO()
        with contextlib.redirect_stdout(b):
            try: exec(src, amb)
            except Exception: traceback.print_exc(file=b)
        (S / f"cmd_{n:02d}.out").write_text(b.getvalue(), encoding="utf-8"); n += 1; t0 = time.time()
(S / "PRONTO").unlink(missing_ok=True)
