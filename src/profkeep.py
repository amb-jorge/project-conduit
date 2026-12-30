r"""Keep the last COMPLETE dump of a PGO training run: profkeep.py <file.profraw> <seconds>
The game rewrites the file every 30 s and a killed run can leave half of one; a copy is taken whenever it has stopped growing."""
import os, shutil, sys, time
f = sys.argv[1]; end = time.time() + float(sys.argv[2]); ok = f.replace(".profraw", "_ok.profraw"); last = (0, 0); best = 0
while time.time() < end:
    time.sleep(3)
    try: st = os.stat(f)
    except OSError: continue
    cur = (st.st_size, int(st.st_mtime))
    if cur == last and st.st_size >= best and st.st_size and (not os.path.exists(ok) or os.path.getmtime(ok) < st.st_mtime):
        try: shutil.copy2(f, ok + ".tmp"); os.replace(ok + ".tmp", ok); best = st.st_size; print(time.strftime("%H:%M:%S"), st.st_size, flush=True)
        except OSError as e: print(e, flush=True)
    last = cur
