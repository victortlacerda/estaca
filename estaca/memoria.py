"""Memória de cálculo da estaca isolada (ABNT): dados, critérios, passo a passo, otimizador e conferência no GEO5."""
from __future__ import annotations

import math
import time
from pathlib import Path

from . import calculo, caso as C, concreto, horizontal, vertical
from .caso import SEM_AGUA
from .croquis import br
from .documento import Documento, para_docx, para_html, para_latex, para_pdf

REFS = {
    "6118": "ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. **NBR 6118**: projeto de estruturas de concreto. Rio de Janeiro: ABNT, 2023.",
    "bowles": "BOWLES, J. E. **Foundation analysis and design**. 5. ed. New York: McGraw-Hill, 1997.",
    "csn": "ČESKÝ NORMALIZAČNÍ INSTITUT. **ČSN 73 1004**: velkoprůměrové piloty. Praha: ČNI, 1981.",
    "fine": "FINE SPOL. S R. O. **GEO5 2024**: online help. Praha: Fine, 2024. Disponível em: https://www.finesoftware.eu/help/geo5/en/.",
    "matlock": "MATLOCK, H.; REESE, L. C. Generalized solutions for laterally loaded piles. **Journal of the Soil Mechanics and Foundations Division**, New York, v. 86, n. 5, p. 63-91, 1960.",
    "navfac": "NAVAL FACILITIES ENGINEERING COMMAND. **Foundations and earth structures**: design manual 7.02. Alexandria: NAVFAC, 1986.",
    "poulos": "POULOS, H. G.; DAVIS, E. H. **Pile foundation analysis and design**. New York: John Wiley & Sons, 1980.",
    "tomlinson": "TOMLINSON, M. J. **Pile design and construction practice**. 4. ed. London: E & FN Spon, 1994.",
    "vesic": "VESIĆ, A. B. Bending of beams resting on isotropic elastic solid. **Journal of the Engineering Mechanics Division**, New York, v. 87, n. 2, p. 35-53, 1961."}
NOME = {"vertical": "Capacidade de carga vertical", "recalque": "Recalque", "secao": "Seção de concreto armado", "deslocamento": "Deslocamento horizontal"}


def tx(v, casas=2):
    """Número para dentro de equação (vírgula sem espaço)."""
    return r"\infty" if math.isinf(v) else f"{v:.{casas}f}".replace(".", "{,}")


def ok(b):
    return "atende" if b else "não atende"


