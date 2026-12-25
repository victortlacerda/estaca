"""Mapeia os quadros do GEO5 Pile: foto e lista de controles de cada item dos menus Input e Analysis."""
import sys, time, traceback
from contextlib import contextmanager
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import win32gui
from estaca.geo5 import driver as G, trava
from estaca.geo5.foto import foto
from estaca.geo5.perfil_xml import gerar_xml
S = Path(__file__).parent / "saida"; S.mkdir(exist_ok=True)

def dump(g, nome):
    g._restaurar()
    foto(g.main.handle, S / f"{nome}.png")
    with open(S / f"{nome}.txt", "w", encoding="utf-8") as f:
        for w in g.app.windows():
            if not w.is_visible() or w.class_name() == "TApplication": continue
            f.write(f"## {w.class_name()} | {w.window_text()} | {w.rectangle()}\n")
            if w.handle != g.main.handle: foto(w.handle, S / f"{nome}_{w.class_name()}.png")
            for c in w.descendants():
                try:
                    if c.is_visible(): f.write(f"{c.class_name()} | {c.window_text()!r} | {c.rectangle()} | en={c.is_enabled()}\n")
                except Exception: pass

def menu(g, tecla, nome):
    g._menu([tecla], g._popup_aberto); time.sleep(0.5)
    hs = []
    win32gui.EnumWindows(lambda h, _: hs.append(h) if win32gui.GetClassName(h) == "#32768" and win32gui.IsWindowVisible(h) else None, None)
    for i, h in enumerate(hs): foto(h, S / f"menu_{nome}_{i}.png")
    g.main.type_keys("{ESC}{ESC}", set_foreground=True); time.sleep(0.5)

def item(g, tecla, k):
    g._menu([tecla], g._popup_aberto)
    g.main.type_keys("{DOWN}" * k + "{ENTER}", set_foreground=True); time.sleep(1.2)

def solo(nome, esp, g_, gs, phi, c, E=30.0, nu=0.3):
    return dict(nome=nome, espessura=esp, gamma=g_, gamma_sat=gs, phi=phi, c=c, delta=0.0, nu=nu, Eoed=E*1000*(1-nu)/((1+nu)*(1-2*nu)))
CASO = dict(camadas=[solo("Argila siltosa", 4.0, 18, 19, 24, 10, 10, 0.35), solo("Areia media", 0.0, 19, 20, 33, 0, 40)], q=0.0, h1=3.0, h2=1e3)

@contextmanager
def pile(caso=CASO, xml=None):
    with trava.usar(espera=20000):
        if caso:
            xml = xml or gerar_xml(caso, 20.0, S / "perfil.xml")
            for k in range(3):
                sc = G.Geo5("sheeting_check")
                try: sc.abrir(); sc.importar_xml(xml); sc.copiar_dados(); break
                except Exception:
                    traceback.print_exc()
                    if k == 2: raise
                finally: sc.fechar()
        g = G.Geo5("pile")
        try:
            g.abrir()
            if caso: g.colar_dados_novo()
            yield g
        except Exception:
            traceback.print_exc()
            try: dump(g, "erro")
            except Exception: pass
        finally: g.fechar()

if __name__ == "__main__":
    with pile() as g:
        dump(g, "colado")
        for t, n in (("%i", "input"), ("%a", "analysis"), ("%e", "edit"), ("%f", "file")): menu(g, t, n)
        for t, n, N in (("%i", "I", 19), ("%a", "A", 4)):
            for k in range(1, N + 1):
                try:
                    item(g, t, k); dump(g, f"{n}{k:02d}")
                    for w in g.app.windows():
                        if w.is_visible() and w.handle != g.main.handle and w.class_name() not in ("TApplication",): 
                            print("janela", n, k, w.class_name(), w.window_text()); g._responder(w, ("Cancel", "No", "OK"))
                except Exception as e: print(n, k, repr(e))
