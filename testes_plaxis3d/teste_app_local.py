# -*- coding: utf-8 -*-
"""App local de ponta a ponta com o plxscripting FALSO: modelos constitutivos, servidor e tela (se houver Playwright).
Números do Output inventados; testa o fluxo e os comandos enviados, não o PLAXIS."""
import json
import os
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "testes_plaxis3d" / "fakes"), str(RAIZ)]
import plxscripting.easy as F  # noqa: E402
from estaca.plaxis3d import api, contrato_locacao as CL, entrada as E, modelo as M, servidor as S  # noqa: E402

api.donos_da_porta = lambda p: ["C:\\Plaxis3DInput.exe" if p == 10000 else "C:\\Plaxis3DOutput.exe"]      # PLAXIS falso

falhas = []


def checar(cond, msg):
    print(("ok    " if cond else "FALHA ") + msg)
    if not cond:
        falhas.append(msg)


BASE = {"espessura": 5.0, "gamma_unsat": 17.0, "gamma_sat": 19.0, "qs": 40.0, "qb": 2000.0}
VAL = {
    "MC": dict(E=2e4, nu=.3, c=5.0, phi=30.0, psi=0.0), "LE": dict(E=2e4, nu=.3),
    "HS": dict(E50=4e4, Eoed=4e4, Eur=12e4, m=.5, nu_ur=.2, pref=100.0, c=1.0, phi=35.0, psi=5.0, OCR=1.0),
    "HSsmall": dict(E50=4e4, Eoed=4e4, Eur=12e4, m=.5, nu_ur=.2, pref=100.0, c=1.0, phi=35.0, psi=5.0, G0=12e4, gamma07=2e-4, OCR=2.0),
    "SS": dict(lambda_mod=.1, kappa_mod=.02, nu_ur=.15, c=1.0, phi=25.0, psi=0.0, OCR=1.5),
    "MCC": {"lambda": .1, "kappa": .02, "M": 1.2, "nu_ur": .2, "e_init": 1.0, "phi_inter": 25.0, "OCR": 1.0},
}
camadas = [dict(BASE, nome="Camada", modelo=m, drenagem="UA" if m == "SS" else "D", **v) for m, v in VAL.items()]
checar(set(VAL) == set(CL.MODELOS_SOLO), "todos os modelos no teste")
checar(all(k in M.ATRIBUTOS for m in CL.MODELOS_SOLO.values() for k in m["campos"]), "todo parâmetro tem atributo do PLAXIS")
for c in camadas:
    checar(not CL.problemas_camada(c), f"{c['modelo']}: valores aceitos")
for m, k, v in (("HS", "Eur", 3e4), ("HSsmall", "G0", 1e4), ("SS", "kappa_mod", .2), ("MCC", "lambda", .01), ("HS", "OCR", .5), ("HS", "m", 2)):
    checar(CL.problemas_camada(dict(BASE, nome="x", modelo=m, **dict(VAL[m], **{k: v}))), f"{m} com {k} = {v}: recusado")

L = json.load(open(RAIZ / "exemplos" / "plaxis3d" / "locacao_exemplo_plaxis3d.json", encoding="utf-8"))
L["solo"] = {"nivel_agua": -2.0, "camadas": camadas}
L["dominio_sugerido"]["profundidade"] = 40

tmp = tempfile.TemporaryDirectory()
S.RESULTADOS = Path(tmp.name) / "resultados"
S.RESULTADOS.mkdir()
os.environ.pop("PLAXIS_PASSWORD", None)
srv, porta, trab = S.criar(18770)
threading.Thread(target=srv.serve_forever, daemon=True).start()
U = f"http://127.0.0.1:{porta}"


def req(rota, corpo=None, chave=None, host=None):
    r = urllib.request.Request(U + rota, data=json.dumps(corpo).encode() if corpo is not None else None)
    if chave:
        r.add_header("X-Chave", chave)
    if host:
        r.add_header("Host", host)
    try:
        with urllib.request.urlopen(r, timeout=10) as x:
            t = x.read().decode("utf-8")
            return x.status, (json.loads(t) if "json" in x.headers["Content-Type"] else t)
    except urllib.error.HTTPError as e:
        return e.code, None


