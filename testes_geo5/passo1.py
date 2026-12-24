def jan():
    return [w for w in g.app.windows() if w.is_visible() and w.handle != g.main.handle and w.class_name() != "TApplication"]
def ctr(w=None, cls=None):
    for c in (w or g.main).descendants():
        try:
            if c.is_visible() and (cls is None or c.class_name() == cls) and c.class_name() not in ("TEnvPanel","TPanel","TSplitBar"):
                r=c.rectangle(); print(c.class_name(), repr(c.window_text()), (r.left,r.top,r.right,r.bottom), "" if c.is_enabled() else "OFF")
        except Exception: pass
def sub():
    return [c for c in g.main.descendants() if c.class_name().startswith("TSubForm") and c.is_visible()][0]
def ach(cls, w=None): return [c for c in (w or sub()).descendants() if c.class_name()==cls and c.is_visible()]
item("%i", 5)
gr=ach("TEnvSelectionGrid")[0]
gr.click_input(coords=(120,29)); time.sleep(.6); dump("s1")
gr.double_click_input(coords=(120,29)); time.sleep(1.5); print([(w.class_name(), w.window_text()) for w in jan()]); dump("s2")
for w in jan(): ctr(w)
def fecha():
    for w in jan():
        try: g._responder(w, ("Cancel","No","OK","Close"))
        except Exception as e: print("fecha", e)
def bt(txt, w=None):
    b=[c for c in (w or g.main).descendants() if c.class_name()=="TEnvButton" and c.is_visible() and c.window_text().replace("&","").strip()==txt]
    b[0].click(); time.sleep(1.2)
def dig(c, v):
    c.click(); time.sleep(.15); c.type_keys("{HOME}+{END}{DEL}^a{BACKSPACE}"+str(v).replace(".",",")+"{TAB}", set_foreground=True); time.sleep(.3)
def cam(w=None): return sorted(ach("TEnvTextInputControl", w), key=lambda c:(c.rectangle().top//8, c.rectangle().left))
fecha()
