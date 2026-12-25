import traceback, sys
def tenta(nome, f):
    try: f(); print("ok", nome)
    except Exception as e: print("!!", nome, repr(e)); dump("erro_" + nome); fecha()
def m5():
    t.quadro("Modulus Kh"); t.lista(t.listas()[0], 5); dump("kh5"); t.lista(t.listas()[0], 2)
tenta("m5", m5)
def cab():
    t.quadro("Horizontal cap."); t.lista(t.listas()[0], 2); time.sleep(1); dump("cab1")
    antes = {x.handle for x in t.campos()}; t.marcar("Rotation", True); dump("cab2"); print([(P.mostrado(x), x.handle in antes) for x in t.campos()])
tenta("cab", cab)
