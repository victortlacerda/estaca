def fecha():
    for _ in range(6):
        ws = t.janelas()
        if not ws: return
        ws.sort(key=lambda w: w.class_name() != "TMsgBox"); w = ws[0]
        if w.class_name() == "#32768": w.type_keys("{ESC}{ESC}", set_foreground=False); time.sleep(.5); continue
        print("fecha", w.class_name(), [x.window_text() for x in w.descendants() if x.window_text()][:6] if w.class_name() == "TMsgBox" else "")
        g._responder(w, ("OK", "No") if w.class_name() == "TMsgBox" else ("Cancel", "Close"))
        time.sleep(.5)
c["camadas"][0]["cu"] = 500.0; c["Nq"] = 200.0      # fuste forte: sy passa de 1 mm (com slim = 0,1 mm o GEO5 trava)
P.preencher(g, c, print); dump("k1_fim")
P.vertical(t, c); P.recalque(t, c)
