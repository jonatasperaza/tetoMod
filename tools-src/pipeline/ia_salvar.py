"""Salva uma imagem gerada por IA como painel: recorta no centro para a proporção do painel (sem esticar).
Uso: python -I ia_salvar.py <imagem> <painel, ex.: 020_010> [ancora_y 0..1, padrão 0.4]"""
import json, os, sys
from PIL import Image
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src, tex = sys.argv[1], sys.argv[2]
ay = float(sys.argv[3]) if len(sys.argv) > 3 else 0.4
m = json.load(open(os.path.join(ROOT, "pipeline", "manifest.json"), encoding="utf-8"))
c = next(c for c in m["clips"] if c["name"] == "EV_" + tex)
x0, y0, x1, y1 = c["panel"]
want = (x1 - x0) / (y1 - y0)
im = Image.open(src).convert("RGB")
w, h = im.size
if w / h > want:                      # larga demais: corta dos lados
    nw = round(h * want); l = (w - nw) // 2; im = im.crop((l, 0, l + nw, h))
else:                                 # alta demais: corta em cima/embaixo (mais embaixo, preserva a cabeça)
    nh = round(w / want); t = round((h - nh) * ay); im = im.crop((0, t, w, t + nh))
dst = os.path.join(ROOT, "build", "ia", "geradas", f"painel_{tex}.png")
im.save(dst)
print(dst, im.size, f"painel {x1 - x0}x{y1 - y0}")
