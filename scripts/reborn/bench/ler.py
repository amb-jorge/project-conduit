# ler.py var[:4|8] ... : prints engine variables, three times
import os, sys, time
V = sys.argv[1:]; sys.argv = [sys.argv[0], "ler"]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "abmem.py")).read().split("def snap()")[0])
import inspect; print([k for k in globals() if callable(globals()[k])][:30])
for _ in range(3):
    print({v: rd(addr(v)) for v in V}); time.sleep(1)