def dados(d, c, r, figs):
    g, s, mt, a = c["geometria"], r["secao"], c["material"], c["armadura"]
    d.h(1, "Dados")
    d.h(2, "Estaca")
    d.p(f"Estaca de seção {C.SECOES[g['secao']][0]}, {C.TECNOLOGIAS[g['tecnologia']]}, de concreto.")
    campos = [k for k in C.SECOES[g["secao"]][1] + ("l", "h", "hz")]
    d.tab(["Medida", "Valor (m)"], [[C.ROTULOS[k], br(g[k])] for k in campos], titulo="Dimensões da estaca (quadro Geometry)")
    d.tab(["Área A (m²)", "Área da ponta Ab (m²)", "Perímetro (m)", "Inércia I (m⁴)"], [[br(s["A"], 4), br(s["A_base"], 4), br(s["perimetro"], 3), br(s["I"], 5)]], titulo="Propriedades da seção")
    d.img(figs.get("corte"), "Corte da estaca e do terreno (medidas em metros)")
    d.img(figs.get("3d"), "Vista 3D da estaca no terreno")
    d.h(2, "Solo e água")
    base = [["Camada", "nome"], ["Profundidade (m)", None], ["γ (kN/m³)", "gamma"], ["γsat (kN/m³)", "gamma_sat"], ["ν", "nu"], ["Eoed (MPa)", "Eoed"], ["Es (MPa)", "Es"]]
    d.tab([x[0] for x in base], [[br(cm[k]) if k and k != "nome" else cm["nome"] if k else br(cm["z_topo"]) + (" a " + br(cm["z_base"]) if cm["z_base"] < 1e8 else " em diante") for _, k in base] for cm in c["camadas"]],
          "Profundidade a partir do terreno original. γ: peso específico; γsat: saturado; ν: Poisson; Eoed: módulo edométrico; Es: módulo secante para o recalque.", "Camadas de solo")
    cols, leg = [], []
    if c["metodo"] == "navfac":
        cols += [("Comportamento", lambda q: "drenado" if q["drenado"] else "não drenado"), ("φ′ (°)", lambda q: br(q["phi"], 1) if q["drenado"] else "–"),
                 ("cu (kPa)", lambda q: "–" if q["drenado"] else br(q["cu"], 1)), ("α", lambda q: "–" if q["drenado"] else br(q["alfa"]))]
        leg += ["φ′: ângulo de atrito", "cu: resistência não drenada", "α: adesão no fuste"]
    elif c["metodo"] == "tomlinson":
        cols += [("cu (kPa)", lambda q: br(q["cu"], 1)), ("α", lambda q: br(q["alfa"]))]
        leg += ["cu: resistência não drenada", "α: adesão no fuste"]
    else:
        cols += [("βp", lambda q: br(q["beta_p"]))]
        leg += ["βp: coeficiente do fuste"]
    nomes = {"beta": ("β (°)", "β: ângulo de espraiamento da reação horizontal"), "k": ("k (MN/m³)", "k: coeficiente de Bowles"), "nh": ("nh (MN/m³)", "nh: módulo de compressibilidade horizontal"), "E": ("E (MPa)", "E: módulo de elasticidade")}
    for k in horizontal.PARAMETROS[c["modelo_kh"]]:
        if k == "coesivo":
            cols.append(("Tipo (kh)", lambda q: "coesivo" if q["coesivo"] else "granular"))
        else:
            cols.append((nomes[k][0], lambda q, k=k: br(q[k]) if q[k] is not None else "–"))
            leg.append(nomes[k][1])
    d.tab(["Camada"] + [t for t, _ in cols], [[q["nome"]] + [f(q) for _, f in cols] for q in c["camadas"]], "; ".join(leg) + ".", "Parâmetros da estaca em cada camada")
    d.p("Sem nível d'água no trecho analisado." if c["na"] >= SEM_AGUA else f"Nível d'água (GWT) a {br(c['na'])} m do terreno original.")
    d.h(2, "Cargas na cabeça da estaca")
    d.tab(["Carga", "Tipo", "N (kN)", "Mx (kN·m)", "My (kN·m)", "Hx (kN)", "Hy (kN)"],
          [[q["nome"], "projeto (Design)" if q["tipo"] == "design" else "serviço (Service)"] + [br(q[k]) for k in ("N", "Mx", "My", "Hx", "Hy")] for q in c["cargas"]],
          "N positivo comprime. Na convenção do GEO5, com Hx e My positivos, o momento alivia a flexão causada pela força.", "Cargas (quadro Load)")
    d.p(f"Peso próprio da estaca, descontado o empuxo da água: Wp = {br(r['Wp'])} kN, " + ("somado à carga vertical." if c["peso_proprio"] else "não somado à carga de compressão (opção Consider the self weight of pile desligada); na tração ele alivia a carga."))
    if s["di"]:
        d.p(f"O peso usa a área real da parede do tubo, A = {br(s['A'], 4)} m². O GEO5 usa a estaca maciça e chega a Wp = {br(r['Wp_geo5'])} kN; na tração esse peso maior aumentaria o fator de segurança sem que a estaca o tenha, por isso esta memória não o adota.")
    d.h(2, "Materiais e armadura")
    d.lista([f"Concreto: fck = {br(mt['fck'], 0)} MPa, Ecm = {br(r['Ep'], 0)} MPa{'' if mt['Ecm'] else ' (NBR 6118, tabela 8.1, como no catálogo do GEO5)'}, γ = {br(mt['gamma'])} kN/m³, γc = {br(c['gama_c'])}.",
             f"Aço: fyk = {br(mt['fyk'], 0)} MPa, γs = {br(c['gama_sa'])}.",
             f"Armadura longitudinal: {concreto.texto_barras(a, br)}, cobrimento de {br(a['cob'], 0)} mm até a barra.",
             f"Estribos: {br(a['estribo_fi'], 1)} mm a cada {br(a['estribo_s'], 0)} mm, dois ramos." if a["estribo_fi"] and a["estribo_s"] else "Estribos não considerados no cortante."])


