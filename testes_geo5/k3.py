fecha(); print("--- telas que faltam")
import traceback, sys
def tenta(nome, f):
    try: f(); print("ok", nome)
    except Exception as e: print("!!", nome, repr(e)); dump("erro_" + nome); fecha()
def kh():
    for k in (1, 2, 3, 4):
        t.quadro("Modulus Kh"); t.lista(t.listas()[0], k); dump(f"kh{k}")
        t.quadro("Soils"); gr = t.ctrl("TEnvSelectionGrid")[0]; gr.click_input(coords=(120, 48)); time.sleep(.5); gr.double_click_input(coords=(120, 48)); w = t.espera("TG5SoilDlgSoil"); time.sleep(.6); dump(f"kh{k}s")
        q = P._parte(t, w, "TG5SoilFramePilesSRM"); print(k, len(t.campos(q)), len(t.listas(q)), [P.mostrado(x) for x in t.campos(q)])
        if t.listas(q): t.lista(t.listas(q)[0], 0); dump(f"kh{k}s0"); print("  0:", len(t.campos(q))); t.lista(t.listas(q)[0], 1); print("  1:", len(t.campos(q)))
        fecha()
    t.quadro("Modulus Kh"); t.lista(t.listas()[0], 0)
tenta("kh", kh)
def sec():
    t.quadro("Geometry")
    for k in range(4, 9): t.lista(t.listas()[0], k); dump(f"sec{k}"); print(k, len(t.campos()))
    t.lista(t.listas()[0], 0)
tenta("sec", sec)
def taxa():
    t.quadro("Horizontal cap.")
    for k in range(3): t.lista(t.listas()[-1], k); dump(f"taxa{k}")
    t.marcar("Shear reinforcement", True); dump("estribo"); print([(P.mostrado(x), x.rectangle().left, x.rectangle().top) for x in t.campos()])
    print([P._txt(x) for x in t.ctrl("TEnvCheckBox", ativos=False)])
    t.lista(t.listas()[0], 1); time.sleep(1); dump("caso1")
tenta("taxa", taxa)
def lsd():
    t.quadro("Settings"); t.botao("Edit", g.main).click(); w = t.espera("TGeoDlgCalculationParams"); time.sleep(3)
    t.lista(t.listas(w)[0], 1); time.sleep(1); dump("lsd"); print([(P.mostrado(x), x.rectangle().left, x.rectangle().top) for x in t.campos(w)]); fecha()
tenta("lsd", lsd)
def eff():
    t.quadro("Settings"); t.botao("Edit", g.main).click(); w = t.espera("TGeoDlgCalculationParams"); time.sleep(3)
    t.lista(t.listas(w)[1], 1); t.botao("OK", w).click(); t.sumiu("TGeoDlgCalculationParams")
    t.quadro("Soils")
    for i, b in ((1, .3), (2, .45)):
        gr = t.ctrl("TEnvSelectionGrid")[0]; gr.click_input(coords=(120, 10 + 19 * i)); time.sleep(.5); gr.double_click_input(coords=(120, 10 + 19 * i)); w = t.espera("TG5SoilDlgSoil"); time.sleep(.6); dump(f"eff{i}")
        q = P._parte(t, w, "TG5SoilFramePiles", ("TG5SoilFramePilesSRM",)); print(q.class_name(), len(t.campos(q)), len(t.listas(q)))
        t.digitar(t.campos(q)[0], b); t.botao("OK", w).click(); t.sumiu("TG5SoilDlgSoil")
    t.quadro("Vertical cap."); dump("effv"); print([(P.mostrado(x), x.rectangle().left, x.rectangle().top) for x in t.campos()])
tenta("eff", eff)
