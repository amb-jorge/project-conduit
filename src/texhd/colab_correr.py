# runs on the Colab machine: takes partes/*.zip (<sha>.png + lista.tsv) as they arrive -> saida/<sha>.jpg (x4); ends when partes/fim exists and all is done
import fcntl, glob, io, os, queue, threading, time, zipfile, torch
from PIL import Image
tranca = open('tranca', 'w'); fcntl.flock(tranca, fcntl.LOCK_EX)   # one job at a time: two do not fit in the card
from kandinsky_image_sr import KandinskyImageSRPipeline
N = {"skin": 2, "sign": 3, "glass": 3, "cloth": 4, "decal": 4, "door": 4, "misc": 4, "metal": 4}
bf = torch.cuda.is_bf16_supported(including_emulation=False)
p = KandinskyImageSRPipeline.from_pretrained("kandinskylab/Kandinsky-ImageSR-2.0", dtype=torch.bfloat16 if bf else torch.float16).to("cuda"); p.enable_acceleration(); p.set_progress_bar_config(disable=True)
os.makedirs("saida", exist_ok=True); q = queue.Queue(24); t0 = time.time(); n = px = 0; falhas = []; voltas = {}
def grava():
    while True:
        im, f = q.get()
        im.save(f + ".tmp", "JPEG", quality=92, subsampling=0); os.replace(f + ".tmp", f); q.task_done()
for _ in range(3): threading.Thread(target=grava, daemon=True).start()
def estado(x): open("estado.txt", "w").write("%s | %d texturas, %.2f Mpx, %.0f s, %.0f s por Mpx de entrada, falhas %d %s" % (x, n, px / 1e6, time.time() - t0, (time.time() - t0) / max(px / 1e6, .01), len(falhas), falhas[-2:]))
while True:
    fez = False
    for z in sorted(glob.glob("partes/*.zip")):
        if os.path.exists(z + ".ok"): continue
        fez = True; Z = zipfile.ZipFile(z); mal = 0
        for l in [l.split("\t") for l in Z.read("lista.tsv").decode().split("\n") if l]:
            f = "saida/" + l[0] + ".jpg"
            if os.path.exists(f) or os.path.exists("parar"): continue
            try:
                im = Image.open(io.BytesIO(Z.read(l[0] + ".webp"))).convert("RGB")
                with torch.inference_mode(): r = p(im, upscale_factor=4, creativity=N.get(l[1], 5), overlap=.125).images[0]
                q.put((r, f)); n += 1; px += im.size[0] * im.size[1]
            except Exception as e: falhas.append((l[0], repr(e)[:200])); mal += 1; torch.cuda.empty_cache()
            estado("a trabalhar em " + z)
        q.join(); voltas[z] = voltas.get(z, 0) + 1
        if not mal or voltas[z] > 2: open(z + ".ok", "w").close()
    if not fez:
        if os.path.exists("partes/fim"): break
        estado("a espera de partes"); time.sleep(2)
q.join(); estado("FIM")
