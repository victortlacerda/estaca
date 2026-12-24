fecha()
def rel():
    a=g.exportar_relatorio(S/"rel.txt"); print(a)
tenta("rel", rel); fecha()
def cfg():
    item("%i", 2); bt("Edit"); dump("cfg"); w=jan()[0]; print(w.class_name()); ctr(w); fecha()
tenta("cfg", cfg)
def khs():
    for k in range(5):
        item("%i", 4); lis(ach("TEnvDropDown")[0], k); dump(f"kh{k}"); w=dlg(2); dump(f"kh{k}s"); fecha()
    item("%i", 4); lis(ach("TEnvDropDown")[0], 0)
tenta("khs", khs)
