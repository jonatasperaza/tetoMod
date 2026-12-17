"""Usa um vídeo de IA (fundo verde) no lugar do render 3D de um clipe de vídeo.
Escolhe a janela de N quadros (N = clip['frames']) cujo fim mais se parece com o início, faz um
cruzamento suave no fim para o loop emendar, tira o verde (chroma key + despill) e grava os quadros
RGBA em build/frames/<clipe>/ no tamanho do jogo. O build depois codifica como se fosse o render.
Uso: python -I ia_video.py <video.mp4> <clipe> [quadros de cruzamento, padrão 8 | a:b]
Com a:b (ex.: 0:110) não faz loop: pega os quadros a..b do vídeo e reamostra para N (ação única, ex.: beber)."""
import json, os, shutil, sys
import cv2
import numpy as np
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src, name = sys.argv[1], sys.argv[2]
arg = sys.argv[3] if len(sys.argv) > 3 else "8"
RANGE = tuple(int(x) for x in arg.split(":")) if ":" in arg else None
XF = 0 if RANGE else int(arg)
m = json.load(open(os.path.join(ROOT, "pipeline", "manifest.json"), encoding="utf-8"))
clip = next(c for c in m["clips"] if c["name"] == name)
N = clip["frames"]
W, H = clip.get("size", [2560, 1440])

cap = cv2.VideoCapture(src)
fr = []
while True:
    ok, f = cap.read()
    if not ok:
        break
    fr.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
if len(fr) < N:
    raise SystemExit(f"vídeo tem {len(fr)} quadros, preciso de {N}")
if RANGE:                               # ação única: reamostra a..b para N quadros
    a, b = RANGE
    seq = [fr[round(a + (b - a) * i / (N - 1))].astype(np.float32) for i in range(N)]
    best = a
small = [] if RANGE else [cv2.resize(f, (160, 90)).astype(np.float32) for f in fr]
if not RANGE:
    best = min(range(len(fr) - N + 1), key=lambda s: np.abs(small[s + N - 1] - small[s]).mean())
    seq = [f.astype(np.float32) for f in fr[best:best + N]]
for i in range(XF):                     # últimos XF quadros vão se misturando com o início
    t = (i + 1) / (XF + 1)
    k = N - XF + i
    seq[k] = seq[k] * (1 - t) + fr[max(best - XF + i, 0)].astype(np.float32) * t if best >= XF else seq[k] * (1 - t) + seq[i] * t


def key(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    d = g - np.maximum(r, b)            # quão verde
    a = np.clip(1 - (d - 25) / 70, 0, 1)
    g2 = np.minimum(g, np.maximum(r, b) + 10)   # despill nas bordas
    out = np.dstack([r, np.where(a < 1, g2, g), b, a * 255])
    return out.clip(0, 255).astype(np.uint8)


dst = os.path.join(ROOT, "build", "frames", name)
shutil.rmtree(dst, ignore_errors=True)
os.makedirs(dst)
for i, f in enumerate(seq):
    im = Image.fromarray(key(f), "RGBA").resize((W, H), Image.LANCZOS)
    im.save(os.path.join(dst, f"{i:04d}.png"))
print(f"{name}: quadros {best}..{best + N - 1} de {len(fr)}, loop com {XF} de cruzamento -> {dst}")
