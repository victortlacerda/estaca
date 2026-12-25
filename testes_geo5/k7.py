"""Malha alinhada com as camadas e a convenção de profundidade de kh, contra os relatórios do GEO5."""
import sys, json; sys.path[:0]=['.','testes_geo5']
import casos, numpy as np
from estaca import caso as C, horizontal as H, vertical
def res(hs,EI,b,ks,F0,M,fix=False,giro=False):
    n=len(hs); K=np.zeros((2*n+2,)*2); els=[]
    for i,(h,k) in enumerate(zip(hs,ks)):
        ke=EI/h**3*np.array([[12,6*h,-12,6*h],[6*h,4*h*h,-6*h,2*h*h],[-12,-6*h,12,-6*h],[6*h,2*h*h,-6*h,4*h*h]])+k*b*h/420*np.array([[156,22*h,54,-13*h],[22*h,4*h*h,13*h,-3*h*h],[54,13*h,156,-22*h],[-13*h,-3*h*h,-22*h,4*h*h]])
        els.append(ke); K[2*i:2*i+4,2*i:2*i+4]+=ke
    F=np.zeros(2*n+2);F[0]=F0;F[1]=-M
    lv=[i for i in range(2*n+2) if not(fix and i>=2*n) and not(giro and i==1)]
    u=np.zeros(2*n+2);u[lv]=np.linalg.solve(K[np.ix_(lv,lv)],F[lv])
    return u,[-(ke@u[2*i:2*i+4])[1] for i,ke in enumerate(els)]
ex=json.load(open('exemplos/exemplo_escavada_12m.json',encoding='utf-8'))
for n,cs in {**casos.CASOS,'ex12m':ex}.items():
    c=C.normalizar(cs); g=c['geometria']; s=C.secao(g); L=g['l']
    br=sorted({0.,L,*[x for x in [g['h']]+[cm['z_topo']-g['hz']+g['h'] for cm in c['camadas']] if 0<x<L]})
    print(n,c['modelo_kh'],'h',g['h'],'hz',g['hz'],c['base_engastada'],c['cabeca_sem_giro'])
    for N in (30,300):
      for off in {0,g['hz']}:
        hs=[];
        for a,b in zip(br,br[1:]):
            m=max(1,int(np.ceil((b-a)/(L/N)-1e-9))); hs+= [(b-a)/m]*m
        z=np.cumsum([0]+hs)[:-1]+np.array(hs)/2-g['h']
        ks=[0 if x<0 else 1e3*H.kh(c['modelo_kh'],vertical.camada(c,x+g['hz']),x+off,s['d'],L,28000,s['I']) for x in z]
        um=Mm=0
        for q in c['cargas']:
            u=[res(hs,28e6*s['I'],s['d'],ks,F,M,c['base_engastada'],c['cabeca_sem_giro']) for F,M in((q['Hx'],-q['My']),(q['Hy'],q['Mx']))]
            for sg in ((u[0],u[1]),):
                um=max(um,np.hypot(sg[0][0][::2],sg[1][0][::2]).max()*1e3); Mm=max(Mm,np.hypot(sg[0][1],sg[1][1]).max())
        print('   N',N,'off',off,round(um,3),round(Mm,2))