def cap_vertical(d, c, r, figs):
    v, b, s, m = r["vertical"], r["vertical"]["base"], r["secao"], c["metodo"]
    d.h(1, "Capacidade de carga vertical")
    d.p(f"Método: {vertical.METODOS[m]}. A resistência total soma o atrito no fuste e a ponta:")
    d.eq(r"R_c=R_s+R_b")
    d.h(2, "Fuste")
    if m == "navfac":
        d.p(f"A tensão vertical efetiva usada no fuste para de crescer na profundidade crítica dc = kdc·d = {br(c['kdc'])} × {br(s['d'])} = {br(v['dc'])} m.")
        d.eq(r"R_s=\sum K\,\sigma'_{v}\,\tan\delta\,A_s\quad\mathrm{(drenado)}\qquad R_s=\sum \alpha\,c_u\,A_s\quad\mathrm{(n\tilde{a}o\ drenado)}")
        d.eq(r"K=\frac{K_a+K_p+K_0}{3}\qquad \delta=\frac{3}{4}\varphi'")
    elif m == "effective":
        d.eq(r"R_s=\sum \beta_p\,\sigma'_{v}\,A_s")
    else:
        d.eq(r"R_s=\sum \alpha\,c_u\,A_s")
    for t in v["trechos"]:
        ini = rf"R_s({tx(t['z0'])}\ a\ {tx(t['z1'])}\ m)="
        if "K" in t:
            d.eq(ini + rf"{tx(t['K'], 3)}\cdot{tx(t['sigma'])}\cdot\tan {tx(t['delta'])}^\circ\cdot{tx(t['As'])}={tx(t['Rs'])}\ kN")
        elif "beta_p" in t:
            d.eq(ini + rf"{tx(t['beta_p'])}\cdot{tx(t['sigma'])}\cdot{tx(t['As'])}={tx(t['Rs'])}\ kN")
        else:
            d.eq(ini + rf"{tx(t['alfa'])}\cdot{tx(t['cu'])}\cdot{tx(t['As'])}={tx(t['Rs'])}\ kN")
    d.tab(["Solo", "Trecho (m)", "As (m²)", "σ′v (kPa)", "fs (kPa)", "Rs (kN)"], [[t["solo"], f"{br(t['z0'])} a {br(t['z1'])}", br(t["As"]), br(t["sigma"]), br(t["fs"]), br(t["Rs"])] for t in v["trechos"]]
          + [["Soma", "", br(sum(t["As"] for t in v["trechos"])), "", "", br(v["Rs"])]], "Profundidades a partir do terreno acabado; σ′v: tensão média do trecho.", "Resistência do fuste")
    d.img(figs.get("fuste"), "Tensão vertical efetiva e atrito unitário no fuste")
    d.h(2, "Ponta")
    if b["tipo"] == "drenado":
        orig = "" if b["nome_N"] == "Np" or c["Nq"] is not None else f", da tabela do NAVFAC para φ′ = {br(vertical.camada(c, v['l'] + c['geometria']['hz'])['phi'], 1)}° e estaca {c['geometria']['tecnologia']}"
        d.p(f"Ponta na camada {b['solo']}, com σ′v = {br(b['sigma'])} kPa e {b['nome_N']} = {br(b['N'])}{orig}.")
        if "z_lim" in b:
            d.p(f"A ponta está a {br(v['l'])} m, mais de 20 diâmetros. O NAVFAC limita a tensão na ponta à da profundidade de 20·d = {br(b['z_lim'])} m; por isso σ′v cai de {br(b['sigma_ponta'])} para {br(b['sigma'])} kPa.")
        d.eq(rf"R_b=\sigma'_v\,N_{{{b['nome_N'][1]}}}\,A_b={tx(b['sigma'])}\cdot{tx(b['N'])}\cdot{tx(b['A'], 4)}={tx(b['Rb'])}\ kN")
    else:
        d.p(f"Ponta na camada {b['solo']}, não drenada, com cu = {br(b['cu'])} kPa e Nc = {br(b['N'])}.")
        d.eq(rf"R_b=N_c\,c_u\,A_b={tx(b['N'])}\cdot{tx(b['cu'])}\cdot{tx(b['A'], 4)}={tx(b['Rb'])}\ kN")
    d.h(2, "Verificação")
    sf, eta = c["verificacao"] == "SF", c["geometria"]["eta_g"]
    if eta != 1:
        d.p(f"A eficiência da estaca no grupo, ηg = {br(eta)}, multiplica a resistência.")
    et = "" if eta == 1 else rf"{tx(eta)}\cdot"
    for q in r["ver_vertical"]:
        soma = rf"{tx(q['N'])}" + (rf"+{tx(q['Wp'])}" if q["Wp"] else "")
        d.p(f"{q['carga']}, estaca {'tracionada: só o fuste resiste' if q['tracao'] else 'comprimida'}.")
        if sf:
            R = rf"{tx(v['Rs'])}" + ("" if q["tracao"] else rf"+{tx(v['Rb'])}")
            d.eq(rf"FS=\frac{{{et + "(" + R + ")" if et else R}}}{{\left|{soma}\right|}}={tx(q['FS'])}")
            d.p(f"Exigido {br(q['exigido'])}: **{ok(q['ok'])}**.")
        else:
            R = rf"\frac{{{tx(v['Rs'])}}}{{{tx(c['gama_st'])}}}" if q["tracao"] else rf"\frac{{{tx(v['Rs'])}}}{{{tx(c['gama_s'])}}}+\frac{{{tx(v['Rb'])}}}{{{tx(c['gama_b'])}}}"
            d.eq(rf"R_d={et}\left({R}\right)={tx(q['R'])}\ kN\qquad S_d=\left|{soma}\right|={tx(abs(q['S']))}\ kN")
            d.p(f"Rd maior ou igual a Sd: **{ok(q['ok'])}**.")


