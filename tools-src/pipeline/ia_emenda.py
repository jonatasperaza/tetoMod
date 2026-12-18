"""Clipe = quadros de um clipe de IA já pronto (ex.: o gole da bebida 01), reamostrados para a 1ª parte,
seguidos de um cruzamento para uma pose de IA (fundo verde) mantida até o fim.
Uso: python -I ia_emenda.py <clipe_destino> <clipe_origem> <pose.jpg> [fração da 1ª parte, padrão 0.65]"""
import json, os, shutil, sys, glob
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
dst_name, src_name, pose = sys.argv[1:4]
frac = float(sys.argv[4]) if len(sys.argv) > 4 else 0.65
m = json.load(open(os.path.join(ROOT, "pipeline", "manifest.json"), encoding="utf-8"))
clip = next(c for c in m["clips"] if c["name"] == dst_name)
N = clip["frames"]; W, H = clip.get("size", [2560, 1440])
src = sorted(glob.glob(os.path.join(ROOT, "build", "frames", src_name, "*.png")))
n1 = round(N * frac); XF = 6
im = Image.open(pose).convert("RGB")
w, h = im.size; tw = min(w, round(h * W / H)); th = round(tw * H / W)
im = im.crop(((w - tw) // 2, (h - th) // 2, (w - tw) // 2 + tw, (h - th) // 2 + th)).resize((W, H), Image.LANCZOS)
a = np.asarray(im, np.float32); r, g, b = a[..., 0], a[..., 1], a[..., 2]
al = np.clip(1 - (g - np.maximum(r, b) - 25) / 70, 0, 1)
g2 = np.where(al < 1, np.minimum(g, np.maximum(r, b) + 10), g)
P = Image.fromarray(np.dstack([r, g2, b, al * 255]).clip(0, 255).astype(np.uint8), "RGBA")
tmp = os.path.join(ROOT, "build", "frames", dst_name + "_tmp")
shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
last = None
for i in range(N):
    if i < n1:
        fr = Image.open(src[round(i * (len(src) - 1) / max(n1 - 1, 1))]).convert("RGBA").resize((W, H)); last = fr
    else:
        t = min(1, (i - n1 + 1) / XF); fr = Image.blend(last, P, t) if t < 1 else P
    fr.save(os.path.join(tmp, f"{i:04d}.png"))
dst = os.path.join(ROOT, "build", "frames", dst_name)
shutil.rmtree(dst, ignore_errors=True); os.rename(tmp, dst)
lst = os.path.join(ROOT, "build", "ia", "video", "clipes.txt")
names = set(open(lst).read().split()); names.add(dst_name); open(lst, "w").write("\n".join(sorted(names)) + "\n")
print(f"{dst_name}: {n1} quadros de {src_name} + pose ({N} no total)")
