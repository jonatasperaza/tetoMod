"""Clipe curto a partir de 1+ imagens de IA (fundo verde), sem vídeo: cada imagem é uma pose-chave,
mantida e com cruzamento de 2 quadros para a próxima; por cima, uma respiração leve (escala vertical
ancorada nos pés) e, com --zoom, um zoom lento (para cenas de evento/arte especial sem verde).
Grava RGBA em build/frames/<clipe>/ e anota o clipe em build/ia/video/clipes.txt.
Uso: python -I ia_pose.py <clipe> <img1> [img2 ...] [--zoom 1.08] [--nokey]"""
import json, os, shutil, sys
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
args = sys.argv[1:]
zoom = 1.0
if "--zoom" in args:
    i = args.index("--zoom"); zoom = float(args[i + 1]); del args[i:i + 2]
nokey = "--nokey" in args
args = [a for a in args if a != "--nokey"]
name, imgs = args[0], args[1:]
m = json.load(open(os.path.join(ROOT, "pipeline", "manifest.json"), encoding="utf-8"))
clip = next(c for c in m["clips"] if c["name"] == name)
N = clip["frames"]
W, H = clip.get("size", [2560, 1440])


def key(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    d = g - np.maximum(r, b)
    a = np.ones_like(r) if nokey else np.clip(1 - (d - 25) / 70, 0, 1)
    g2 = g if nokey else np.minimum(g, np.maximum(r, b) + 10)
    return np.dstack([r, np.where(a < 1, g2, g), b, a * 255]).clip(0, 255).astype(np.uint8)


poses = []
for p in imgs:
    im = Image.open(p).convert("RGB")
    # recorta para 16:9 pelo centro e ajusta ao tamanho do clipe
    w, h = im.size; tw = min(w, round(h * W / H)); th = round(tw * H / W)
    im = im.crop(((w - tw) // 2, (h - th) // 2, (w - tw) // 2 + tw, (h - th) // 2 + th)).resize((W, H), Image.LANCZOS)
    poses.append(Image.fromarray(key(np.asarray(im, np.float32)), "RGBA"))
seg = N / len(poses)
dst = os.path.join(ROOT, "build", "frames", name)
shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst)
for i in range(N):
    k = min(int(i / seg), len(poses) - 1)
    fr = poses[k]
    into = i - (k + 1) * seg + 2           # cruzamento nos 2 últimos quadros de cada pose
    if k + 1 < len(poses) and into > 0:
        fr = Image.blend(fr, poses[k + 1], into / 3)
    t = i / max(N - 1, 1)
    s = 1 + 0.006 * np.sin(2 * np.pi * t)   # respiração (loop fecha em t=1)
    z = 1 + (zoom - 1) * t
    nw, nh = round(W * z), round(H * z * s)
    big = fr.resize((nw, nh), Image.LANCZOS)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.alpha_composite(big, ((W - nw) // 2, H - nh if zoom == 1.0 else (H - nh) // 2))
    out.save(os.path.join(dst, f"{i:04d}.png"))
lst = os.path.join(ROOT, "build", "ia", "video", "clipes.txt")
names = set(open(lst).read().split()) if os.path.exists(lst) else set()
names.add(name); open(lst, "w").write("\n".join(sorted(names)) + "\n")
print(f"{name}: {N} quadros de {len(poses)} pose(s), zoom {zoom} -> {dst}")