def cap_recalque(d, c, r, figs):
    a, s, l = r["recalque"], r["secao"], r["vertical"]["l"]
    d.h(1, "Recalque")
    d.p("Curva carga-recalque linear de Poulos e Davis (1980). Até a carga Rsy, em que o atrito do fuste se esgota, fuste e ponta trabalham juntos; "
        "depois dela, só a ponta recebe carga. Os fatores saem dos ábacos do livro, com a leitura que o GEO5 faz deles, medida no próprio programa.")
    d.eq(rf"K=\frac{{E_p\,R_a}}{{E_s}}=\frac{{{tx(r['Ep'], 0)}\cdot{tx(a['Ra'], 3)}}}{{{tx(a['Es'])}}}={tx(a['K'], 0)}\qquad \frac{{l}}{{d}}={tx(l / s['d_eq'])}\qquad \frac{{E_b}}{{E_f}}={tx(a['razao'])}\qquad \nu_s={tx(a['nu'])}")
    if s["tipo"] == "retangular":
        d.p(f"Nos ábacos, d é o diâmetro do círculo com a mesma área da seção quadrada: d = {br(s['d_eq'], 3)} m, como no GEO5.")
    elif s["di"]:
        d.p(f"Ra = A/(π·d²/4) = {br(a['Ra'], 3)} é a razão entre a área da parede e a do círculo externo. O GEO5 toma Ra = 1, como se a estaca fosse maciça, e por isso dá um recalque menor.")
    d.p("Es e νs são médias ponderadas pela espessura das camadas ao longo do fuste. Eb/Ef é a razão entre o módulo de deformação Edef da camada da ponta e a média do fuste, com Edef = Eoed·(1 − 2ν²/(1 − ν)).")
    d.eq(rf"\beta=\beta_0\,C_k\,C_b\,C_v={tx(a['beta0'], 3)}\cdot{tx(a['Ck'], 3)}\cdot{tx(a['Cb'], 3)}\cdot{tx(a['Cv'], 3)}={tx(a['beta'], 4)}")
    d.eq(rf"I=I_0\,R_k\,R_h\,R_v={tx(a['I0'], 4)}\cdot{tx(a['Rk'], 3)}\cdot 1{{,}}00\cdot{tx(a['Rv'], 3)}={tx(a['I'], 4)}")
    d.p("Rh = 1,00: não se considera camada incompressível abaixo da ponta.")
    d.eq(rf"R_{{sy}}=\frac{{R_s}}{{1-\beta}}=\frac{{{tx(r['vertical']['Rs'])}}}{{1-{tx(a['beta'], 4)}}}={tx(a['Rsy0'])}\ kN\qquad s_y=\frac{{I\,R_{{sy}}}}{{d\,E_s}}={tx(a['sy0'], 1)}\ mm")
    if a["Pu"] <= a["Rsy"] + 1e-9:
        d.p(f"A resistência última Ru = {br(a['Pu'])} kN é alcançada antes de Rsy; a curva termina nela, com recalque de {br(a['sy'], 1)} mm.")
    else:
        d.p(f"A partir daí a curva é a reta até a resistência última Ru = " + ("Rs + Rb" if c["geometria"]["eta_g"] == 1 else "ηg·(Rs + Rb)") + f" = {br(a['Pu'])} kN. O recalque nessa carga soma o da ponta e o encurtamento da estaca com a carga que passa de Rsy, regra tirada dos relatórios do GEO5:")
        d.eq(rf"s_u=s_y+\frac{{I\,R_b}}{{\beta\,d\,E_s}}+\frac{{(R_u-R_{{sy}})\,l}}{{A\,E_p}}={tx(a['su'], 1)}\ mm")
    d.p(f"Para o recalque máximo de {br(a['slim'], 1)} mm, a carga na cabeça é de {br(a['R_slim'])} kN.")
    d.img(figs.get("recalque"), "Curva carga-recalque")
    for q in a["cargas"]:
        d.p(f"{q['carga']}, N = {br(q['N'])} kN: " + ("a carga passa da resistência última da estaca" if math.isinf(q["s"]) else f"recalque de {br(q['s'], 1)} mm") + f", contra o máximo de {br(a['slim'], 1)} mm: **{ok(q['ok'])}**.")
    if not a["cargas"]:
        d.p("**Não há carga de serviço nos dados; o recalque não foi verificado.**")


