"""Casos variados: calcula no app e no GEO5 e compara. uso: python testes_geo5/casos.py [nomes]  (--so-app: sem GEO5)"""
import copy, json, sys, time, traceback
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(RAIZ))
from estaca import calculo, caso as C, conferir
from estaca.geo5 import driver, pile
B = json.loads((RAIZ / "exemplos" / "exemplo_escavada_12m.json").read_text(encoding="utf-8"))
def camada(nome, esp, **k):
    d = dict(nome=nome, gamma=18.0, gamma_sat=20.0, nu=.3, Eoed=10.0, Es=15.0, beta=10, k=60, nh=4.5, E=8.0); d.update(k)
    if esp: d["espessura"] = esp
    return d
def novo(nome, **k):
    c = copy.deepcopy(B); c["nome"] = nome
    for a, v in k.items(): c[a] = {**c[a], **v} if isinstance(v, dict) and a in c else v
    return c
cg = lambda n, t, N, Mx=0, My=0, Hx=0, Hy=0: dict(nome=n, tipo=t, N=N, Mx=Mx, My=My, Hx=Hx, Hy=Hy)  # noqa: E731
CASOS = {
 "quadrada": novo("Estaca pré-moldada quadrada", metodo="effective", modelo_kh="csn", na=3.0, Np=30, geometria=dict(secao="square", a=.4, l=14, h=.5, hz=1.0, tecnologia="cravada"),
    camadas=[camada("Aterro", 2.5, coesivo=True, beta_p=.25, Eoed=6, Es=9, drenado=True, phi=26), camada("Areia media", 6, coesivo=False, beta_p=.35, nh=7, Eoed=18, Es=22, drenado=True, phi=30), camada("Areia compacta", 0, coesivo=False, beta_p=.5, nh=11, Eoed=45, Es=55, drenado=True, phi=35)],
    cargas=[cg("Projeto 1", "design", 420, My=20, Hx=25), cg("Projeto 2", "design", 300, Mx=15, Hy=30), cg("Servico", "service", 320, Hx=18)], armadura=dict(fi_canto=20, fi=16, n_lado=1, cob=40)),
 "tubo": novo("Estaca tubular cravada", modelo_kh="linear", na=2.0, peso_proprio=True, kdc=15, geometria=dict(secao="pipe", d=.6, t=.1, l=16, hz=.8, tecnologia="cravada", c_base=1.0),
    camadas=[camada("Areia fofa", 5, drenado=True, phi=27, Eoed=9, Es=12), camada("Areia media", 5, drenado=True, phi=31, k=90, Eoed=20, Es=26), camada("Areia compacta", 0, drenado=True, phi=35, k=150, Eoed=50, Es=60)],
    cargas=[cg("Projeto", "design", 900, My=60, Hx=60), cg("Servico", "service", 650, My=40, Hx=40)], armadura=dict(n=14, fi=16, cob=30, estribo_fi=8, estribo_s=150)),
 "tomlinson": novo("Estaca escavada em argila", metodo="tomlinson", modelo_kh="vesic", verificacao="LS", gama_b=1.6, gama_s=1.3, gama_st=1.6, geometria=dict(d=.5, l=15, eta_g=.9),
    camadas=[camada("Argila mole", 4, cu=25, alfa=.9, E=3, Eoed=4, Es=5, nu=.4), camada("Argila media", 5, cu=55, alfa=.7, E=8, nu=.4), camada("Argila rija", 0, cu=110, alfa=.5, E=20, Eoed=25, Es=30, nu=.35)],
    cargas=[cg("Projeto", "design", 600, My=30, Hx=25, Hy=10), cg("Servico", "service", 420, My=20, Hx=15)], armadura=dict(n=10, fi=12.5, cob=60)),
 "matlock": novo("Estaca com cabeça sem giro", modelo_kh="matlock", base_engastada=True, cabeca_sem_giro=True, geometria=dict(d=.8, l=10, hz=1.0, h=.3),
    camadas=[camada("Areia", 4, drenado=True, phi=30, nh=5), camada("Areia densa", 0, drenado=True, phi=34, nh=12, Eoed=35, Es=40)],
    cargas=[cg("Projeto", "design", 800, Hx=120), cg("Servico", "service", 600, Hx=80)], armadura=dict(n=14, fi=16, cob=60)),
 "tracao": novo("Estaca tracionada", na=4.0, cargas=[cg("Vento", "design", -300, My=40, Hx=30), cg("Servico", "service", 200, Hx=20)], geometria=dict(d=.6, l=12), armadura=dict(n=12, fi=16, cob=60))}
CASOS["tubo_tracao"] = json.loads((RAIZ / "exemplos" / "exemplo_tubular_tracionada.json").read_text(encoding="utf-8"))
if __name__ == "__main__":
    app, nomes = "--so-app" in sys.argv, [a for a in sys.argv[1:] if a[0] != "-"] or list(CASOS)
    for n in nomes:
        print("=====", n, time.strftime("%H:%M"), flush=True)
        try:
            c = C.normalizar(CASOS[n]); r = calculo.calcular(c); d = RAIZ / "testes_geo5" / "saida" / n
            if app:
                print([(q["carga"], round(q["FS"], 2)) for q in r["ver_vertical"]], [(q["carga"], round(q["s"], 2)) for q in r["recalque"]["cargas"]], r["avisos"], r["ok"]); continue
            g = pile.rodar(c, d) if "--ler" not in sys.argv else pile.ler(driver.ler_relatorio(d / "pile_relatorio.txt"))
            for x in conferir.comparar(c, r, g)["linhas"]: print(f"{'  ' if x['ok'] else '!!'} {x['nome']:45} {x['app']:10.3f} {x['geo5']:10.3f} {x['dif']:7.2f}%", flush=True)
        except Exception: traceback.print_exc()
