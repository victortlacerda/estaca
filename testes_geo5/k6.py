# grade de fatores de Poulos: l/d varia pelo diametro (l = 6,1 m, ponta 0,1 m dentro da camada 2), nu = 0,30 nas duas
A = S / "calibracao2.jsonl"; A.unlink(missing_ok=True); est = {}; I1 = {}
def solo_(i, eoed, nu):
    t.quadro("Soils"); gr = t.ctrl("TEnvSelectionGrid")[0]; gr.click_input(coords=(120, 10 + 19 * i)); time.sleep(.5); gr.double_click_input(coords=(120, 10 + 19 * i))
    w = t.espera("TG5SoilDlgSoil"); time.sleep(.5)
    t.digitar(t.campos(P._parte(t, w, "TG5SoilFrameBasic"))[1], nu); t.digitar(t.campos(P._parte(t, w, "TG5SoilFrameSettlement"))[0], eoed)
    t.botao("OK", w).click(); t.sumiu("TG5SoilDlgSoil")
def lim(s, f="cal.txt"):
    t.quadro("Settlement"); t.digitar(t.campos()[0], s, 1); g.exportar_relatorio(S / f); return P.ler(G.ler_relatorio(S / f))
def pt(ld, K, r=1.0):
    d = round(6.1 / ld, 2); Es = round(28000 / K, 2); E2 = round(8 * r, 2); m = est.get("d") != d
    if est.get("E2") != E2 or "nu" not in est:
        if "nu" not in est: solo_(1, 8, .3); est["nu"] = .3
        solo_(2, E2, .3)
    if m: t.quadro("Geometry"); [t.digitar(q, v) for q, v in zip(t.campos(), (d, 6.1))]
    if m or est.get("Es") != Es: t.quadro("Settlement"); P.modulos(t, [Es, Es])
    est.update(d=d, Es=Es, E2=E2)
    if (d, Es) not in I1:
        s = .1 if K < 200 else 1; q = lim(s); I1[d, Es] = q["R25"] / s
    R1 = I1[d, Es]; q = lim(min(max(round(4 * q_rs(d) / R1, 1), 1), 300)) if q_rs(d) else lim(100)
    RS[d] = q["Rs"]
    x = dict(ld=6.1 / d, d=d, K=28000 / Es, r=E2 / 8, Rs=q["Rs"], Rb=q["Rb"], R1=R1, Ryu=q["Ryu"], sy=q["sy"], R=q["R25"], slim=q["slim"], f=q["poulos"], Ecm=q["Ecm"])
    print(json.dumps(x, ensure_ascii=False)); open(A, "a", encoding="utf-8").write(json.dumps(x, ensure_ascii=False) + "\n")
RS = {}; q_rs = RS.get
g.log = lambda *_: None
for a in [(5, 1000), (5, 1000, 2), (5, 1000, 10), (5, 100), (5, 10), (5, 10000), (2, 1000), (3, 1000), (4, 1000), (7.5, 1000), (10, 1000), (10, 1000, 2), (10, 1000, 10), (10, 100), (10, 300), (10, 10), (10, 10000), (15, 1000)] + \
    [(ld, K, r) for ld in (25, 50) for K, rs in ((1000, (1, 1.2, 1.5, 2, 3, 5, 10, 100)), (100, (1, 2, 10)), (10, (1,)), (10000, (1,)))for r in rs]:
    try: pt(*a)
    except Exception as e: print("!!", a, repr(e)); fecha(); est.pop("d", None); est.pop("Es", None); est.pop("E2", None)
