"""Cut-ins dos truques (T_FAM_TRICK): troca a arte de dentro da moldura rasgada pela arte da Teto.

Cada textura do jogo é uma moldura preta rasgada (que abre em X, fica retangular e depois entorta)
com um close da Fam dentro. Para cada painel (componente conexo do alfa) a arte da Teto é esticada
na caixa do painel e recortada pelo alfa original; a borda preta original (pixels escuros perto da
borda do alfa) é mantida por cima. Os pixels da Fam não vão para o resultado, só a forma da moldura.

Arte por tipo (renders "still" do manifesto, quadro 0):
  BOTTLE -> ART_TRICK_BOTTLE   CARD -> ART_TRICK_CARD   RULE -> ART_TRICK_RULE
Nos DOUBLE (ex.: TYPE-BOTTLE-CARD) o painel da esquerda leva o 1º tipo e o da direita o 2º.
"""
import os
import re

import numpy as np
from PIL import Image
from scipy import ndimage

TRICK_DIR = "PUKEY_GODDESS_SHOT_TRICK/Content/Bacchus/Art/Character/Fam/Texture/T_FAM_TRICK"
BG = {"BOTTLE": (205, 40, 95), "CARD": (120, 20, 35), "RULE": (150, 90, 200)}
BORDER_PX = 26          # faixa junto da borda do alfa onde a moldura preta original é mantida
DARK = 70               # luminância abaixo disso, nessa faixa, conta como moldura


def types_of(pkg):
    m = re.search(r"T_FAM_TRICK_TYPE-([A-Z]+)(?:-([A-Z]+))?", os.path.basename(pkg))
    return [t for t in m.groups() if t]


def art(build, kind):
    p = os.path.join(build, "frames", f"ART_TRICK_{kind}", "0000.png")
    ai = os.path.join(build, "ia", "geradas", f"ART_TRICK_{kind}.png")   # arte de IA tem prioridade sobre o render
    if os.path.exists(ai):
        p = ai
    im = Image.open(p).convert("RGBA")
    bg = Image.new("RGBA", im.size, BG[kind] + (255,))
    bg.alpha_composite(im)
    return np.asarray(bg.convert("RGB")).astype(np.float32)


def compose(orig_png, kinds, arts):
    o = np.asarray(Image.open(orig_png).convert("RGBA")).astype(np.float32)
    a = o[..., 3] > 8
    lab, n = ndimage.label(ndimage.binary_closing(a, iterations=3))
    comps = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(xs) < 400:                    # farelos da moldura
            continue
        comps.append((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1, i))
    comps.sort()
    if len(kinds) == 2 and len(comps) == 1:  # os dois painéis se tocam: divide a caixa ao meio
        x0, y0, x1, y1, i = comps[0]
        xm = (x0 + x1) // 2
        comps = [(x0, y0, xm, y1, i), (xm, y0, x1, y1, i)]
    out = o.copy()
    lum = o[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    near = ~ndimage.binary_erosion(a, iterations=BORDER_PX)
    keep = a & near & (lum < DARK)          # moldura preta original
    for k, (x0, y0, x1, y1, i) in enumerate(comps):
        kind = kinds[min(k, len(kinds) - 1)]
        w, h = x1 - x0, y1 - y0
        if w < 8 or h < 8:
            continue
        src = arts[kind]
        # recorte da arte com a proporção do painel (centro), depois estica para a caixa
        sh, sw = src.shape[:2]
        disp = (16 / 9) / (o.shape[1] / o.shape[0])    # a textura é mostrada em 16:9 (as quadradas ficam esticadas)
        r = w * disp / h
        if sw / sh > r:
            cw = int(sh * r); cx = (sw - cw) // 2; crop = src[:, cx:cx + cw]
        else:
            ch = int(sw / r); cy = (sh - ch) // 2; crop = src[cy:cy + ch]
        tile = np.asarray(Image.fromarray(crop.astype(np.uint8)).resize((w, h), Image.LANCZOS)).astype(np.float32)
        region = np.zeros_like(a)
        region[y0:y1, x0:x1] = True
        region &= a & (lab == i) & ~keep
        sub = region[y0:y1, x0:x1]
        out[y0:y1, x0:x1, :3][sub] = tile[sub]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def jobs(root, build):
    """Gera build/tricks/*.png e devolve [(pacote_do_jogo, png)]."""
    ext = os.path.join(root, "extracted", "files")
    arts = {k: art(build, k) for k in BG}
    outdir = os.path.join(build, "tricks")
    os.makedirs(outdir, exist_ok=True)
    res = []
    for line in open(os.path.join(root, "extracted", "filelist.txt"), encoding="utf-8"):
        pkg = line.strip()
        if not (pkg.startswith(TRICK_DIR + "/") and pkg.endswith(".uasset")):
            continue
        png = os.path.join(ext, pkg[:-7] + ".png")
        if not os.path.exists(png):          # sprites e outros assets sem imagem
            continue
        im = Image.open(png)
        if im.getbbox() is None or (im.mode == "RGBA" and im.getchannel("A").getbbox() is None):
            continue                          # quadro vazio: fica como está
        dst = os.path.join(outdir, os.path.basename(pkg)[:-7] + ".png")
        compose(png, types_of(pkg), arts).save(dst)
        res.append((pkg, dst))
    return res
