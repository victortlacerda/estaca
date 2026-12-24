fecha()
def an():
    for k in (1,2,3):
        item("%a", k); time.sleep(1); dump(f"a{k}"); print(k, sub().class_name(), sub().window_text()); ctr(sub()); fecha()
tenta("an", an)
