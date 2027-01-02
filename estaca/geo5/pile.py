"""GEO5 Pile: leva o caso, calcula e lê o relatório.

1. Sheeting Check: File > Import > GEO5 XML (perfil_xml.py) e Edit > Copy data (o Pile não importa XML);
2. Pile: Edit > Paste data into new project (solos, camadas);
3. na tela: Settings (método, fatores de segurança), Modulus Kh, Soils, Load, Geometry, Material, GWT + subsoil;
4. Vertical cap., Settlement (módulos Es e slim) e Horizontal cap. (armadura);
5. File > Print document em texto; o programa confere que o relatório tem os dados do caso."""
from __future__ import annotations

import math
import re
import tempfile
import time
from pathlib import Path

from pywinauto.controls.hwndwrapper import InvalidWindowHandle

from . import driver as G
from . import trava
from .perfil_xml import gerar_xml

INPUT = {"Settings": 2, "Modulus Kh": 4, "Soils": 5, "Load": 7, "Geometry": 8, "Material": 9, "GWT + subsoil": 10}
ANALYSIS = {"Vertical cap.": 1, "Settlement": 2, "Horizontal cap.": 3}
SECAO = {"circular": 0, "pipe": 2, "square": 4}
KH = {"linear": 1, "constant": 2, "csn": 3, "vesic": 4, "matlock": 5}          # 0: input by distribution
TAXA = {"column": 0, "beam": 1}
CATALOGO = [10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90]


def _txt(c):
    return c.window_text().replace("&", "").replace("\xa0", " ").strip()


def mostrado(campo):
    """Valor que a caixa mostra: o texto fica na moldura em volta do controle."""
    try:
        return float(campo.parent().window_text().replace(".", "").replace(",", "."))
    except ValueError:
        return None


