w=jan()[0]; cs=cam(w)
print(len(cs), [c.parent().window_text() for c in cs])
if len(cs) >= 5:
    for c, v in zip(cs[-5:], (1000,0,120,85,0)): dig(c, v)
dump("l2"); print([c.parent().window_text() for c in cam(w)])
for t in ("Add","OK"):
    try: bt(t, w); break
    except Exception as e: print(t, repr(e))
fecha(); dump("l3")
