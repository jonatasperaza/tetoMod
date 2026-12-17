"""Mede, em cada vídeo original da Fam, a caixa (bbox) do conteúdo não-verde e marcos
(topo da cabeça, linha dos olhos aproximada) para enquadrar a Teto no mesmo lugar.
uso: python measure_fam.py <pasta_Movie_Fam> <saida.json>"""
import cv2, glob, json, os, sys
import numpy as np
src, out = sys.argv[1], sys.argv[2]
res = {}
for f in sorted(glob.glob(os.path.join(src, "**", "*.mp4"), recursive=True)):
    c = cv2.VideoCapture(f); n = int(c.get(7)); fps = c.get(5)
    boxes = []; i = 0
    while True:
        ok, fr = c.read()
        if not ok: break
        if i % 3 == 0:
            b, g, r = [fr[..., k].astype(int) for k in range(3)]
            fg = (g - np.maximum(r, b)) < 60
            fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
            ys, xs = np.nonzero(fg)
            if len(xs): boxes.append([int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())])
        i += 1
    a = np.array(boxes)
    name = os.path.splitext(os.path.basename(f))[0]
    res[name] = {"frames": n, "fps": fps, "dur": round(n / fps, 3),
                 "union": [int(a[:, 0].min()), int(a[:, 1].min()), int(a[:, 2].max()), int(a[:, 3].max())] if len(a) else None,
                 "median": [int(v) for v in np.median(a, 0)] if len(a) else None}
    print(name, res[name]["frames"], res[name]["union"], res[name]["median"])
json.dump(res, open(out, "w"), indent=1)
