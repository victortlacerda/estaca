"""Ajusta as tabelas dos ábacos de Poulos às leituras do GEO5 (medidas/*.jsonl). Mostra as tabelas e o erro que sobra."""
import json, math, sys
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
A=Path(__file__).resolve().parent; sys.path.insert(0,str(A.parent))
from estaca.horizontal import edef
from estaca import recalque as P
D=[]
for ln in open(A/"medidas/calibracao.jsonl",encoding="utf-8"):
    q=json.loads(ln); l=q["l"]; h1=min(l,6); m=lambda a,b:(a*h1+b*(l-h1))/l
    Es=m(*q["Es"]); e1,e2=edef(q["Eoed1"],q["nu1"]),edef(q["Eoed2"],q["nu2"]); nu=m(q["nu1"],q["nu2"])
    R1=q["R"].get("1"); ok=q["Ryu"]>1.03*q["Rs"] and q["Ryu"]<.999*(q["Rs"]+q["Rb"])
    D.append(dict(ld=l,K=q["Ecm"]/Es,e=max((e2 if l>=6 else e1)/m(e1,e2),1),nu=nu,f=q["f"],b=1-q["Rs"]/q["Ryu"] if ok else None,I=1*Es/R1 if R1 and q["sy"]>1.05 else (q["sy"]*Es/q["Ryu"] if q["sy"]>5 else None)))
for ln in open(A/"medidas/calibracao2.jsonl",encoding="utf-8"):
    q=json.loads(ln); ok=q["Ryu"]<.9999*(q["Rs"]+q["Rb"])
    D.append(dict(ld=q["ld"],K=q["K"],e=q["r"],nu=.3,f=q["f"],b=1-q["Rs"]/q["Ryu"] if ok else None,I=q["d"]*28000/q["K"]/q["R1"]))
LD=[3,5,7.5,10,12,15,17.5,20,25,30,40]; KN=[100,300,1000,3000,10000]; LC=[5,10,15,25,40]; LB=[5,10,25,40]; EB=[1,1.2,1.5,2,3,6,20]; KR=[100,300,1000,1500,3000,10000]
NU=[.1,.2,.3,.35,.4,.45]
lg=lambda x,xs,ys: np.interp(math.log(x),np.log(xs),ys)
def fam(L,T,ld,x,xs): return np.interp(ld,L,[lg(x,xs,r) for r in T])
def sep(p):
    i=0; out=[]
    for n in SH: k=int(np.prod(n)); out.append(p[i:i+k].reshape(n)); i+=k
    return out
SH=[(len(LD),),(len(LD),),(len(LC),4),(len(LC),5),(len(LB),len(EB)-1),(2,len(NU)),(2,),(2,)]
def modelo(p,q):
    b0,i0,ck,rk,cb,cv,rv,gk=sep(p); ld,K=q["ld"],min(max(q["K"],100),10000)
    um=np.ones((len(LC),1)); w=min(max(math.log10(K/100),0),1)
    f={"β0":math.exp(np.interp(ld,LD,b0)),"I0":math.exp(np.interp(ld,LD,i0)),"Ck":fam(LC,np.hstack([ck,um]),ld,K,KN),"Rk":fam(LC,np.hstack([rk,um]),ld,K,KR),
       "Cb":fam(LB,np.hstack([np.ones((len(LB),1)),cb]),ld,q["e"],EB),"Cv":(1-w)*np.interp(q["nu"],NU,cv[0])+w*np.interp(q["nu"],NU,cv[1])}
    g=np.interp(ld,[12,25],gk); f["Cb"]=1+(f["Cb"]-1)*(g+(1-g)*w)
    a=(1-w)*rv[0]+w*rv[1]; f["Rv"]=a+(1-a)*q["nu"]/.5
    return f,f["β0"]*f["Ck"]*f["Cb"]*f["Cv"],f["I0"]*f["Rk"]*f["Rv"]
def ini():
    F=lambda ld,K,e=1,nu=.3:P.fatores(ld,K,e,nu)
    return np.concatenate([np.log([F(l,1e3)["beta0"] for l in LD]),np.log([F(l,1e3)["I0"] for l in LD]),*[[F(l,k)["Ck"] for k in KN[:4]] for l in LC],*[[F(l,k)["Rk"] for k in KR[:5]] for l in LC],
      *[[F(l,1e3,e)["Cb"] for e in EB[1:]] for l in LB],*[[F(12,k,1,n)["Cv"] for n in NU] for k in (100,1000)],[.873,.785],[.92,.77]])
p0=ini(); CB0=sep(p0)[4].copy()
lb=np.full(len(p0),-np.inf); lb[2*len(LD):-2]=0; k=2*len(LD)+4*len(LC); lb[k:k+5*len(LC)]=1; ub=np.full(len(p0),np.inf); ub[2*len(LD):k]=1; ub[-2:]=1
def res(p):
    r=list(.02*(p-p0)/np.maximum(abs(p0),.1))
    for q in D:
        f,b,I=modelo(p,q)
        for k,v in q["f"].items():
            if k in f and v: r.append(max(abs(f[k]-v)-.004,0)/.004)
        if q["b"] and .005<q["b"]<.6: r.append((b/q["b"]-1)/.004)
        if q["I"]: r.append((I/q["I"]-1)/.004)
    cb=sep(p)[4]; b=np.log(cb/CB0); r+=list(3*np.diff(b,axis=1).ravel())            # mantém a forma das curvas do ábaco
    return np.array(r)
if __name__=="__main__":
    s=least_squares(res,np.clip(p0,lb+1e-6,ub-1e-6),bounds=(lb,ub),max_nfev=300); p=s.x; print("custo",s.cost)
    np.set_printoptions(linewidth=200,suppress=True)
    for n,t in zip(("B0","I0","CK","RK","CB","CV","RV","GK"),sep(p)): print(n,np.round(np.exp(t) if n in("B0","I0") else t,4).tolist())
    for q in D:
        f,b,I=modelo(p,q); eb=100*(b/q["b"]-1) if q["b"] and .005<q["b"]<.6 else 0; ei=100*(I/q["I"]-1) if q["I"] else 0
        fora=[f"{k} {f[k]:.3f}/{v}" for k,v in q["f"].items() if k in f and v and abs(f[k]-v)>.0075]
        if abs(eb)>.5 or abs(ei)>.5 or fora: print(f"l/d {q['ld']:.1f} K {q['K']:.0f} e {q['e']:.3f} nu {q['nu']:.3f}: β {eb:+.2f}% I {ei:+.2f}%",fora)