chave = req("/")[1].split('__LOCAL__ = "')[1].split('"')[0]
checar(req("/api/rodar", {"contrato": L, "senha": "x"})[0] == 403 and not F.LOG, "sem a chave da página: não roda")
checar(req("/", host="site-malicioso.com")[0] == 403, "endereço de outro site: não entrega a página")
checar(req("/resultados/..%2F..%2Fetc%2Fpasswd")[0] == 404 and req("/api/caso?id=..%2F..", chave=chave)[0] == 404, "não lê fora da pasta de resultados")
sem = dict(L)
sem.pop("solo")
checar("falta o solo" in req("/api/rodar", {"contrato": sem, "senha": "x"}, chave)[1]["erro"], "sem solo: recusa")
checar("senha" in req("/api/rodar", {"contrato": L}, chave)[1]["erro"], "sem senha: pede a senha")

# Abrir o PLAXIS 3D aceita a senha das mesmas fontes que Rodar (o executável é falso e nada é aberto)
exe = Path(tmp.name) / "Plaxis3DInput.exe"
exe.touch()
abertos, abrir0, arq0, donos0 = [], S.abrir_independente, S.arquivo_senha, api.donos_da_porta
S.abrir_independente, S.arquivo_senha, api.donos_da_porta = abertos.append, lambda: None, lambda p: []


def abrir(**k):
    """Devolve (resposta, tem_senha mostrado na tela, senha passada ao PLAXIS) e esquece a senha."""
    abertos.clear()
    tem = req("/api/info", chave=chave)[1]["tem_senha"]
    q = req("/api/abrir_plaxis", {"exe": str(exe), "porta": 10010, **k}, chave)[1]
    trab.senha = None
    return q, tem, abertos[0][2].split("=", 1)[1] if abertos else None


q, tem, usada = abrir()
checar("digite a senha" in q["erro"] and not tem and usada is None, "abrir sem senha nenhuma: pede a senha e não abre")
S.arquivo_senha = lambda: "do_arquivo"
q, tem, usada = abrir()
checar(q == {"ok": True} and tem and usada == "do_arquivo" and abertos[0][1] == "--AppServerPort=10010", "abrir com o arquivo de senha: usa a já informada")
os.environ["PLAXIS_PASSWORD"] = "da_variavel"
q, tem, usada = abrir()
checar(q == {"ok": True} and tem and usada == "da_variavel", "abrir com PLAXIS_PASSWORD: usa a já informada")
trab.senha = "de_antes"
checar(abrir()[2] == "de_antes", "abrir depois de rodar: usa a senha daquela vez")
trab.senha = "de_antes"
checar(abrir(senha="digitada")[2] == "digitada", "a senha digitada na tela vale sobre as outras")
del os.environ["PLAXIS_PASSWORD"]
S.abrir_independente, S.arquivo_senha, api.donos_da_porta = abrir0, arq0, donos0
checar("Soft Soil, Undrained A" in req("/api/conferir", {"contrato": L}, chave)[1]["resumo"], "conferência lista os modelos")


def espera():
    for _ in range(300):
        e = req("/api/estado", chave=chave)[1]
        if not e["rodando"]:
            return e
        time.sleep(.1)
    raise RuntimeError("não terminou")


r = req("/api/rodar", {"contrato": L, "senha": "segredo123"}, chave)[1]
e = espera()
res = req("/api/caso?id=" + r["id"], chave=chave)[1]
checar(res["ok"] and res["curva"] and all(res["N"].values()) and len(res["resumo"]) == 6, f"montou, calculou e leu ({res['erro']})")
sets = {}
for x in F.LOG:
    if x[0] == "set":
        sets.setdefault(x[1], {})[x[2]] = x[3]
