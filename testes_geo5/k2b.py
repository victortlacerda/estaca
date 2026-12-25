# curva de Poulos do GEO5 com precisao: slim pequeno dá sy exato; dois slim grandes dão o segundo ramo
fecha()
A = S / "calibracao.jsonl"
est = {"l": 12.0, "Es": (17.0, 24.0), "Eoed2": 21.0, "Eoed1": 8.0, "nu1": .35, "nu2": .30}
def solo_(i, eoed, nu):
    t.quadro("Soils"); gr = t.ctrl("TEnvSelectionGrid")[0]; gr.click_input(coords=(120, 10 + 19 * i)); time.sleep(.5); gr.double_click_input(coords=(120, 10 + 19 * i))
    w = t.espera("TG5SoilDlgSoil"); time.sleep(.5)
    t.digitar(t.campos(P._parte(t, w, "TG5SoilFrameBasic"))[1], nu); t.digitar(t.campos(P._parte(t, w, "TG5SoilFrameSettlement"))[0], eoed)
    t.botao("OK", w).click(); t.sumiu("TG5SoilDlgSoil")
def ponto(l=12, Es=(20, 20), Eoed1=8, Eoed2=21, nu1=.35, nu2=.30, slims=(1, 30)):
    if (Eoed1, nu1) != (est["Eoed1"], est["nu1"]): solo_(1, Eoed1, nu1)
    if (Eoed2, nu2) != (est["Eoed2"], est["nu2"]): solo_(2, Eoed2, nu2)
    mudou = l != est["l"]
    if mudou: t.quadro("Geometry"); t.digitar(t.campos()[1], l)
    t.quadro("Settlement")
    if mudou or tuple(Es) != tuple(est["Es"]): P.modulos(t, [Es[0]] if l <= 6 else Es)
    est.update(l=l, Es=tuple(Es), Eoed1=Eoed1, Eoed2=Eoed2, nu1=nu1, nu2=nu2)
    R = {}
    for s in slims:
        t.quadro("Settlement"); t.digitar(t.campos()[0], s, 1); g.exportar_relatorio(S / "cal.txt"); q = P.ler(G.ler_relatorio(S / "cal.txt")); R[s] = q["R25"]
    d = dict(est, Rs=q["Rs"], Rb=q["Rb"], Ryu=q["Ryu"], sy=q["sy"], R=R, f=q["poulos"], Ecm=q["Ecm"])
    print(json.dumps(d, ensure_ascii=False)); open(A, "a", encoding="utf-8").write(json.dumps(d, ensure_ascii=False) + "\n")
g.log = lambda *_: None
L = [dict(slims=(1, 15, 30, 60))] + [dict(Es=(e, e)) for e in (5, 10, 40, 80, 160)] + [dict(Es=(17, 24)), dict(Es=(10, 40)), dict(Es=(40, 10))] + \
    [dict(l=x) for x in (3, 5, 7.5, 10, 15, 20, 25, 30, 40)] + [dict(Eoed2=x, slims=(1,)) for x in (5, 8, 12, 30, 60, 160)] + \
    [dict(l=25, Eoed2=x, slims=(1,)) for x in (160, 60, 30, 12, 8)] + [dict(nu1=n, nu2=n, slims=(1,)) for n in (.1, .2, .4, .45)]
for a in L:
    try: ponto(**a)
    except Exception as e: print("!!", a, repr(e)); fecha()
