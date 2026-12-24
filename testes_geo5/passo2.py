def s1b():
    w=[w for w in jan() if w.class_name()=="TG5SoilDlgSoil"][0]
    cs=esq("TEnvTextInputControl", w)
    dig(cs[4], 0.6); dig(cs[-1], 10); dump("sc3"); bt("OK", w)
    print([(w.class_name(),w.window_text()) for w in jan()]); fecha()
tenta("s1b", s1b)
def s2():
    w=dlg(2); cs=esq("TEnvTextInputControl", w); ds=esq("TEnvDropDown", w); print(len(cs),len(ds))
    dig(cs[2],0.3); dig(cs[3],29.5); lis(ds[1],1); dump("sn1"); 
    ds=esq("TEnvDropDown", w); lis(ds[2],1); dump("sn2")
    cs=esq("TEnvTextInputControl", w); dig(cs[-1],15); dump("sn3"); bt("OK", w); fecha(); dump("sn4")
tenta("s2", s2)
