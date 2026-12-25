def espera(cls=None):
    for _ in range(100):
        x=[w for w in jan() if cls is None or w.class_name()==cls]
        if x: time.sleep(.5); return x[0]
        time.sleep(.3)
    raise RuntimeError("sem janela")
def Q(t, k, nome):
    fecha(); item(t, k)
    for _ in range(60):
        try:
            if sub().window_text().strip()==nome: time.sleep(.5); return sub()
        except Exception: pass
        time.sleep(.3)
    print("abertos", [c.window_text() for c in g.main.descendants() if c.class_name().startswith("TSubForm") and c.is_visible()]); raise RuntimeError("quadro "+nome)
def dlg(i):
    Q("%i", 5, "Soils"); gr=ach("TEnvSelectionGrid")[0]
    gr.click_input(coords=(120, 10+19*i)); time.sleep(.7); gr.double_click_input(coords=(120, 10+19*i)); return espera("TG5SoilDlgSoil")
def mat():
    s=Q("%i", 9, "Material"); print([(c.window_text(), c.rectangle().left, c.rectangle().top) for c in s.descendants() if c.class_name()=="TEnvButton"])
    b=[c for c in s.descendants() if c.class_name()=="TEnvButton" and "User" in c.window_text()]; b[0].click(); w=espera(); dump("mat"); ctr(w); fecha()
tenta("mat", mat)
def gwt():
    s=Q("%i", 10, "GWT + subsoil"); ck=[c for c in s.descendants() if c.class_name()=="TEnvCheckBox"]
    for c in ck: c.click(); time.sleep(.8)
    dump("gwt"); print([(val(c), c.rectangle().left, c.rectangle().top) for c in ach("TEnvTextInputControl")])
    for c in ck: c.click(); time.sleep(.5)
tenta("gwt", gwt)
def sec():
    Q("%i", 8, "Geometry"); ds=ach("TEnvDropDown"); print([(c.rectangle().left, c.rectangle().top) for c in ds])
    for k in range(5): lis(ach("TEnvDropDown")[0], k); dump(f"sec{k}")
    lis(ach("TEnvDropDown")[0], 0)
tenta("sec", sec)
def cat():
    s=Q("%i", 9, "Material"); b=[c for c in s.descendants() if c.class_name()=="TEnvButton" and c.window_text().replace("&","")=="Catalog"]
    b.sort(key=lambda c:c.rectangle().left); print(len(b))
    b[0].click(); w=espera(); dump("cat"); ctr(w); fecha()
tenta("cat", cat)
def und():
    fecha(); item("%i", 2); time.sleep(1.5); ds=[c for c in ach("TEnvDropDown", g.main)]; print([(c.rectangle().left,c.rectangle().top) for c in ds])
    lis(ds[1], 1); dump("und"); w=dlg(1); dump("unds"); ctr(w,"TEnvTextInputControl"); fecha()
    g.main.type_keys("^s") if False else None
tenta("und", und)
def coes():
    item("%i", 2); time.sleep(1.5); lis(ach("TEnvDropDown", g.main)[1], 0)
    w=dlg(1); lis(esq("TEnvDropDown", w)[0], 0); dump("coes"); ctr(w,"TEnvTextInputControl"); ctr(w,"TEnvDropDown"); fecha()
tenta("coes", coes)
