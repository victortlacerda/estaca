import glob,sys
sys.path.insert(0,'.')
from estaca.geo5 import pile,driver
from estaca import recalque as R
vis=set()
for f in sorted(glob.glob('testes_geo5/saida/cal_*.txt')):
    q=pile.ler(driver.ler_relatorio(f)); k=(q['l'],tuple(q['Es']))
    if k in vis: continue
    vis.add(k)
    b=1-q['Rs']/q['Ryu']; L=q['l']; Es=(q['Es'][0]*min(6,L)+(q['Es'][-1]*(L-6) if L>6 else 0))/L
    Ibase=25*b*Es/(q['R25']-q['Rs']); Isy=q['sy']*Es/q['Ryu']
    print(L,q['Es'],'Rs',q['Rs'],'Rb',q['Rb'],'b %.5f'%b,'Isy %.4f Ibase %.5f'%(Isy,Ibase),'sy',q['sy'],'R25',q['R25'],{a:v for a,v in q['poulos'].items() if v is not None})