class Tela:
    def __init__(self, g):
        self.g, self.sub = g, None

    # -------------------------------------------------------------- janelas
    def janelas(self, classe=None):
        out = []
        for w in self.g._janelas():
            try:
                if w.is_visible() and w.handle != self.g.main.handle and w.class_name() != "TApplication" and classe in (None, w.class_name()):
                    out.append(w)
            except Exception:  # noqa: BLE001
                pass
        return out

    def espera(self, classe=None, t=45):
        t0 = time.time()
        while time.time() - t0 < t:
            w = self.janelas(classe)
            if w:
                time.sleep(0.5)
                return w[0]
            time.sleep(0.25)
        raise G.ErroGeo5(f"A janela {classe or ''} do Pile não abriu")

    def sumiu(self, classe, t=20):
        t0 = time.time()
        while time.time() - t0 < t:
            self.erro()
            if not self.janelas(classe):
                time.sleep(0.3)
                return
            time.sleep(0.25)
        raise G.ErroGeo5(f"A janela {classe} do Pile não fechou")

    def erro(self):
        for m in self.janelas("TMsgBox"):
            txt = " ".join(c.window_text() for c in m.descendants() if c.window_text()).strip()
            try:                                # o texto da mensagem é desenhado: guarda a imagem para o diagnóstico
                from .foto import foto
                foto(m.handle, Path(tempfile.gettempdir()) / "estaca_geo5_mensagem.png")
            except Exception:  # noqa: BLE001
                pass
            self.g._responder(m, ("OK",))
            raise G.ErroGeo5(f"O GEO5 recusou um valor: {txt[:300]}")

    # -------------------------------------------------------------- controles
    def ctrl(self, classe, em=None, ativos=True):
        em = em or self.sub
        for k in range(6):
            try:
                cs = [c for c in em.descendants() if c.class_name() == classe and c.is_visible() and (c.is_enabled() or not ativos)]
                return sorted(cs, key=lambda c: (c.rectangle().top // 8, c.rectangle().left))
            except InvalidWindowHandle:         # o GEO5 recria o quadro enquanto a lista é lida
                if k == 5:
                    raise
                time.sleep(0.4)

    def campos(self, em=None):
        return self.ctrl("TEnvTextInputControl", em)

    def listas(self, em=None):
        return self.ctrl("TEnvDropDown", em)

    def botao(self, texto, em=None, t=15):
        t0 = time.time()
        while time.time() - t0 < t:
            for c in self.ctrl("TEnvButton", em):
                if _txt(c) == texto:
                    return c
            time.sleep(0.3)
        raise G.ErroGeo5(f"Não achei o botão {texto} no Pile")

    def quadro(self, nome):
        menu, k = ("%i", INPUT[nome]) if nome in INPUT else ("%a", ANALYSIS[nome])
        for _ in range(3):
            if not self.g._menu([menu], self.g._popup_aberto):
                raise G.ErroGeo5(f"O menu do quadro {nome} não abriu")
            self.g.main.type_keys("{DOWN}" * k + "{ENTER}", set_foreground=True)
            t0 = time.time()
            while time.time() - t0 < 15:
                time.sleep(0.3)
                self.erro()
                try:
                    if nome == "Settings":      # este quadro não é TSubForm: reconhece pelos botões
                        if any("administrator" in _txt(c) for c in self.ctrl("TEnvButton", self.g.main)):
                            self.sub = self.g.main
                            time.sleep(0.5)
                            return
                        continue
                    for c in self.g.main.descendants():
                        if c.class_name().startswith("TSubForm") and c.is_visible() and _txt(c).startswith(nome):
                            time.sleep(0.5)
                            self.sub = c
                            return
                except InvalidWindowHandle:
                    continue
        raise G.ErroGeo5(f"O quadro {nome} do Pile não abriu")

    def lista(self, d, item):
        d.set_focus()
        time.sleep(0.2)
        for tecla in ["{HOME}"] + ["{DOWN}"] * item:       # uma por vez: com o PC ocupado o GEO5 perde teclas seguidas
            d.type_keys(tecla, set_foreground=False)
            time.sleep(0.25)
        time.sleep(0.6)

    def digitar(self, campo, v, casas=2):
        """Digita e relê a caixa: com o PC ocupado o GEO5 perde teclas e fica com o valor antigo."""
        x = None
        for k in range(4):
            campo.click()
            time.sleep(0.15)
            campo.type_keys("{HOME}+{END}{DEL}^a{BACKSPACE}" + f"{v:.{casas}f}".replace(".", ",") + "{TAB}", set_foreground=True)
            time.sleep(0.35)
            try:
                self.erro()
            except G.ErroGeo5:
                if k >= 1:
                    raise
                time.sleep(0.5)
                continue
            x = mostrado(campo)
            if x is not None and abs(x - round(v, casas)) < 0.6 * 10 ** -casas:
                return
        raise G.ErroGeo5(f"O GEO5 ficou com {x} num campo em que o app digitou {v:.{casas}f}")

    def marcar(self, texto, liga):
        """Marca a caixa e confere pela imagem dela: o GEO5 não informa o estado por mensagem, e o clique às vezes se perde."""
        c = next(c for c in self.ctrl("TEnvCheckBox") if texto in _txt(c))
        if not liga:
            return
        from .foto import foto
        caixa = lambda: foto(c.handle).convert("L").crop((0, 0, 18, c.rectangle().height())).tobytes()  # noqa: E731
        antes = caixa()                         # desmarcada: o quadro acabou de abrir num projeto novo
        for _ in range(4):
            c.click_input(coords=(8, c.rectangle().height() // 2))
            time.sleep(0.8)
            if sum(abs(a - b) > 60 for a, b in zip(antes, caixa())) > 8:
                return
        raise G.ErroGeo5(f"A caixa {texto} do Pile não ficou marcada")


# ------------------------------------------------------------------ preenchimento
def configurar(t, c):
    t.quadro("Settings")
    if c["metodo"] == "tomlinson":
        t.lista(t.listas(t.g.main)[1], 1)                                 # Analysis type: undrained
    t.botao("Edit", t.g.main).click()
    w = t.espera("TGeoDlgCalculationParams")
    t0 = time.time()
    while len(t.listas(w)) < 5 and time.time() - t0 < 30:
        time.sleep(0.3)
    if c["metodo"] == "tomlinson":
        t.lista(t.listas(w)[2], 0)
    else:
        t.lista(t.listas(w)[1], {"effective": 1, "navfac": 2}[c["metodo"]])
    if c["verificacao"] == "SF":
        t.lista(t.listas(w)[0], 0)
        a, b = t.campos(w)[:2]
        t.digitar(a, c["SFcp"])
        t.digitar(b, c["SFtp"])
    else:                                       # γmφ, γmc, γmγ (solo sem redução), γs, γb, γt, γst
        t.lista(t.listas(w)[0], 1)
        for campo, v in zip(t.campos(w), (1, 1, 1, c["gama_s"], c["gama_b"], 1, c["gama_st"])):
            t.digitar(campo, v)
    t.botao("OK", w).click()
    t.sumiu("TGeoDlgCalculationParams")


def _parte(t, w, prefixo, menos=()):
    for c in w.descendants():
        n = c.class_name()
        if n.startswith(prefixo) and n not in menos and c.is_visible():
            return c
    raise G.ErroGeo5(f"A janela do solo do Pile não tem {prefixo}")


def solo(t, i, cm, c):
    """Janela Edit soil parameters do solo i (1, 2, ...), que é o da camada i."""
    grade = t.ctrl("TEnvSelectionGrid")[0]
    for _ in range(4):
        grade.click_input(coords=(120, 10 + 19 * i))
        time.sleep(0.5)
        grade.double_click_input(coords=(120, 10 + 19 * i))
        try:
            w = t.espera("TG5SoilDlgSoil", 8)
            break
        except G.ErroGeo5:
            continue
    else:
        raise G.ErroGeo5("A janela do solo do Pile não abriu")
    b = t.campos(_parte(t, w, "TG5SoilFrameBasic"))
    t.digitar(b[0], cm["gamma"])
    t.digitar(b[1], cm["nu"])
    SRM = "TG5SoilFramePilesSRM"
    met = lambda: _parte(t, w, "TG5SoilFramePiles", (SRM,))  # noqa: E731
    if c["metodo"] == "navfac" and cm["drenado"]:
        t.lista(t.listas(met())[0], 1)
        t.lista(t.listas(met())[1], 0 if cm["delta"] is not None else 1)
        t.lista(t.listas(met())[2], 0 if cm["K"] is not None else 1)
        v = [cm["phi"]] + [cm[k] for k in ("delta", "K") if cm[k] is not None]
    elif c["metodo"] == "navfac":
        t.lista(t.listas(met())[0], 0)
        v = [cm["cu"], cm["alfa"]]
    elif c["metodo"] == "tomlinson":
        t.lista(t.listas(met())[0], 0)
        v = [cm["cu"], cm["alfa"]]
    else:
        v = [cm["beta_p"]]
    cs = t.campos(met())
    if len(cs) != len(v):
        raise G.ErroGeo5(f"A janela do solo tem {len(cs)} campos do método e o app esperava {len(v)}")
    for campo, x in zip(cs, v):
        t.digitar(campo, x)
    t.digitar(t.campos(_parte(t, w, "TG5SoilFrameSettlement"))[0], cm["Eoed"])
    t.digitar(t.campos(_parte(t, w, "TG5SoilFrameUplift"))[0], cm["gamma_sat"])
    srm(t, _parte(t, w, SRM), cm, c["modelo_kh"])
    t.botao("OK", w).click()
    t.sumiu("TG5SoilDlgSoil")


def srm(t, q, cm, kh):
    if kh == "csn":
        t.lista(t.listas(q)[0], 0 if cm["coesivo"] else 1)
        v = [] if cm["coesivo"] else [cm["nh"]]
    else:
        v = {"constant": ["beta"], "linear": ["k", "beta"], "matlock": ["nh"], "vesic": ["E"]}[kh]
        v = [cm[k] for k in v]
    for campo, x in zip(t.campos(q), v):
        t.digitar(campo, x)


def cargas(t, c):
    t.quadro("Load")
    if c["peso_proprio"]:
        t.marcar("self weight", True)
    t.botao("Add").click()
    w = t.espera("TSEDZ_Dlg_1_Zatizeni")
    for q in c["cargas"]:
        nome, *cs = t.campos(w)
        nome.click()
        nome.type_keys("^a{BACKSPACE}")
        nome.type_keys(G._escapar(q["nome"]).replace(" ", "{SPACE}") + "{TAB}")
        for campo, k in zip(cs, ("N", "Mx", "My", "Hx", "Hy")):
            t.digitar(campo, q[k])
        next(r for r in t.ctrl("TEnvRadioButton", w) if _txt(r) == q["tipo"]).click()
        time.sleep(0.4)
        t.botao("Add", w).click()
        time.sleep(0.9)
        t.erro()
    t.botao("Cancel", w).click()
    t.sumiu("TSEDZ_Dlg_1_Zatizeni")


def geometria(t, g):
    t.quadro("Geometry")
    if g["secao"] != "circular":
        t.lista(t.listas()[0], SECAO[g["secao"]])
    if g["secao"] != "square":
        t.lista(t.listas()[-1], 1 if g["tecnologia"] == "cravada" else 0)
    v = {"circular": ["d", "l"], "square": ["a", "l"], "pipe": ["d", "l", "t", "c_base"]}[g["secao"]] + ["h", "hz", "eta_g"]
    cs = t.campos()
    falta = []
    for campo, k in zip(cs, v):
        x, casas = (g[k] * 1000, 1) if k == "t" else (g[k], 2)
        try:
            t.digitar(campo, x, casas)
        except G.ErroGeo5:                      # recusado com as outras medidas ainda antigas: tenta de novo no fim
            falta.append((campo, x, casas))
    for a in falta:
        t.digitar(*a)


def material(t, c):
    m = c["material"]
    t.quadro("Material")
    t.digitar(t.campos()[0], m["gamma"])
    if round(m["fck"]) != 20 and m["fck"] in CATALOGO:
        b = sorted([x for x in t.ctrl("TEnvButton") if _txt(x) == "Catalog"], key=lambda x: x.rectangle().left)
        b[0].click()
        w = t.espera("TFmDlgMaterialDb")
        t.lista(t.ctrl("TEnvListBox", w)[0], CATALOGO.index(m["fck"]))
        t.botao("OK", w).click()
        t.sumiu("TFmDlgMaterialDb")


def agua(t, c):
    if c["na"] >= 999 and c.get("is_") is None:
        return
    t.quadro("GWT + subsoil")
    for texto, v in (("Ground water", c["na"] if c["na"] < 999 else None), ("Incompressible", c.get("is_"))):
        if v is None:
            continue
        antes = {x.handle for x in t.campos()}
        t.marcar(texto, True)
        novo = [x for x in t.campos() if x.handle not in antes]
        if not novo:
            raise G.ErroGeo5(f"O campo de {texto} do Pile não abriu")
        t.digitar(novo[0], v)


def vertical(t, c):
    t.quadro("Vertical cap.")
    if c["metodo"] == "navfac":
        t.digitar(t.campos()[0], c["kdc"])
        for k, nome in ((1, "Nq"), (2, "Nc")):
            if c[nome] is not None:
                antes = {x.handle for x in t.campos()}
                t.lista(t.listas()[k], 1)
                t.digitar([x for x in t.campos() if x.handle not in antes][0], c[nome])
    elif c["metodo"] == "effective":
        t.digitar(t.campos()[0], c["Np"])


def modulos(t, valores):
    """Es de cada camada atravessada pela estaca, de cima para baixo (janela Edit Es, com OK + para a seguinte)."""
    next(b for b in t.ctrl("TEnvButton") if _txt(b).startswith("Edit E")).click()
    w = t.espera("TPilotyZ_Dlg_1_Editace")
    for i, v in enumerate(valores):
        t.digitar(t.campos(w)[0], v)
        if i == len(valores) - 1:
            t.botao("OK", w).click()
        else:
            max((b for b in t.ctrl("TEnvButton", w) if _txt(b).startswith("OK +")), key=lambda b: b.rectangle().left).click()
            time.sleep(0.8)
    t.sumiu("TPilotyZ_Dlg_1_Editace")


def recalque(t, c):
    g = c["geometria"]
    t.quadro("Settlement")
    fim = g["hz"] - g["h"] + g["l"]
    modulos(t, [cm["Es"] for cm in c["camadas"] if cm["z_base"] > g["hz"] + 1e-6 and cm["z_topo"] < fim - 1e-6])
    t.digitar(t.campos()[0], c["slim"], 1)


def cargas_geo5(c):
    """O GEO5 só aceita a cabeça sem giro com deslocamento imposto (Displacement load), sem força. Com força, o app manda junto o
    momento de engastamento que ele mesmo calculou: no GEO5 a cabeça tem de sair com giro zero, e é isso que se confere."""
    if not c["cabeca_sem_giro"]:
        return c["cargas"]
    from .. import calculo
    r = {q["carga"]: q for q in calculo.calcular(c, como_geo5=True)["horizontal"]["cargas"]}
    return [{**q, "My": round(-r[q["nome"]]["x"]["M"][0], 2) + 0.0, "Mx": round(r[q["nome"]]["y"]["M"][0], 2) + 0.0} for q in c["cargas"]]


def horizontal(t, c):
    a, quad = c["armadura"], c["geometria"]["secao"] == "square"
    t.quadro("Horizontal cap.")
    if c["base_engastada"]:
        t.marcar("Fixed at pile base", True)
    if c["geometria"]["secao"] == "pipe":           # o GEO5 não verifica a armadura do tubo
        return
    if a["estribo_fi"] and a["estribo_s"]:
        t.marcar("Shear reinforcement", True)
    t.lista(t.listas()[-1], TAXA[a["taxa"]])
    x0 = min(x.rectangle().left for x in t.ctrl("TEnvCheckBox") if "Pile reinforcement" in _txt(x))
    dirr = min(x.rectangle().left for x in t.ctrl("TEnvCheckBox") if "Shear reinforcement" in _txt(x))
    campos = [x for x in t.campos() if x.rectangle().left > x0]
    esq = sorted((x for x in campos if x.rectangle().left < dirr), key=lambda x: x.rectangle().top)
    v = ((a["cob"], 1), (a["fi_canto"], 1), (a["fi"], 1), (a["n_lado"], 2)) if quad else ((a["n"], 2), (a["cob"], 1), (a["fi"], 1))
    if quad:                                        # n2 primeiro: com as barras padrão, o cobrimento novo pode ser recusado
        esq, v = esq[3::-1], v[::-1]
    for campo, (x, casas) in zip(esq, v):
        t.digitar(campo, x, casas)
    if a["estribo_fi"] and a["estribo_s"]:
        for campo, x in zip(sorted((x for x in campos if x.rectangle().left >= dirr), key=lambda x: x.rectangle().top), (a["estribo_fi"], a["estribo_s"])):
            t.digitar(campo, x, 1)


def preencher(g, c, log=lambda *_: None):
    t = Tela(g)
    log("GEO5 Pile: configurações, solos, carga e geometria")
    configurar(t, c)
    if c["modelo_kh"] != "constant":
        t.quadro("Modulus Kh")
        t.lista(t.listas()[0], KH[c["modelo_kh"]])
    t.quadro("Soils")
    for i, cm in enumerate(c["camadas"], 1):
        solo(t, i, cm, c)
    cargas(t, c)
    geometria(t, c["geometria"])
    material(t, c)
    agua(t, c)
    return t


def perfil(c, destino):
    """O Sheeting Check só leva nome, pesos e módulos; o resto é preenchido no Pile."""
    cam = [{**cm, "phi": 30.0, "c": 0.0, "delta": 0.0, "Eoed": cm["Eoed"] * 1000} for cm in c["camadas"]]
    return gerar_xml({"camadas": cam, "q": 0.0, "h1": 1e3, "h2": 1e3}, 20.0, destino)


def rodar(c, destino, pasta_exe=None, log=print):
    """c: caso normalizado. Devolve os resultados lidos do relatório."""
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=True)
    c = {**c, "cargas": cargas_geo5(c)}
    if c["geometria"]["secao"] not in SECAO:
        raise G.ErroGeo5("Esta seção de estaca ainda não é levada ao GEO5 pelo app")
    b = c["geometria"].get("d") or c["geometria"].get("a")
    if not 0.15 <= b <= 6:
        raise G.ErroGeo5("O GEO5 só aceita estaca com diâmetro ou lado de 0,15 m a 6,00 m")
    xml = perfil(c, destino / "perfil_entrada.xml")
    pasta = {"pasta": pasta_exe} if pasta_exe else {}
    with trava.usar(log):
        sc = G.Geo5("sheeting_check", log=log, **pasta)
        try:
            sc.abrir()
            sc.importar_xml(xml)
            sc.copiar_dados()
        finally:
            sc.fechar()
        g, fotos = G.Geo5("pile", log=log, **pasta), {}

        def foto(nome):
            try:
                from .foto import foto as tirar
                arq = destino / f"geo5_{nome}.png"
                im = tirar(g.main.handle)
                im.crop((8, 8, im.width - 8, im.height - 8)).save(arq)
                fotos[nome] = str(arq)
            except Exception as e:  # noqa: BLE001
                log(f"  (print {nome} não saiu: {e})")
        try:
            g.abrir()
            g.colar_dados_novo()
            t = preencher(g, c, log)
            t.quadro("Load")
            foto("cargas")
            t.quadro("Geometry")
            foto("geometria")
            log("GEO5 Pile: análises vertical, recalque e horizontal")
            vertical(t, c)
            foto("vertical")
            recalque(t, c)
            foto("recalque")
            horizontal(t, c)
            foto("horizontal")
            arq = g.exportar_relatorio(destino / "pile_relatorio.txt")
            try:
                g.salvar_como(destino / "pile.gpi")
            except Exception as e:  # noqa: BLE001
                log(f"  (projeto do Pile não salvo: {e})")
        except Exception:
            foto("erro")
            raise
        finally:
            g.fechar()
    txt = G.ler_relatorio(arq)
    r = ler(txt)
    r["fotos"], r["relatorio"] = fotos, str(arq)
    conferir_entrada(c, r)
    return r


# ------------------------------------------------------------------ relatório
def _f(x):
    x = x.strip().replace(" ", "")
    return float(x.replace(",", ".")) if x not in ("", "-") else None


def _v(rot, txt):
    m = re.search(rot + r"\s*=\s*(-?[\d.,]+(?:E[+-]\d+)?)", txt)
    return _f(m.group(1)) if m else None


def _tabela(txt, inicio):
    """Linhas numeradas depois do cabeçalho que contém 'inicio'."""
    i = txt.find(inicio)
    out = []
    if i < 0:
        return out
    for ln in txt[i:].splitlines()[1:]:
        c = ln.split("\t")
        if c[0].strip().isdigit():
            out.append([x.strip() for x in c])
        elif out:
            break
    return out


def ler(txt, completo=True):
    r = {"solos": {}, "cargas": [], "txt": txt}
    for tab in _tabela(txt, "No.\tName\tPattern\tγ\tν"):
        r["solos"][tab[1]] = {"gamma": _f(tab[3]), "nu": _f(tab[4])}
    for tab in _tabela(txt, "No.\tName\tPattern\tEoed"):
        r["solos"].setdefault(tab[1], {}).update(Eoed=_f(tab[3]), gamma_sat=_f(tab[5]))
    r["Es"] = [_f(t[3]) for t in _tabela(txt, "Layer\tOrigin\tEnd\tEs")]
    for ln in txt.splitlines():
        m = re.match(r"\d+\tYes\t[^\t]*\t([^\t]+)\t(Design|Service)\t(.+)", ln)
        if m:
            r["cargas"].append({"nome": m.group(1).strip(), "tipo": m.group(2).lower(), **dict(zip(("N", "Mx", "My", "Hx", "Hy"), map(_f, m.group(3).split("\t"))))})
    r.update(A=_v(r"Area\tA", txt), I=_v(r"Moment of inertia\tI", txt), l=_v(r"Length\tl", txt), h=_v(r"Off ground height\th", txt),
             hz=_v(r"Depth of finished grade\thz", txt), Ecm=_v(r"Elasticity modulus\tEcm", txt), fck=_v(r"Cylinder compressive strength\tfck", txt),
             Rs=_v(r"(?:Pile skin bearing capacity\tRs|Pile tensile resistance\tRsdt)", txt), Rb=_v(r"Pile base bearing capacity\tRb", txt), Rc=_v(r"Pile bearing capacity\tRc", txt),
             Vd=_v(r"(?:Ultimate vertical force|Maximum vertical force)[^\n=]*", txt), Nq=_v(r"\tNq", txt), Nc=_v(r"\tNc", txt), FS=None)
    for k, tit in (("comp", "Verification of compressive pile"), ("trac", "Verification of tensile pile")):
        i = txt.find(tit)
        bl = txt[i:].split("Pile compressive resistance is" if k == "comp" else "Pile tensile resistance is")[0] if i >= 0 else ""
        r["ver_" + k] = {"R": _v(r"\t(?:Rc|Rsdt|Rcd|Rtd)", bl), "V": _v(r"\tVd", bl), "wp": _v(r"\twp", bl), "FS": _v(r"\nSafety factor", bl)} if bl else None
    p = txt.find("Analysis of load settlement curve - partial results")
    q = txt[p:] if p >= 0 else ""
    r["poulos"] = {k: _v(r"\t" + k, q) for k in ("Ck", "Cv", "Cb", "β0", "β", "I0", "Rk", "Rh", "Rb", "Rv")} if q else {}
    r.update(Ryu=_v(r"\tRyu", q), sy=_v(r"\tsy", q), R25=_v(r"Total resistance\tRc", q), slim=_v(r"\tslim", q))
    m = re.search(r"[Ss]ettlement for (?:maximum )?service load[^\n]*?is ([\d.,]+)\s*mm", q)
    r["recalque_servico"] = _f(m.group(1).rstrip(".,")) if m else None
    i = txt.find("Pile displacements and internal forces")
    linhas = []
    if i >= 0:
        for ln in txt[i:].splitlines()[1:]:
            c = ln.split("\t")
            if len(c) >= 7 and re.fullmatch(r"\s*[\d.,]+\s*", c[0]):
                linhas.append([_f(x) for x in c[:7]])
            elif linhas:
                break
    r["curva"] = linhas
    r.update(u0=_v(r"Pile head displacement", txt), umax=_v(r"Max\. pile displacement", txt), Vmax=_v(r"Max\. shear force", txt), Mmax=_v(r"Maximum moment", txt),
             NRd=_v(r"NRd", txt), MRd=_v(r"MRd", txt), VRd=_v(r"VRd", txt))
    m = re.search(r"Reinforcement ratio\s+ρ = ([\d.,]+) % [><=]+ ([\d.,]+) %", txt)
    r["rho"], r["rho_min"] = (_f(m.group(1)), _f(m.group(2))) if m else (None, None)
    r["giro0"] = linhas[0][3] if linhas else None
    if completo and (r["Rs"] is None or r["Ryu"] is None or not r["curva"]):
        raise G.ErroGeo5("O relatório do Pile veio incompleto (faltam as análises vertical, de recalque ou horizontal)")
    return r


def conferir_entrada(c, r):
    """O relatório tem de ser do caso (se uma tecla se perder, o GEO5 fica com outro valor)."""
    ruim, g = [], c["geometria"]
    igual = lambda a, b, tol=0.0101: a is not None and abs(a - b) <= tol  # noqa: E731
    if sorted(r["solos"]) != sorted(cm["nome"] for cm in c["camadas"]):
        ruim.append(f"solos {sorted(r['solos'])}")
    else:
        for cm in c["camadas"]:
            ruim += [f"{k} de {cm['nome']}" for k in ("gamma", "nu", "Eoed", "gamma_sat") if not igual(r["solos"][cm["nome"]].get(k), cm[k])]
    for k in ("l", "h", "hz"):
        if not igual(r[k], g[k]):
            ruim.append(k)
    if len(r["cargas"]) != len(c["cargas"]):
        ruim.append("número de cargas")
    else:
        ruim += [f"carga {q['nome']}" for q, x in zip(c["cargas"], r["cargas"]) if any(not igual(x[k], q[k]) for k in ("N", "Mx", "My", "Hx", "Hy")) or x["tipo"] != q["tipo"]]
    if not math.isclose(r["fck"] or 0, c["material"]["fck"], abs_tol=0.02):
        ruim.append("fck")
    if ruim:
        raise G.ErroGeo5("O Pile não recebeu os dados do caso (" + "; ".join(ruim) + "). Rode de novo sem usar o teclado e o mouse.")
