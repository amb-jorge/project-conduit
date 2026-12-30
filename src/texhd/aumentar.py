# aumentar.py <work folder> : x4 of the pictures in entrada.zip with Kandinsky ImageSR 2.0 (stable-diffusion.cpp) -> k\<sha>.jpg; can be stopped (file "parar") and started again
import math, os, re, shutil, subprocess, sys, time, zipfile
B = os.path.abspath(sys.argv[1]); K, I, O = B + r"\k", B + r"\lin", B + r"\lout"; os.makedirs(K, exist_ok=True); H = os.path.dirname(os.path.abspath(__file__)); u = lambda p: p.replace("\\", "/")
N = {"skin": 2, "sign": 3, "glass": 3, "cloth": 4, "decal": 4, "door": 4, "misc": 4, "metal": 4}   # how much it may invent (others 5)
z = zipfile.ZipFile(B + r"\entrada.zip"); L = [l.split("\t") for l in z.read("lista.tsv").decode().split("\n") if l]
til = lambda x: math.prod(1 + max(0, math.ceil((int(v) + 32 - 256) / 224)) for v in x[3:5])
MAX = int(os.environ.get("LOTE", "9"))   # pieces in one run: after nine the card turns slow (4 of every 12 take 22 s instead of 0.8)
while not os.path.exists(B + r"\parar"):
    R = [x for x in L if not os.path.exists(K + "\\" + x[0] + ".jpg")]
    if not R: break
    c = N.get(R[0][1], 5); lote = []; n = 0
    for x in R[:400]:
        if N.get(x[1], 5) == c and (not lote or n + til(x) <= MAX): lote.append(x); n += til(x)
        if n >= MAX: break
    for d in (I, O): shutil.rmtree(d, True); os.makedirs(d)
    for i, x in enumerate(lote): open(I + "\\%03d.png" % i, "wb").write(z.read(x[0] + ".png"))
    t = time.time(); A = ["input_dir=" + u(I), "output_path=" + u(O) + "/%03d.png", "creativity=%d" % c, "dit_path=" + u(B) + "/modelos/gd/kandinsky.safetensors", "vae_path=" + u(B) + "/modelos/gd/ae.safetensors"]
    r = subprocess.run([B + r"\modelos\sd\sd-cli.exe", "-M", "dgl", "--script", H + r"\kandinsky.dgl"] + [y for a in A for y in ("--dgl-arg", a)] + ["--offload-to-cpu"], stdout=open(B + r"\aumentar.log", "w"), stderr=subprocess.STDOUT); ok = 0
    for i, x in enumerate(lote):
        p = O + "\\%03d.png" % i
        if os.path.exists(p) and subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", p, "-pix_fmt", "yuvj444p", "-q:v", "1", K + "\\_t.jpg"]).returncode == 0: os.replace(K + "\\_t.jpg", K + "\\" + x[0] + ".jpg"); ok += 1
    print("%s %d de %d, %.0f s" % (time.strftime("%H:%M"), len(L) - len(R) + ok, len(L), time.time() - t), flush=True)
    if not ok: sys.exit("falhou: ver aumentar.log")
