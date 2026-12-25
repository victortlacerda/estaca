fecha()
def espera(cls=None):
    for _ in range(100):
        x=[w for w in jan() if cls is None or w.class_name()==cls]
        if x: time.sleep(.5); return x[0]
        time.sleep(.3)
    raise RuntimeError("sem janela")
def rest():
    item("%i", 9); time.sleep(1); print([(c.window_text(), c.rectangle().left, c.rectangle().top) for c in sub().descendants() if c.class_name()=="TEnvButton"])
    b=[c for c in sub().descendants() if c.class_name()=="TEnvButton" and "User" in c.window_text()]; b[0].click(); w=espera(); dump("mat"); ctr(w); fecha()
    item("%i", 10); time.sleep(1); ck=[c for c in sub().descendants() if c.class_name()=="TEnvCheckBox"]
    for c in ck: c.click(); time.sleep(.8)
    dump("gwt"); print([(val(c), c.rectangle().left, c.rectangle().top) for c in ach("TEnvTextInputControl")])
    for c in ck: c.click(); time.sleep(.5)
    item("%i", 8); time.sleep(1); ds=ach("TEnvDropDown"); print([(c.rectangle().left, c.rectangle().top) for c in ds])
    for k in range(6): lis(ach("TEnvDropDown")[0], k); dump(f"sec{k}")
    lis(ach("TEnvDropDown")[0], 0)
tenta("rest", rest)
def khs():
    for k in range(1,5):
        item("%i", 4); time.sleep(.8); lis(ach("TEnvDropDown")[0], k); dump(f"kh{k}"); w=dlg(2); dump(f"kh{k}s"); fecha()
    item("%i", 4); lis(ach("TEnvDropDown")[0], 0)
tenta("khs", khs)
