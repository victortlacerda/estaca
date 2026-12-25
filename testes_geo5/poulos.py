"""Compara os fatores do nosso Poulos com a calibração medida no GEO5."""
import json,sys
from estaca import recalque as P
vis=set()
print("   l   Es  Eo2 nu | beta  nosso | I     nosso | Cb  nosso(EbEs) | incl/(R1.beta) | Ck Rk Cv Rv nossos")
for ln in open("testes_geo5/saida/calibracao.jsonl"):
    q=json.loads(ln)
    k=(q["l"],*q["Es"],q["Eoed2"],q["nu1"])
    if k in vis: continue
    vis.add(k)
    l=q["l"]; Es=(q["Es"][0]*min(l,6)+q["Es"][1]*max(l-6,0))/l
    K=q["Ecm"]/Es; nu=(q["nu1"]*min(l,6)+q["nu2"]*max(l-6,0))/l
    R1=q["R"]["1"]; I=Es/R1 if q["sy"]>=1 else None
    f=P.fatores(l,K,q["Eoed2"]/q["Eoed1"],nu); g=q["f"]
    b=1-q["Rs"]/q["Ryu"] if q["Ryu"]>q["Rs"] else None
    inc=""
    if b and I:
        sy=q["Ryu"]/R1
        inc=" ".join(f"{(v-q['Ryu'])/(float(s)-sy)/(R1*b):.4f}" for s,v in q["R"].items() if float(s)>sy)
    print(f"{l:5} {Es:5.1f} {q['Eoed2']:4} {nu:.2f}| {b or 0:.5f} {f['beta']:.4f} | {I or 0:.5f} {f['I0']*f['Rk']*f['Rv']:.4f} | {g['Cb']} {f['Cb']:.2f} | {inc} | {g['Ck']} {f['Ck']:.3f}, {g['Rk']} {f['Rk']:.3f}, {g['Cv']} {f['Cv']:.3f}, {g['Rv']} {f['Rv']:.3f}, {g['β0']} {f['beta0']:.4f}, {g['I0']} {f['I0']:.4f}")