EQ_KH = {"constant": r"k_h=\frac{3\,E_{def}}{2\,r}\qquad r=d+2d\,\tan\beta\qquad E_{def}=E_{oed}\left(1-\frac{2\nu^2}{1-\nu}\right)",
         "linear": r"k_h=\frac{k\left(0{,}308+1{,}584\,d/l\right)z}{r\,l}\qquad r=d+2d\,\tan\beta", "matlock": r"k_h=\frac{n_h\,z}{d}",
         "csn": r"k_h=\frac{2\,E_{def}}{3\,d}\quad\mathrm{(coesivo)}\qquad k_h=\frac{n_h\,z}{d}\quad\mathrm{(granular)}",
         "vesic": r"k_h=\frac{0{,}65}{d}\sqrt[12]{\frac{E\,d^4}{E_p\,I_p}}\cdot\frac{E}{1-\nu^2}"}


def cap_horizontal(d, c, r, figs):
    h, s, mt, a = r["horizontal"]["cargas"], r["secao"], c["material"], c["armadura"]
    d.h(1, "Carga horizontal")
    d.h(2, "Modelo e esforços")
    d.p("A estaca é uma viga sobre molas horizontais (modelo de Winkler), calculada por elementos finitos, com nós nos limites das camadas e pelo menos 120 trechos. Em cada trecho o módulo de reação kh é constante. "
        + ("A profundidade z de kh conta a partir do terreno acabado, porque o solo escavado não confina a estaca. " if calculo.kh_do_acabado(c) else "") +
        f"Modelo de kh: {horizontal.MODELOS[c['modelo_kh']]}.")
    d.eq(r"E_p\,I_p\,\frac{d^4u}{dz^4}+k_h\,d\,u=0")
    d.eq(EQ_KH[c["modelo_kh"]])
    apoio = [t for t, k in (("ponta engastada", "base_engastada"), ("cabeça sem giro", "cabeca_sem_giro")) if c[k]]
    d.p("Condições de apoio: " + (" e ".join(apoio) if apoio else "cabeça e ponta livres, presas só pelo solo") + ".")
    d.tab(["Carga", "u máx. (mm)", "V máx. (kN)", "M máx. (kN·m)", "Profundidade de M (m)"], [[q["carga"], br(q["u"], 1), br(q["V"]), br(q["M"]), br(q["zM"])] for q in h],
          "Resultantes das direções x e y; profundidade a partir da cabeça da estaca.", "Deslocamentos e esforços")
    for e, t in (("x", "direção x (Hx, My)"), ("y", "direção y (Hy, Mx)")):
        d.img(figs.get("esf_" + e), f"Módulo de reação, deslocamento e esforços ao longo da estaca, {t}")
    if c["u_adm"]:
        for q in h:
            if "ok_u" in q:
                d.p(f"{q['carga']}: deslocamento de {br(q['u'], 1)} mm, contra o admissível de {br(c['u_adm'], 1)} mm: **{ok(q['ok_u'])}**.")
    d.h(2, "Seção de concreto armado")
    d.p("Flexão composta e cortante pela NBR 6118. No concreto, bloco retangular de tensões (17.2.2-e)" + f", αc = {br(concreto.bloco(mt['fck'], False, True)[1], 3)}" + (f", com o redutor ηc = (40/fck)^(1/3) = {br(concreto.eta_c(mt['fck']), 3)}, para concreto acima de 40 MPa (8.2.10.1)" if mt["fck"] > 40 else "") + (", com tensão de 0,9·αc·ηc·fcd porque a seção circular estreita para a borda comprimida" if s["tipo"] == "circular" else ", com tensão de αc·ηc·fcd; a seção quadrada é verificada na diagonal, a direção mais fraca, como no GEO5") + "; no aço, patamar em fyd. A resistência à flexão com N é tomada na reta que liga a origem ao ponto da carga (excentricidade constante).")
    d.eq(rf"f_{{cd}}=\frac{{{tx(mt['fck'], 0)}}}{{{tx(c['gama_c'])}}}={tx(mt['fck'] / c['gama_c'])}\ MPa\qquad f_{{yd}}=\frac{{{tx(mt['fyk'], 0)}}}{{{tx(c['gama_sa'])}}}={tx(mt['fyk'] / c['gama_sa'])}\ MPa")
    pj = [q for q in h if q["tipo"] == "design"]
    d.tab(["Carga", "NSd (kN)", "MSd (kN·m)", "NRd (kN)", "MRd (kN·m)", "Uso"], [[q["carga"], br(q["N"]), br(q["M"]), br(q["R_NM"][0]), br(q["R_NM"][1]), br(100 * q["uso_flexao"], 1) + " %"] for q in pj], titulo="Flexão composta")
    d.img(figs.get("armacao"), "Seção armada e diagrama de interação")
    q = pj[0]["cortante"]
    d.p("Cortante (NBR 6118, 17.4.2.2, modelo I), " + ("com o retângulo equivalente da seção circular, bw = 0,88·D" + (" − di" if s["di"] else "") + " e d = 0,80·D (é o que resulta dos relatórios do GEO5 em Circle pile shear, simplified method):" if s["tipo"] == "circular" else "com altura útil até o centro das barras tracionadas:"))
    d.eq(rf"V_{{Rd1}}=0{{,}}6\,f_{{ctd}}\,b_w\,d=0{{,}}6\cdot{tx(1000 * q['fctd'], 0)}\cdot{tx(q['bw'])}\cdot{tx(q['d'], 3)}={tx(q['VRd1'])}\ kN")
    d.eq(rf"V_{{Rd2}}=0{{,}}27\,\alpha_{{v2}}\,f_{{cd}}\,b_w\,d={tx(q['VRd2'])}\ kN")
    if q["asw"]:
        d.eq(rf"V_{{Rd3}}=V_{{Rd1}}+\frac{{A_{{sw}}}}{{s}}\,0{{,}}9\,d\,f_{{ywd}}={tx(q['VRd3'])}\ kN")
    d.tab(["Carga", "VSd (kN)", "VRd (kN)", "Uso"], [[x["carga"], br(x["V"]), br(x["cortante"]["VRd"]), br(100 * x["cortante"]["uso"], 1) + " %"] for x in pj], titulo="Cortante")
    t = max((x["taxa"] for x in pj), key=lambda t: t["min"])
    d.p(f"Taxa de armadura, limites de {concreto.TAXAS[a['taxa']]}: As = {br(t['As'])} cm², taxa de {br(100 * t['rho'], 3)} %, entre {br(100 * t['min'], 3)} % e {br(100 * t['max'], 1)} %: **{ok(all(x['taxa']['ok'] for x in pj))}**.")


