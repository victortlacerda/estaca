"""Seção quadrada no GEO5: em que direção ele verifica a flexão composta. Alvo: NRd 924,49 e MRd 187,99 (N 300, M 61)."""
import math, numpy as np
fcd=25/1.4*1e3; fyd=500/1.15*1e3; Es=210e6
def bloco(ang,c):   # área e momento da faixa v > c do quadrado 0,40 (polígono recortado)
    s,k=math.sin(ang),math.cos(ang); P=[(-.2,-.2),(.2,-.2),(.2,.2),(-.2,.2)]; Q=[]
    f=lambda p:p[0]*s+p[1]*k-c
    for a,b in zip(P,P[1:]+P[:1]):
        fa,fb=f(a),f(b)
        if fa>=0: Q.append(a)
        if fa*fb<0: t=fa/(fa-fb); Q.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
    A=Sx=Sy=0
    for (x0,y0),(x1,y1) in zip(Q,Q[1:]+Q[:1]):
        w=x0*y1-x1*y0; A+=w/2; Sx+=(x0+x1)*w/6; Sy+=(y0+y1)*w/6
    return A,Sx*s+Sy*k
def res(ang,fc,lados=True,desc=False,e=61/300):
    s,k=math.sin(ang),math.cos(ang); top=.2*(abs(s)+abs(k)); cc,cl=.15,.152
    b=[(sx*cc,sy*cc,.02) for sx in(-1,1) for sy in(-1,1)]+([(0,cl,.016),(0,-cl,.016),(cl,0,.016),(-cl,0,.016)] if lados else [])
    v=np.array([q[0]*s+q[1]*k for q in b]); A=np.array([math.pi*q[2]**2/4 for q in b]); ds=top-v.min(); ant=None
    for x in np.linspace(.03,.6,6000):
        cur=min(.0035/x,.01/(ds-x) if ds>x else 9); a,m=bloco(ang,top-.8*x)
        sg=np.clip(cur*(v-(top-x))*Es,-fyd,fyd)-(np.where(v>top-.8*x,fc*fcd,0) if desc else 0)
        N=fc*fcd*a+(sg*A).sum(); M=fc*fcd*m+(sg*A*v).sum(); f=M-e*N
        if ant and ant[0]>0>=f: t=ant[0]/(ant[0]-f); return round(ant[1]+t*(N-ant[1]),2),round(ant[2]+t*(M-ant[2]),2),round(x,3)
        ant=(f,N,M)
if __name__=="__main__":
    for g in(0,45):
        for fc in(.85,.765):
            for l in(True,False):
                for d in(False,True): print(g,fc,'lados' if l else 'só cantos','desconta' if d else '',res(math.radians(g),fc,l,d))