sm = [v for k, v in sets.items() if k.startswith("SoilMat")]
checar([s["SoilModel"] for s in sm] == [CL.MODELOS_SOLO[m]["numero"] for m in VAL], "SoilModel certo em cada camada")
hs = sm[list(VAL).index("HS")]
checar((hs["E50Ref"], hs["EOedRef"], hs["EURRef"], hs["PowerM"], hs["pRef"]) == (4e4, 4e4, 12e4, .5, 100.0) and "ERef" not in hs, "Hardening Soil com os atributos do SoilTest")
checar(sm[3]["G0Ref"] == 12e4 and sm[3]["OCR"] == 2 and sm[4]["lambdaModified"] == .1 and sm[4]["DrainageType"] == "Undrained A" and sm[5]["PhiInter"] == 25, "HS small, Soft Soil e Cam-Clay")
checar(len({s["Identification"] for s in sm}) == 6, "camadas de mesmo nome viram materiais de nomes diferentes")
textos = "".join(p.read_text(encoding="utf-8", errors="ignore") for p in S.RESULTADOS.rglob("*") if p.suffix in (".json", ".csv"))
checar("segredo123" not in textos and "segredo123" not in json.dumps(e), "senha não vai para arquivo nem log")
r2 = req("/api/rodar", {"contrato": L}, chave)[1]
espera()
checar(r2["id"] == r["id"] + "_2", "rodar de novo não apaga o resultado anterior")

# ruptura antes do fim: ainda assim entrega a curva
fase_ini = F.Phase.__init__
F.Phase.__init__ = lambda self, nome: (fase_ini(self, nome), self._p.__setitem__("LogInfo", F.Valor(101)))[0]
r3 = req("/api/rodar", {"contrato": L}, chave)[1]
espera()
res3 = req("/api/caso?id=" + r3["id"], chave=chave)[1]
checar(not res3["ok"] and res3["curva"], "cálculo que não chega ao fim: avisa e mostra a curva até ali")

# o mesmo, com calculate() levantando erro na ruptura
calc_ini = F.Input.calculate
def calc_erro(self):
    raise RuntimeError("calculation failed")
