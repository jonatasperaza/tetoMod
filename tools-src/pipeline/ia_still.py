"""Prepara arte de IA para um clipe 'still' do manifesto (cut-in ART_TRICK_* ou miniatura TH_*):
recorta no centro para a proporção do clipe, redimensiona para clip['size'] e aplica o cinza das miniaturas (fx=gray).
Uso: python -I ia_still.py <imagem> <nome do clipe> [ancora_y 0..1]"""
import json, os, sys
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src, name = sys.argv[1], sys.argv[2]
ay = float(sys.argv[3]) if len(sys.argv) > 3 else 0.4
m = json.load(open(os.path.join(ROOT, "pipeline", "manifest.json"), encoding="utf-8"))
c = next(c for c in m["clips"] if c["name"] == name)
W, H = c["size"]
im = Image.open(src).convert("RGB")
w, h = im.size
if w / h > W / H:
    nw = round(h * W / H); l = (w - nw) // 2; im = im.crop((l, 0, l + nw, h))
else:
    nh = round(w * H / W); t = round((h - nh) * ay); im = im.crop((0, t, w, t + nh))
im = im.resize((W, H), Image.LANCZOS)
if c.get("fx") == "gray":
    g = np.asarray(im.convert("L"), np.float32)
    g = np.clip((g - 128) * c.get("contrast", 1.3) + 128, 0, 255).astype(np.uint8)
    im = Image.fromarray(g).convert("RGB")
dst = os.path.join(ROOT, "build", "ia", "geradas", name + ".png")
im.convert("RGBA").save(dst)
print(dst, im.size)
