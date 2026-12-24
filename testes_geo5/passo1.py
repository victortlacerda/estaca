import re
def jan():
    return [w for w in g.app.windows() if w.is_visible() and w.handle != g.main.handle and w.class_name() != "TApplication"]
def ctr(w=None, cls=None):
    for c in (w or g.main).descendants():
        try:
            if c.is_visible() and (cls is None or c.class_name() == cls) and c.class_name() not in ("TEnvPanel","TPanel","TSplitBar","TEnvTextInputEx","TEnvTextInput"):
                r=c.rectangle(); t=c.window_text() or (c.parent().window_text() if "InputControl" in c.class_name() else ""); print(c.class_name(), repr(t), (r.left,r.top,r.right,r.bottom), "" if c.is_enabled() else "OFF")
        except Exception: pass
def sub():
    return [c for c in g.main.descendants() if c.class_name().startswith("TSubForm") and c.is_visible()][0]
def ach(cls, w=None):
    return sorted([c for c in (w or sub()).descendants() if c.class_name()==cls and c.is_visible()], key=lambda c:(c.rectangle().top//8, c.rectangle().left))
def bt(txt, w=None):
    b=[c for c in (w or g.main).descendants() if c.class_name()=="TEnvButton" and c.is_visible() and re.sub("[& ]","",c.window_text())==txt.replace(" ","")]
    b[0].click(); time.sleep(1.2)
def fecha():
    for _ in range(6):
        ws=jan()
        if not ws: return
        ws.sort(key=lambda w: w.class_name()!="TMsgBox"); w=ws[0]
        print("fecha", w.class_name(), w.window_text(), [c.window_text() for c in w.descendants() if c.window_text()][:8] if w.class_name()=="TMsgBox" else "")
        for n in (("OK","No") if w.class_name()=="TMsgBox" else ("Cancel","Close","OK")):
            try: bt(n, w); break
            except IndexError: pass
        time.sleep(.5)
def cam(w=None): return [c for c in ach("TEnvTextInputControl", w) if c.is_enabled()]
def val(c): return c.parent().window_text()
def dig(c, v):
    c.click(); time.sleep(.15); c.type_keys("{HOME}+{END}{DEL}^a{BACKSPACE}"+str(v).replace(".",",")+"{TAB}", set_foreground=True); time.sleep(.3)
def lis(d, k):
    d.set_focus(); time.sleep(.2)
    for t in ["{HOME}"]+["{DOWN}"]*k: d.type_keys(t, set_foreground=False); time.sleep(.3)
    time.sleep(.4)
def dlg(i):
    item("%i", 5); gr=ach("TEnvSelectionGrid")[0]
    gr.double_click_input(coords=(120, 10+19*i)); time.sleep(1.2)
    return [w for w in jan() if w.class_name()=="TG5SoilDlgSoil"][0]
def tenta(nome, f):
    try: f()
    except Exception as e: print("!!", nome, repr(e)); dump("erro_"+nome)
def esq(cls, w):
    m=(w.rectangle().left+w.rectangle().right)//2
    return [c for c in ach(cls, w) if c.rectangle().right < m+20]
# solo 1 coesivo (nao drenado); solo 2 nao coesivo
def s1():
    w=dlg(1); ds=esq("TEnvDropDown", w); print(len(ds)); lis(ds[0],1); dump("sc1"); print([val(c) for c in esq("TEnvTextInputControl", w)])
    cs=esq("TEnvTextInputControl", w); print(len(cs)); ctr(w, "TEnvDropDown")
    for c, v in zip(cs[2:], (0.35, 50)): dig(c, v)
    ds=esq("TEnvDropDown", w); lis(ds[1],1); dump("sc2"); lis(ds[1],0)
    cs=esq("TEnvTextInputControl", w); print([val(c) for c in cs])
tenta("s1", s1)
