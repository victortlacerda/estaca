fecha()
def carga():
    item("%i", 7); b=[c for c in sub().descendants() if c.class_name()=="TEnvButton" and c.is_visible() and "Add" in c.window_text()]; print([c.window_text() for c in b]); b[0].click(); time.sleep(1.2); dump("l1")
    w=jan()[0]; ctr(w); cs=cam(w)
    for c, v in zip(cs[-5:], (1000,0,120,85,0)): dig(c, v)
    dump("l2"); print([val(c) for c in cam(w)]); bt("Add", w); time.sleep(.5); print([(w.class_name(),w.window_text()) for w in jan()]); fecha(); dump("l3")
    s=[c for c in sub().descendants() if c.class_name()=="TEnvButton" and c.is_visible() and "ervice" in c.window_text()]; print(s[0].is_enabled()); s[0].click(); time.sleep(1); dump("l4"); print([(w.class_name(),w.window_text()) for w in jan()]); fecha()
tenta("carga", carga)
def geo():
    item("%i", 8); cs=cam(); print([val(c) for c in cs])
    for c, v in zip(cs, (1,12,0,0)): dig(c, v)
    print([val(c) for c in cam()]); dump("g1")
tenta("geo", geo)
