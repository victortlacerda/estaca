# fatores de Poulos: (rotulo, l, Es1, Es2, Eoed2 ou None, nu)
fecha()
def ponto(rot, l, e1, e2):
    t.quadro("Geometry"); t.digitar(t.campos()[1], l)
    t.quadro("Settlement"); P.modulos(t, [e1] if l <= 6 else [e1, e2])
    g.exportar_relatorio(S / "cal.txt"); q = P.ler(G.ler_relatorio(S / "cal.txt"))
    d = dict(rot=rot, l=l, e1=e1, e2=e2, Rs=q["Rs"], Rb=q["Rb"], Ryu=q["Ryu"], sy=q["sy"], R25=q["R25"], **{"f_" + k: v for k, v in q["poulos"].items()})
    print(json.dumps(d, ensure_ascii=False)); open(S / "calibracao.jsonl", "a", encoding="utf-8").write(json.dumps(d, ensure_ascii=False) + "\n")
for a in LISTA:
    try: ponto(*a)
    except Exception as e: print("!!", a, repr(e)); fecha()
