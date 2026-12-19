"""Flipbook (camadas BACK/FRONT atrás e na frente do balcão) a partir de poses de IA com fundo verde.
Cada PNG existente em build/frames/<clipe>/BACK recebe uma pose (as poses são distribuídas em ordem pelos
quadros); a camada FRONT fica transparente (as mãos ficam atrás do balcão).
Uso: python -I ia_flip.py <clipe> <pose1> [pose2 ...]"""
import os, sys, glob
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
name, poses = sys.argv[1], sys.argv[2:]
base = os.path.join(ROOT, "build", "frames", name)
back = sorted(glob.glob(os.path.join(base, "BACK", "*.png")))
if not back:
    raise SystemExit("sem quadros BACK: rode o build 3D uma vez antes")
W, H = Image.open(back[0]).size


def keyed(p):
    im = Image.open(p).convert("RGB")
    w, h = im.size; tw = min(w, round(h * W / H)); th = round(tw * H / W)
    im = im.crop(((w - tw) // 2, (h - th) // 2, (w - tw) // 2 + tw, (h - th) // 2 + th)).resize((W, H), Image.LANCZOS)
    a = np.asarray(im, np.float32); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    al = np.clip(1 - (g - np.maximum(r, b) - 25) / 70, 0, 1)
    g2 = np.where(al < 1, np.minimum(g, np.maximum(r, b) + 10), g)
    return Image.fromarray(np.dstack([r, g2, b, al * 255]).clip(0, 255).astype(np.uint8), "RGBA")


# o jogo recorta cada quadro na área que a Fam ocupava naquele quadro (sprite aparado):
# encolhe a pose (presa embaixo, no centro) até o topo dela ficar abaixo do topo da Fam do mesmo quadro
import json
m = json.load(open(os.path.join(ROOT, "pipeline", "manifest.json"), encoding="utf-8"))
clip = next(c for c in m["clips"] if c["name"] == name)
fam_dir = os.path.join(ROOT, "extracted", "files", clip["textures"]["dir"])


def fam_top(frame):
    fs = [f for f in glob.glob(os.path.join(fam_dir, "**", f"*BACK_{frame}*.png"), recursive=True)]
    if not fs: return 0
    im = Image.open(fs[0]).convert("RGBA"); a = np.asarray(im)[..., 3]; ys = np.nonzero(a.max(1) > 20)[0]
    return (ys.min() / im.size[1] + 0.01) * H if len(ys) else 0


def fit(im, top):
    a = np.asarray(im)[..., 3]; ys = np.nonzero(a.max(1) > 20)[0]
    if not len(ys) or ys.min() >= top: return im
    # metade encolhendo (presa embaixo), metade afundando para trás do balcão (como a Fam desabando)
    need = top - ys.min()
    s = (H - (ys.min() + need / 2)) / (H - ys.min())
    sm = im.resize((round(W * s), round(H * s)), Image.LANCZOS)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.paste(sm, ((W - sm.size[0]) // 2, H - sm.size[1] + round(need / 2)))
    return out


P = [keyed(p) for p in poses]
for i, f in enumerate(back):
    fr = os.path.basename(f)[:-4]
    top = fam_top(fr)
    fit(P[min(i * len(P) // len(back), len(P) - 1)], top).save(f)
    print(f"  quadro {fr}: topo {top:.0f}")
empty = Image.new("RGBA", (W, H), (0, 0, 0, 0))
for f in glob.glob(os.path.join(base, "FRONT", "*.png")):
    empty.resize(Image.open(f).size).save(f)
lst = os.path.join(ROOT, "build", "ia", "video", "clipes.txt")
names = set(open(lst).read().split()); names.add(name); open(lst, "w").write("\n".join(sorted(names)) + "\n")
print(f"{name}: {len(back)} quadros BACK com {len(P)} pose(s); FRONT transparente")
