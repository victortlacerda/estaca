fecha()
for k in (1,2,3):
    try: item("%a", k); dump(f"a{k}"); print(k, sub().class_name(), sub().window_text()); ctr(sub()); print([ (w.class_name(), [c.window_text() for c in w.descendants()][:6]) for w in jan()])
    except Exception as e: print(k, repr(e))
    fecha()
