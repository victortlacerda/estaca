import json,math
vis=set()
for ln in open("testes_geo5/saida/calibracao.jsonl"):
    q=json.loads(ln); s=[k for k in q["R"] if float(k)>q["sy"]+.1]
    if not s or q["Ryu"]<=q["Rs"]: continue
    l=q["l"]; Es=(q["Es"][0]*min(l,6)+q["Es"][1]*max(l-6,0))/l
    if (l,Es) in vis: continue
    vis.add((l,Es)); s=s[-1] if len(s)<3 else "30"
    Ru=q["Rs"]+q["Rb"]; R=q["R"][s]
    R1=q["R"]["1"]; sy=q["Ryu"]/R1; b=1-q["Rs"]/q["Ryu"]
    if abs(R-Ru)<.02: print(l,Es,"no limite"); continue
    m=(R-q["Ryu"])/(float(s)-sy); su=sy+(Ru-q["Ryu"])/m
    A=math.pi/4; comp=l/(A*q["Ecm"]*1000)*1000
    sb=q["Rb"]/(b*R1)
    print(f"{l:5} Es{Es:5.1f} su={su:8.3f} sy={sy:6.3f} su-sy={su-sy:8.3f} Rb/(bR1)={sb:8.3f} resto={su-sb:7.3f} Rs*comp={q['Rs']*comp:.3f} Rb*comp={q['Rb']*comp:.3f} Ru*comp={Ru*comp:.3f} Rs/R1={q['Rs']/R1:.3f} Ru/R1={Ru/R1:.3f} Rs/R1/sy={q['Rs']/R1/sy:.3f}")
