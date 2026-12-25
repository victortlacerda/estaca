import time, shutil, os, sys
u=0; k=0; t0=time.time()
while time.time()-t0<900 and not os.path.exists("cmd_07.out"):
    try:
        m=os.path.getmtime("cal.txt")
        if m!=u:
            time.sleep(1.0); shutil.copy("cal.txt", f"cal_{k:02d}.txt"); u=os.path.getmtime("cal.txt"); k+=1
    except OSError: pass
    time.sleep(.3)
time.sleep(2); shutil.copy("cal.txt", f"cal_{k:02d}.txt")