def documento(c, r, figs, geo=None, comp=None, otim=None):
    d = Documento("Memória de cálculo de estaca isolada", c["nome"], {"autor": c["autor"], "obra": c["obra"], "data": time.strftime("%d/%m/%Y"), "natureza": c["nome"]})
    d.h(1, "Objetivo e resultado")
    d.p("Esta memória verifica uma estaca isolada à carga vertical, ao recalque, à carga horizontal e à resistência da seção de concreto armado.")
    lin, sf = [], c["verificacao"] == "SF"
    for q in r["ver_vertical"]:
        lin.append([f"{'Tração' if q['tracao'] else 'Compressão'}, {q['carga']}", ("FS = " + br(q["FS"])) if sf else f"Rd = {br(q['R'], 1)} kN", "≥ " + (br(q["exigido"]) if sf else br(abs(q["S"]), 1) + " kN"), ok(q["ok"])])
    for q in r["recalque"]["cargas"]:
        lin.append([f"Recalque, {q['carga']}", br(q["s"], 1) + " mm", f"≤ {br(c['slim'], 1)} mm", ok(q["ok"])])
    for q in r["horizontal"]["cargas"]:
        if "ok" in q:
            lin.append([f"Seção de concreto, {q['carga']}", br(100 * max(q["uso_flexao"], q["cortante"]["uso"]), 1) + " %", "≤ 100 % e taxa de armadura", ok(q["ok"])])
        if "ok_u" in q:
            lin.append([f"Deslocamento horizontal, {q['carga']}", br(q["u"], 1) + " mm", f"≤ {br(c['u_adm'], 1)} mm", ok(q["ok_u"])])
    d.tab(["Verificação", "Calculado", "Exigido", "Resultado"], lin, titulo="Resumo das verificações")
    d.p("**A estaca atende a todas as verificações.**" if r["ok"] else "**A estaca não atende a todas as verificações; ver os itens marcados na tabela.**")
    for a in r["avisos"]:
        d.p("**Aviso:** " + a)
    dados(d, c, r, figs)
    cap_vertical(d, c, r, figs)
    cap_recalque(d, c, r, figs)
    cap_horizontal(d, c, r, figs)
    if otim:
        d.h(1, "Otimizador")
        d.p(f"O otimizador calculou {otim['combinacoes']} estacas nas faixas informadas; {otim['passam']} passam em todas as verificações. As de menor volume de concreto estão na tabela.")
        cp = list(otim["campos"])
        d.tab([k + " (m)" for k in cp] + ["Volume (m³)", "FS", "Recalque (mm)", "Desl. (mm)", "Uso da seção"],
              [[br(a["geometria"][k]) for k in cp] + [br(a["volume"]), br(a["FS"]), br(a["s"], 1), br(a["u"], 1), br(100 * a["uso"], 0) + " %"] for a in otim["alternativas"]], titulo="Estacas de menor volume que atendem")
    if geo:
        d.h(1, "Conferência no GEO5")
        d.p("O mesmo caso foi calculado no GEO5 2024, módulo Pile. O programa preenche os quadros do GEO5, roda a análise e lê o relatório.")
        for k, leg in (("geometria", "Geometry"), ("cargas", "Load"), ("vertical", "Vertical cap."), ("recalque", "Settlement"), ("horizontal", "Horizontal cap.")):
            d.img(geo["fotos"].get(k), f"GEO5 Pile: quadro {leg}", "GEO5 2024, Fine")
        d.tab(["Grandeza", "Este cálculo", "GEO5", "Diferença"], [[x["nome"], br(x["app"], x["casas"]), br(x["geo5"], x["casas"]), br(x["dif"], 1) + " %"] for x in comp["linhas"]], comp["nota"], "Este cálculo × GEO5")
        d.p("**Os dois cálculos conferem dentro da tolerância.**" if comp["confere"] else "**Há diferença acima da tolerância: " + "; ".join(comp["fora"]) + ".**")
    usa = {"6118", "fine", "poulos"} | {"navfac": {"navfac"}, "tomlinson": {"tomlinson"}, "effective": set()}[c["metodo"]] \
        | {"linear": {"bowles"}, "csn": {"csn"}, "matlock": {"matlock"}, "vesic": {"vesic"}, "constant": set()}[c["modelo_kh"]]
    d.referencias([t for k, t in sorted(REFS.items(), key=lambda q: q[1].replace("Č", "C")) if k in usa])
    return d


def gerar(c, r, figs, pasta, geo=None, comp=None, otim=None, formatos=("pdf", "docx"), log=print):
    pasta = Path(pasta)
    d = documento(c, r, figs, geo, comp, otim)
    out = {"html": str(para_html(d, pasta / "memoria.html"))}
    if "pdf" in formatos:
        pdf, _ = para_pdf(para_latex(d, pasta / "latex", "memoria"), pasta / "memoria.html", log)
        if pdf:
            alvo = pasta / "memoria.pdf"
            alvo.write_bytes(Path(pdf).read_bytes())
            out["pdf"] = str(alvo)
    if "docx" in formatos:
        w = para_docx(d, pasta / "memoria.docx", log)
        if w:
            out["docx"] = str(w)
    return out