F.Input.calculate = calc_erro
r4 = req("/api/rodar", {"contrato": L}, chave)[1]
espera()
res4 = req("/api/caso?id=" + r4["id"], chave=chave)[1]
checar(not res4["ok"] and res4["curva"], "calculate() com erro na ruptura: ainda mostra a curva até ali")
F.Phase.__init__ = fase_ini
r5 = req("/api/rodar", {"contrato": L}, chave)[1]
e5 = espera()
info5 = json.loads((S.RESULTADOS / r5["id"] / "modelo_info.json").read_text(encoding="utf-8"))
checar(not info5["ok"] and "calculation failed" in info5["erro"], "calculate() com erro e nenhuma fase parada: não dá como calculado")
F.Input.calculate = calc_ini
F.Phase.__init__ = fase_ini
con = S.api.conectar
S.api.conectar = lambda *a: (_ for _ in ()).throw(ConnectionRefusedError("x"))
req("/api/rodar", {"contrato": L}, chave)
checar("não conectei" in espera()["erro"], "PLAXIS fechado: mensagem clara")
S.api.conectar = con

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("(Playwright não instalado: tela não testada)")
else:
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH", "/usr/bin/google-chrome"), args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": 1400, "height": 900})
        erros = []
        pg.on("pageerror", lambda x: erros.append(str(x)))
        pg.goto(U)
        pg.evaluate("c => __app.carregarContrato(c)", L)
        pg.click("#tabs button[data-t=exp]")
        pg.fill("#projNome", "Obra teste")
        pg.fill("#plxSenha", "x")
        antes = len(F.LOG)
        pg.click("#plxRodar")
        pg.wait_for_selector("#plxConfirma:visible")
        checar(len(F.LOG) == antes, "pede confirmação antes de fechar o projeto aberto")
        pg.click("#plxSim")
        pg.wait_for_selector("#gCurva", timeout=20000)
        checar(pg.locator("#res tbody tr").count() == 6 and "Obra_teste" in pg.inner_text("#res h2"), "resultados na tela")
        pg.click("#res tbody tr[data-e=E5]")
        checar(pg.input_value("#selCurva") == "E5" and pg.input_value("#selNormal") == "E5", "clicar na estaca troca os dois gráficos")
        pg.hover("#gCurva svg")
        bx, bd = pg.locator("#gCurva circle").bounding_box(), pg.locator("#gCurva .dica").bounding_box()
        checar("kN" in pg.inner_text("#gCurva .dica") and abs(bx["y"] - bd["y"]) < 60, "dica com o valor junto do ponto")
        certo = req("/api/caso?id=" + r["id"], chave=chave)[1]
        checar(certo["ok"] and pg.locator("#incompleto").count() == 0, "resultado completo não aparece como incompleto")
        pg.evaluate("r => mostrarResultado(r)", {**certo, "ok": False, "incompleto": True, "erro": "não trouxe a força normal"})
        checar("Resultado incompleto" in pg.inner_text("#incompleto") and "força normal" in pg.inner_text("#incompleto"), "tela mostra o resultado incompleto")
        cortada = {k: v for k, v in certo.items() if k != "incompleto"}
        cortada["curva"] = [c for c in certo["curva"] if c["SumMstage"] < .6]
        pg.evaluate("r => mostrarResultado(r)", cortada)
        checar(pg.locator("#incompleto").count() == 1, "rodada antiga com a curva cortada também aparece como incompleta")
        pg.evaluate("r => mostrarResultado(r)", certo)
        n = pg.evaluate("__app.S.elementos.length")
        pg.evaluate("document.activeElement.blur()")
        pg.keyboard.press("Delete")
        checar(pg.evaluate("__app.S.elementos.length") == n, "atalhos da planta desligados com os resultados na frente")
        pg.click("[data-fechar]")
        pg.select_option("#plxCasos", r3["id"])
        pg.wait_for_selector("#res .erro")
        checar("não chegou ao fim" in pg.inner_text("#res .erro"), "abre resultado anterior e explica a parada")
        # locação só com estacas
        pg.click("[data-fechar]")
        for aba in ("el", "dxf", "tab", "solo", "exp"):
            pg.click(f"#tabs button[data-t={aba}]")
            checar("sapata" not in pg.inner_text("body").lower(), f"aba {aba}: nada de sapata na tela")
        js = pg.evaluate("Object.fromEntries(Object.entries(__app.MODELOS_SOLO).map(([k, m]) => [k, [m.nome, m.campos]]))")
        checar(js == {k: [m["nome"], list(m["campos"])] for k, m in CL.MODELOS_SOLO.items()}, "modelos de solo iguais na tela e no Python")
        misto = dict(L, sapatas=[{"nome": "S1", "x": 0, "y": 0, "cz": -1, "L": 2, "W": 2, "d": 0.5}])
        r = pg.evaluate("c => __app.carregarContrato(c)", misto)
        c = pg.evaluate("__app.contrato()")
        checar(r == {"n": 6, "sapatas": 1} and "sapatas" not in c and len(c["estacas"]) == 6, "arquivo misto: entram só as estacas")
        checar(len(CL.ler_dict(c).estacas) == 6 and E.de_locacao(c)[0]["camadas"], "o JSON da tela é aceito pelo leitor Python")
        r = pg.evaluate("t => __app.importarColado(t)", "nome\ttipo\tx\ty\td\tD\tcomp\nS1\tsapata\t0\t0\t0,6\t\t\nE1\testaca\t5\t5\t\t0,4\t10")
        e1 = pg.evaluate("__app.S.elementos.at(-1)")
        checar(r["n"] == 1 and "sapata" in r["erros"][0] and e1["D"] == 0.4 and e1["comp"] == 10, "planilha mista: linha de sapata fica de fora, com aviso")
        pg.click("#tabs button[data-t=tab]")
        pg.click("#pasteExample")
        pg.select_option("#pasteReplace", "1")
        pg.click("#pasteGo")
        e4 = pg.evaluate("__app.S.elementos.at(-1)")
        checar(pg.evaluate("__app.S.elementos.length") == 4 and (e4["D"], e4["comp"], e4["ztopo"], e4["grupo"]) == (0.5, 14, -1.2, "B4"), "exemplo colado")
        guardado = pg.evaluate("JSON.stringify(__app.contrato())")
        pg.evaluate("t => __app.importarColado(t)", "nome\tx\ty\tD\tcomp\nU1\t-612350,125\t7801208,125\t0,5\t14")
        for larg in (1000, 1400):
            pg.set_viewport_size({"width": larg, "height": 900})
            cortados = pg.evaluate("""[...document.querySelectorAll("#tbody input")].filter(i => i.scrollWidth > i.clientWidth).map(i => i.value)""")
            checar("7801208.125" in pg.evaluate("[...document.querySelectorAll('#tbody input')].map(i => i.value)") and not cortados,
                   f"coordenadas UTM inteiras na tabela, janela de {larg} px {cortados}")
        pg.evaluate("c => __app.carregarContrato(JSON.parse(c))", guardado)
        pg.keyboard.press("Escape")
        pg.evaluate("document.activeElement.blur()")
        pg.keyboard.press("s")
        checar(pg.locator(".tool.on").get_attribute("data-mode") == "sel", "tecla S não faz nada")
        pg.keyboard.press("e")
        cx = pg.locator("#cv").bounding_box()
        pg.mouse.click(cx["x"] + 60, cx["y"] + 120)
        checar(pg.evaluate("__app.S.elementos.length") == 5 and pg.locator("#tbody tr").count() == 5, "clique na planta cria estaca")
        pg.click("#tabs button[data-t=dxf]")
        pg.set_input_files("#fileDxf", str(RAIZ / "testes_plaxis3d" / "planta_teste.dxf"))
        pg.wait_for_function("__app.dxf && __app.dxf.layers")
        pg.click("#dxfDetect")
        dx = [e for e in pg.evaluate("__app.S.elementos") if e["fonte"] == "dxf"]
        checar(len(dx) == 6 and all(e["tipo"] == "estaca" for e in dx) and any(e["nome"] == "E1" and abs(e["D"] - .5) < 1e-6 for e in dx), "DXF com sapatas e estacas: só as 6 estacas")
        # o que ficou guardado do app antigo entra sem as sapatas e não é apagado
        pg.wait_for_timeout(600)
        pg.goto(U + "/api/ping")
        pg.evaluate("""v => { localStorage.clear(); localStorage.setItem("locacao-plaxis3d-v1", v); }""", json.dumps({
            "e": [{"id": "u1", "tipo": "sapata", "nome": "S1", "x": 0, "y": 0, "L": 2, "W": 2, "d": .5, "cz": -1, "rot": 0},
                  {"id": "u2", "tipo": "estaca", "nome": "E9", "x": 1, "y": 1, "D": .6, "comp": 15, "ztopo": -1, "carga": 300}],
            "p": {"sapata": {"L": 1}, "estaca": {"D": .7, "comp": 9, "ztopo": -1, "carga": 0}}, "n": "Obra antiga"}))
        pg.goto(U)
        checar([e["nome"] for e in pg.evaluate("__app.S.elementos")] == ["E9"] and pg.input_value("#dE_D") == "0.7", "aproveita as estacas guardadas do app antigo")
        pg.wait_for_timeout(600)
        checar("S1" in pg.evaluate('localStorage.getItem("locacao-plaxis3d-v1")'), "dados do app antigo continuam guardados")
        if os.environ.get("PRINT"):
            pg.evaluate("c => __app.carregarContrato(c)", L)
            pg.click("#tabs button[data-t=el]")
            pg.wait_for_timeout(3000)
            pg.screenshot(path=os.environ["PRINT"])
        checar(not erros, f"sem erros de JavaScript {erros}")
        b.close()
srv.shutdown()
tmp.cleanup()
print(f"\n{len(falhas)} falha(s)")
sys.exit(1 if falhas else 0)
