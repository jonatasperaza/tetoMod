"""Pipeline completo do mod (um comando): render -> MP4/PNG -> injeção de texturas -> trio zTeto_P.

uso:
  python -I tools-src/pipeline/build.py                       # todos os clipes do manifesto
  python -I tools-src/pipeline/build.py --only A,B            # só esses clipes (o pacote leva só eles)
  python -I tools-src/pipeline/build.py --skip-render         # reaproveita os quadros já renderizados
  python -I tools-src/pipeline/build.py --preview             # também gera build/preview.mp4 (Fam x Teto)

Saída: build/out/zTeto_P.pak (MP4), zTeto_P.utoc + zTeto_P.ucas (texturas). Copie os 3 para Content/Paks/~mods.
O nome do container é fixo (zTeto_P): o ContainerHeader depende dele, então nunca renomeie os arquivos.
Nada aqui escreve na pasta do jogo.
"""
import argparse
import glob
import json
import math
import os
import shutil
import subprocess
import sys
import threading

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools-src", "texinject"))
from inject import encode  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mouth_table  # noqa: E402
import tricks  # noqa: E402

GAME_PAKS = r"C:\Program Files (x86)\Steam\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\PUKEY_GODDESS_SHOT_TRICK\Content\Paks"
EXTRACTED = os.path.join(ROOT, "extracted", "files")
BLENDER = os.path.join(ROOT, "tools", "blender", "blender.exe")

# Notebook com Optimus: sem isto o Vulkan do Blender escolhe a Intel UHD integrada (lenta e com crashes no igvk64.dll).
# Limitar o carregador do Vulkan ao driver da NVIDIA faz o EEVEE renderizar na GPU dedicada.
_NV_ICD = sorted(glob.glob(r"C:\Windows\System32\DriverStore\FileRepository\nv*\nv-vk64.json"))
if _NV_ICD and "VK_DRIVER_FILES" not in os.environ:
    os.environ["VK_DRIVER_FILES"] = os.environ["VK_ICD_FILENAMES"] = _NV_ICD[-1]
RETOC = os.path.join(ROOT, "tools", "retoc-src", "target", "release", "retoc.exe")
REPAK = os.path.join(ROOT, "tools", "repak", "repak.exe")
EXTRACTOR = os.path.join(ROOT, "tools-src", "Extractor", "bin", "Release", "net10.0", "Extractor.exe")
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
BUILD = os.path.join(ROOT, "build")
OUT = os.path.join(BUILD, "out")
NAME = "zTeto_P"
GREEN = (19, 255, 8)                  # cor do fundo dos vídeos originais (chroma key do jogo)
FMT = {"PF_BC7": "BC7", "PF_DXT5": "DXT5"}
MOUTH_DIR = "PUKEY_GODDESS_SHOT_TRICK/Content/Bacchus/Art/Character/Fam/Mouth"


def run(cmd, env=None, **kw):
    r = subprocess.run(cmd, env={**os.environ, **(env or {})}, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode != 0:
        print(r.stdout[-3000:], r.stderr[-3000:])
        raise SystemExit(f"falhou: {cmd[0]} {' '.join(map(str, cmd[1:4]))}")
    return r.stdout


def step(msg):
    print(f"\n== {msg}", flush=True)


def frame_count(path):
    c = cv2.VideoCapture(path)
    n = int(c.get(cv2.CAP_PROP_FRAME_COUNT))
    c.release()
    return n


# ------------------------------------------------------------------ render
RESUME = False


def render_is_fresh(clip, out, manifest_path):
    """Retomada: todos os quadros existem e são mais novos que o manifesto e o script de render."""
    pngs = glob.glob(os.path.join(out, "*.png")) + glob.glob(os.path.join(out, "*", "*.png"))
    if clip["type"] == "flipbook":
        need = len(clip["textures"]["frames"]) * (1 if clip["textures"].get("layers") == ["BACK"] else 2)
    else:
        need = clip["frames"]
    if len(pngs) != need:
        return False
    newest_src = max(os.path.getmtime(manifest_path), os.path.getmtime(os.path.join(ROOT, "tools-src", "blender", "render_clip.py")))
    return min(os.path.getmtime(f) for f in pngs) > newest_src


# ------------------------------------------------------------------ servidor "casa" (CPU, sem GPU)
# Blender 5.3.1 Linux em ~/tetomod-render, renderizando por software (OpenGL llvmpipe; o Vulkan lavapipe trava).
# Mesmo resultado do PC (diferença média 0,02/255), bem mais lento: fica com os clipes pequenos.
CASA_DIR = "tetomod-render"
CASA_ENV = "LIBGL_ALWAYS_SOFTWARE=1 EGL_PLATFORM=surfaceless GALLIUM_DRIVER=llvmpipe"


def ssh(script, stdin_bytes=None, capture=False):
    """Roda um script bash no servidor (heredoc pelo stdin, como manda o CLAUDE.md)."""
    if stdin_bytes is None:
        r = subprocess.run(["wsl", "ssh", "casa", "bash -s"], input=script.encode(), capture_output=True)
    else:                                     # dados binários pelo stdin: o script vai como argumento
        r = subprocess.run(["wsl", "ssh", "casa", script], input=stdin_bytes, capture_output=True)
    if r.returncode != 0:
        raise SystemExit("casa: " + r.stderr.decode(errors="replace")[-1500:])
    return r.stdout


def casa_sync(manifest_path):
    """Envia modelo, scripts e manifesto atuais (tar pelo ssh)."""
    import io, tarfile, hashlib
    h = hashlib.sha256()
    for f in sorted(glob.glob(os.path.join(ROOT, "teto", "**", "*"), recursive=True)):
        if os.path.isfile(f):
            h.update(f.encode()); h.update(str(os.path.getsize(f)).encode()); h.update(str(os.path.getmtime(f)).encode())
    tag = h.hexdigest()[:16]
    have = ssh(f"cat ~/{CASA_DIR}/proj/teto.tag 2>/dev/null || true").decode().strip()
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        if have != tag:                       # o modelo só sobe quando muda
            t.add(os.path.join(ROOT, "teto"), "teto")
            info = tarfile.TarInfo("teto.tag"); info.size = len(tag)
            t.addfile(info, io.BytesIO(tag.encode()))
        t.add(os.path.join(ROOT, "tools-src", "blender"), "tools-src/blender")
        t.add(manifest_path, "pipeline/manifest.json")
    ssh(f"mkdir -p ~/{CASA_DIR}/proj && tar xzf - -C ~/{CASA_DIR}/proj", buf.getvalue())


def render_casa(clip):
    out = os.path.join(BUILD, "frames", clip["name"])
    nm = clip["name"]
    ssh(f"""cd ~/{CASA_DIR}/proj && rm -rf ../out/{nm} && {CASA_ENV} ../blender-5.3.1-linux-x64/blender -b --factory-startup \
--gpu-backend opengl --python tools-src/blender/render_clip.py -- pipeline/manifest.json {nm} ../out/{nm} > ../out_{nm}.log 2>&1 \
|| {{ tail -5 ../out_{nm}.log; exit 1; }}""")
    data = ssh(f"cd ~/{CASA_DIR}/out/{nm} && tar cf - . && cd .. && rm -rf {nm} ../out_{nm}.log", b"")
    import io, tarfile
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        t.extractall(out, filter="data")
    print(f"  {nm}: casa", flush=True)
    return out


def clip_cost(c):
    """Peso aproximado do render: quadros × pixels."""
    if c["type"] == "flipbook":
        return len(c["textures"]["frames"]) * 1920 * 1080 * 2
    if c["type"] == "still":
        return c["size"][0] * c["size"][1]
    return c["frames"] * 2560 * 1440


def render_all(clips, manifest_path, pc_jobs, casa_jobs):
    """Fila única: o PC pega do maior para o menor, o servidor do menor para o maior."""
    import collections
    ia = set(ia_video_clips())
    todo = [c for c in clips if c["name"] not in ia and not (RESUME and render_is_fresh(c, os.path.join(BUILD, "frames", c["name"]), manifest_path))]
    for c in clips:
        if c not in todo:
            print(f"  {c['name']}: já renderizado (retomada)", flush=True)
    q = collections.deque(sorted(todo, key=clip_cost, reverse=True))
    lock = threading.Lock()
    errors = []
    if casa_jobs:
        casa_sync(manifest_path)

    def worker(where):
        while True:
            with lock:
                if not q or errors:
                    return
                if where == "casa":            # servidor sem GPU: só flipbooks e ilustrações (vídeo 1440p leva ~15 min lá)
                    if q[-1]["type"] == "video":
                        return
                    c = q.pop()
                else:
                    c = q.popleft()
            try:
                (render_casa if where == "casa" else lambda c: render(c, manifest_path))(c)
                print(f"  render ok: {c['name']}", flush=True)
            except SystemExit as e:
                if where == "casa":            # falhou no servidor: devolve para o PC
                    print(f"  {c['name']}: casa falhou ({str(e)[-200:]}), vai para o PC", flush=True)
                    with lock:
                        q.append(c)
                    if pc_jobs:
                        return
                errors.append(e)
                return

    ts = [threading.Thread(target=worker, args=("pc",)) for _ in range(pc_jobs)]
    ts += [threading.Thread(target=worker, args=("casa",)) for _ in range(casa_jobs)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    if errors:
        raise errors[0]
    if q:
        raise SystemExit(f"sobraram {len(q)} clipes sem render")


# GPU integrada como ajudante: --igpu-jobs N vagas rodam na Intel, o resto na NVIDIA (cada vaga puxa o próximo clipe)
_INTEL_ICD = sorted(glob.glob(r"C:\Windows\System32\DriverStore\FileRepository\iigd*\igvk64.json"))
IGPU_SLOTS = threading.Semaphore(0)


def render(clip, manifest_path):
    out = os.path.join(BUILD, "frames", clip["name"])
    if clip["name"] in ia_video_clips() or (RESUME and render_is_fresh(clip, out, manifest_path)):
        print(f"  {clip['name']}: já renderizado (retomada/IA)", flush=True)
        return out
    for tent in range(3):                     # o driver de vídeo às vezes derruba um Blender em paralelo: tenta de novo
        shutil.rmtree(out, ignore_errors=True)
        intel = tent == 0 and _INTEL_ICD and IGPU_SLOTS.acquire(blocking=False)   # na repetição vai sempre para a NVIDIA
        env = {"VK_DRIVER_FILES": _INTEL_ICD[-1], "VK_ICD_FILENAMES": _INTEL_ICD[-1]} if intel else None
        try:
            run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(ROOT, "tools-src", "blender", "render_clip.py"),
                 "--", manifest_path, clip["name"], out], env=env)
            print(f"  {clip['name']}: {'Intel' if intel else 'NVIDIA'}", flush=True)
            return out
        except SystemExit:
            if tent == 2:
                raise
            print(f"  {clip['name']}: Blender caiu{' na Intel' if intel else ''}, tentando de novo na NVIDIA", flush=True)
        finally:
            if intel:
                IGPU_SLOTS.release()


# ------------------------------------------------------------------ vídeo
def event_bg(size, spec, i):
    """spec: {"top": [r,g,b], "bottom": [r,g,b], "vignette": 0..1, "pulse": amplitude} -> RGBA uint8."""
    w, h = size
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    top, bot = np.array(spec["top"], np.float32), np.array(spec["bottom"], np.float32)
    rgb = np.broadcast_to(top * (1 - t) + bot * t, (h, w, 3)).copy()
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    v = 1 - spec.get("vignette", 0.5) * np.clip(r - 0.3, 0, 1)
    pulse = 1 + spec.get("pulse", 0) * math.sin(i * 0.35)
    rgb = np.clip(rgb * v[..., None] * pulse, 0, 255).astype(np.uint8)
    return np.dstack([rgb, np.full((h, w), 255, np.uint8)])


def still_post(clip, src):
    im = Image.open(src).convert("RGBA")
    if clip.get("fx") == "gray":
        g = np.asarray(im.convert("L"), np.float32)
        g = np.clip((g - 128) * clip.get("contrast", 1.3) + 128, 0, 255).astype(np.uint8)
        im = Image.merge("RGBA", (Image.fromarray(g),) * 3 + (im.split()[3],))
    if clip.get("bg"):
        bg = Image.fromarray(event_bg(im.size, clip["bg"], 0), "RGBA")
        if clip.get("fx") == "gray":
            bg = Image.merge("RGBA", (bg.convert("L"),) * 3 + (bg.split()[3],))
        bg.alpha_composite(im)
        im = bg
    for d in clip.get("draw", []):               # formas simples por cima do fundo (ex.: batente de porta escuro)
        ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(ov).rectangle(d["rect"], fill=tuple(d["color"]))
        if d.get("front"):
            im.alpha_composite(ov)
        else:
            ov.alpha_composite(im); im = ov
    if clip.get("panel"):                         # quadrinho: a arte ocupa só o retângulo do painel, resto preto
        W, H = clip.get("canvas", [1920, 1080])
        x0, y0, x1, y1 = clip["panel"]
        cv = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        cv.paste(im.convert("RGBA").resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
        im = cv
    dst = os.path.join(BUILD, "stills", clip["name"] + ".png")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im.save(dst)
    return dst


def encode_video(clip):
    frames = sorted(glob.glob(os.path.join(BUILD, "frames", clip["name"], "*.png")))
    orig = os.path.join(EXTRACTED, clip["target"])
    n_orig = frame_count(orig)
    if len(frames) != clip["frames"] or n_orig != clip["frames"]:
        raise SystemExit(f"{clip['name']}: quadros render={len(frames)} manifesto={clip['frames']} original={n_orig}")
    green = os.path.join(BUILD, "green", clip["name"])
    shutil.rmtree(green, ignore_errors=True)
    os.makedirs(green)
    for i, f in enumerate(frames):
        im = Image.open(f).convert("RGBA")
        a = np.asarray(im)[..., 3]
        if clip.get("tint"):                    # [r, g, b, força]: multiplica a cor (cena "brava" em vermelho escuro)
            *tc, amt = clip["tint"]
            rgb = np.asarray(im.convert("RGB"), np.float32)
            rgb = rgb * (1 - amt) + rgb * np.array(tc, np.float32) * amt
            im = Image.merge("RGBA", (*Image.fromarray(rgb.clip(0, 255).astype(np.uint8)).split(), im.split()[3]))
        if clip.get("fx") == "ink":             # arte especial: cinza de alto contraste, tingida, com granulado
            g = np.asarray(im.convert("L"), np.float32) / 255
            g = np.clip((g - 0.35) * 1.8 + 0.35, 0, 1)
            tc = np.array(clip.get("ink", [200, 190, 200]), np.float32)
            rgb = g[..., None] * tc
            rng = np.random.default_rng(i)
            rgb = np.clip(rgb + rng.normal(0, 10, rgb.shape), 0, 255)
            im = Image.merge("RGBA", (*Image.fromarray(rgb.astype(np.uint8)).split(), im.split()[3]))
        if clip.get("bg") is None:
            im.putalpha(Image.fromarray(np.where(a >= 128, 255, 0).astype(np.uint8)))   # borda dura: sem franja verde
            bg = Image.new("RGBA", im.size, (*GREEN, 255))
        else:                                   # vídeo de evento: fundo próprio (gradiente vertical + vinheta)
            bg = Image.fromarray(event_bg(im.size, clip["bg"], i), "RGBA")
        bg.alpha_composite(im)
        bg.convert("RGB").save(os.path.join(green, f"{i:04d}.png"), compress_level=1)
    dst = os.path.join(BUILD, "stage", NAME, clip["target"])
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    # mesmo formato do original: H.264 Main yuv420p 24 fps + faixa AAC 48 kHz estéreo silenciosa,
    # gerada aqui (não copiada do jogo: o pacote só leva conteúdo nosso)
    fps = str(clip.get("fps", 24))
    run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-framerate", fps, "-i", os.path.join(green, "%04d.png"),
         "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "libx264", "-profile:v", "main", "-pix_fmt", "yuv420p",
         "-r", fps, "-b:v", "5M", "-maxrate", "8M", "-bufsize", "10M", "-c:a", "aac", "-b:a", "128k", "-shortest",
         "-movflags", "+faststart", dst])
    n_new = frame_count(dst)
    if n_new != clip["frames"]:
        raise SystemExit(f"{clip['name']}: MP4 saiu com {n_new} quadros, esperado {clip['frames']}")
    print(f"  {clip['name']}.mp4: {n_new} quadros, {os.path.getsize(dst) // 1024} KB")


# ------------------------------------------------------------------ texturas
def ia_video_clips():
    """Clipes cujo vídeo veio de IA (build/ia/video/clipes.txt, um nome por linha)."""
    p = os.path.join(BUILD, "ia", "video", "clipes.txt")
    return [l.strip() for l in open(p, encoding="utf-8") if l.strip()] if os.path.exists(p) else []


def texture_jobs(clips, manifest):
    """Lista (pacote_do_jogo, png_novo). Inclui as 25 bocas transparentes."""
    jobs = []
    game = {l.strip() for l in open(os.path.join(ROOT, "extracted", "filelist.txt"), encoding="utf-8")}
    for clip in clips:
        if clip["type"] == "still" and not clip.get("texture"):   # arte intermediária (ex.: cut-ins dos truques)
            continue
        if clip["type"] == "still":     # uma textura: o quadro 0 do render
            src = os.path.join(BUILD, "frames", clip["name"], "0000.png")
            ai = os.path.join(BUILD, "ia", "geradas", "painel_" + clip["name"][3:] + ".png")
            full = os.path.join(BUILD, "ia", "geradas", clip["name"] + ".png")
            if os.path.exists(full):            # arte de IA já no tamanho da textura (ex.: STAND1/2 de corpo inteiro)
                jobs.append((clip["texture"], full))
                continue
            if clip["name"].startswith("EV_") and os.path.exists(ai):   # painel desenhado por IA no lugar do render
                ai_clip = dict(clip, bg=None, fx=None, draw=[])
                src = still_post(ai_clip, ai)
                jobs.append((clip["texture"], src))
                continue
            if clip.get("bg") or clip.get("fx") or clip.get("panel"):   # miniatura/quadrinho: fundo, cinza, painel
                src = still_post(clip, src)
            jobs.append((clip["texture"], src))
            continue
        if clip["type"] != "flipbook":
            continue
        t = clip["textures"]
        name_fmt = t.get("name", "{prefix}_{layer}_{n:04d}")    # nomes e pastas variam entre flipbooks do jogo
        path_fmt = t.get("path", "{prefix}_{layer}/{name}")
        for n in t["frames"]:
            for layer in t.get("layers", ["BACK", "FRONT"]):
                name = name_fmt.format(prefix=t["prefix"], layer=layer, n=n)
                pkg = f"{t['dir']}/{path_fmt.format(prefix=t['prefix'], layer=layer, name=name)}.uasset"
                if layer == "FRONT" and pkg not in game:      # alguns quadros do jogo não têm camada FRONT
                    continue
                jobs.append((pkg, os.path.join(BUILD, "frames", clip["name"], layer, f"{n:04d}.png")))
        for e in t.get("extra", []):            # cópias do mesmo quadro em outro tamanho (ex.: 2K de um evento)
            pkg = f"{t['dir']}/{e['path'].format(prefix=t['prefix'])}.uasset"
            jobs.append((pkg, os.path.join(BUILD, "frames", clip["name"], e.get("layer", "BACK"), f"{e['frame']:04d}.png")))
    if manifest.get("tricks") and all(os.path.exists(os.path.join(BUILD, "frames", f"ART_TRICK_{k}", "0000.png"))
                                      for k in tricks.BG):
        jobs += tricks.jobs(ROOT, BUILD)        # cut-ins dos truques montados com a arte da Teto
    mode = manifest.get("mouth_sprites", "transparent")
    for line in open(os.path.join(ROOT, "extracted", "filelist.txt"), encoding="utf-8"):
        line = line.strip()
        if line.startswith(MOUTH_DIR + "/T_FamMouth_") and line.endswith(".uasset"):
            name = os.path.splitext(os.path.basename(line))[0]
            if mode == "transparent":
                jobs.append((line, None))       # None = PNG transparente do tamanho original
            elif mode == "diagnostic":
                jobs.append((line, "DIAG"))     # faixas de cor/alfa para descobrir o blend do material
            elif any(name.startswith("T_FamMouth_" + c[len("T_FAM_"):] + "_") for c in ia_video_clips()):
                jobs.append((line, None))       # clipe com vídeo de IA: a boca 3D não combina com o desenho
            else:                               # "teto": bocas A1/A2 renderizadas da Teto
                jobs.append((line, os.path.join(BUILD, "mouth", "sprites", name + ".png")))
    return jobs


def diag_sprite(w, h):
    """Faixas verticais: vermelho, verde, azul, branco, preto, cinza. Metade de cima alfa 255, de baixo alfa 128."""
    im = Image.new("RGBA", (w, h))
    cols = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 255), (0, 0, 0), (128, 128, 128)]
    px = im.load()
    for x in range(w):
        c = cols[min(5, x * 6 // w)]
        for y in range(h):
            px[x, y] = (*c, 255 if y < h // 2 else 128)
    return im


def build_textures(jobs, table=None):
    """table: (nome_do_pacote, função bytes->bytes) para um data asset trocado no chunk original."""
    tex = os.path.join(BUILD, "tex")
    shutil.rmtree(tex, ignore_errors=True)
    os.makedirs(os.path.join(tex, "png"))
    lst = os.path.join(tex, "packages.txt")
    open(lst, "w", encoding="utf-8").write("\n".join(p for p, _ in jobs))
    step(f"lendo {len(jobs)} texturas originais (formato, tamanho, mip)")
    run([EXTRACTOR, "rawmips", lst, os.path.join(tex, "orig")], env={"DOTNET_ROOT": os.path.join(ROOT, "tools", "dotnet")})
    index = json.load(open(os.path.join(tex, "orig", "index.json"), encoding="utf-8"))
    names = {}
    for pkg, png in jobs:
        name = os.path.splitext(os.path.basename(pkg))[0]
        info = index[name]
        if info["mips"] != 1:
            raise SystemExit(f"{name}: {info['mips']} mips (o pipeline só trata 1 mip)")
        dst = os.path.join(tex, "png", name + ".png")
        if png is None:
            Image.new("RGBA", (info["w"], info["h"]), (0, 0, 0, 0)).save(dst)
        elif png == "DIAG":
            diag_sprite(info["w"], info["h"]).save(dst)
        else:
            im = Image.open(png).convert("RGBA")
            if im.size != (info["w"], info["h"]) and abs(im.size[0] * info["h"] - im.size[1] * info["w"]) < im.size[0]:
                im = im.resize((info["w"], info["h"]), Image.LANCZOS)     # mesma proporção (ex.: versão 2K do quadro)
            if im.size != (info["w"], info["h"]):
                raise SystemExit(f"{name}: render {im.size} != original {(info['w'], info['h'])}")
            im.save(dst)
        names[name] = info

    step("montando container zen com o nome fixo " + NAME)
    zen = os.path.join(BUILD, "zen")
    shutil.rmtree(zen, ignore_errors=True)
    legacy = os.path.join(zen, "legacy")
    wanted = set(names) | ({table[0]} if table else set())
    cmd = [RETOC, "to-legacy", "--version", "UE5_7"]
    for name in sorted(wanted):
        cmd += ["-f", name]
    run(cmd + [GAME_PAKS, legacy])
    for f in glob.glob(os.path.join(legacy, "**", "*.*"), recursive=True):   # o filtro é por trecho do nome: tira extras (ex.: _Sprite)
        if os.path.isfile(f) and os.path.splitext(os.path.basename(f))[0] not in wanted:
            os.remove(f)
    got = {os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(legacy, "**", "*.uasset"), recursive=True)}
    if got != wanted:
        raise SystemExit(f"to-legacy não trouxe: {sorted(wanted - got)}")
    os.makedirs(os.path.join(zen, "tmp"), exist_ok=True)
    run([RETOC, "to-zen", "--version", "UE5_7", legacy, os.path.join(zen, "tmp", NAME + ".utoc")])
    raw = os.path.join(zen, "raw")
    run([RETOC, "unpack-raw", os.path.join(zen, "tmp", NAME + ".utoc"), raw])
    chunk_paths = json.load(open(os.path.join(raw, "manifest.json"), encoding="utf-8"))["chunk_paths"]

    step("trocando só os bytes do mip nos chunks ORIGINAIS do jogo")
    done = 0
    for cid, path in chunk_paths.items():
        name = os.path.splitext(os.path.basename(path))[0]
        if table and name == table[0] and cid.endswith("00000001"):
            orig_chunk = os.path.join(zen, "orig_" + cid)
            run([RETOC, "get", GAME_PAKS, cid, orig_chunk])
            data = open(orig_chunk, "rb").read()
            new = table[1](data)
            if len(new) != len(data):
                raise SystemExit("tabela mudou de tamanho")
            open(os.path.join(raw, "chunks", cid), "wb").write(new)
            os.remove(orig_chunk)
            print(f"  {name}: {sum(a != b for a, b in zip(data, new))} bytes alterados")
            continue
        if name not in names or not cid.endswith("00000001"):
            continue
        info = names[name]
        orig_chunk = os.path.join(zen, "orig_" + cid)
        run([RETOC, "get", GAME_PAKS, cid, orig_chunk])
        chunk = bytearray(open(orig_chunk, "rb").read())
        mip = open(os.path.join(tex, "orig", name + ".bin"), "rb").read()
        off = chunk.find(mip)
        if off < 0 or chunk.count(mip) != 1:
            raise SystemExit(f"{name}: mip original não achado no chunk")
        new = encode(os.path.join(tex, "png", name + ".png"), FMT[info["format"]], info["w"], info["h"])
        if len(new) != len(mip):
            raise SystemExit(f"{name}: {len(new)} bytes != {len(mip)}")
        chunk[off:off + len(mip)] = new
        open(os.path.join(raw, "chunks", cid), "wb").write(chunk)
        open(os.path.join(tex, "png", name + ".expected"), "wb").write(new)
        os.remove(orig_chunk)
        done += 1
    if done != len(names):
        raise SystemExit(f"só {done} de {len(names)} texturas trocadas")
    os.makedirs(OUT, exist_ok=True)
    for ext in (".utoc", ".ucas"):
        if os.path.exists(os.path.join(OUT, NAME + ext)):
            os.remove(os.path.join(OUT, NAME + ext))
    run([RETOC, "pack-raw", raw, os.path.join(OUT, NAME + ".utoc")])
    print(f"  {done} texturas no {NAME}.utoc/.ucas")
    return names


def verify(names):
    """Lê jogo + mod como o jogo lê (CUE4Parse) e confere byte a byte as texturas e os MP4."""
    step("conferindo o pacote montado por cima do jogo")
    ver = os.path.join(BUILD, "verify")
    shutil.rmtree(ver, ignore_errors=True)
    if names:
        lst = os.path.join(BUILD, "tex", "packages.txt")
        run([EXTRACTOR, "rawmips", lst, ver], env={"DOTNET_ROOT": os.path.join(ROOT, "tools", "dotnet"), "MOD_DIR": OUT})
        bad = [n for n in names if open(os.path.join(ver, n + ".bin"), "rb").read()
               != open(os.path.join(BUILD, "tex", "png", n + ".expected"), "rb").read()]
        if bad:
            raise SystemExit(f"texturas não batem: {bad}")
        print(f"  {len(names)} texturas OK")
    listing = run([REPAK, "list", os.path.join(OUT, NAME + ".pak")]).split()
    print(f"  {len(listing)} MP4 no {NAME}.pak")


def pack_videos():
    stage = os.path.join(BUILD, "stage", NAME)
    pak = os.path.join(OUT, NAME + ".pak")
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(pak):
        os.remove(pak)
    if not os.path.isdir(stage):          # sem vídeo: o pak companheiro vazio ainda é exigido pelo jogo
        os.makedirs(stage)
    run([REPAK, "pack", "--version", "V11", "-m", "../../../", stage, pak])


# ------------------------------------------------------------------ prévia
def preview(clips):
    step("prévia lado a lado (Fam original x Teto)")
    W, H = 960, 540
    frames_dir = os.path.join(BUILD, "preview_frames")
    shutil.rmtree(frames_dir, ignore_errors=True)
    os.makedirs(frames_dir)
    bg = Image.new("RGBA", (W, H), (52, 30, 44, 255))
    k = 0

    def put(left, right, label):
        nonlocal k
        canvas = Image.new("RGB", (W * 2, H + 40), (15, 10, 14))
        for i, im in enumerate((left, right)):
            b = bg.copy()
            b.alpha_composite(im.resize((W, H), Image.LANCZOS))
            canvas.paste(b.convert("RGB"), (i * W, 40))
        from PIL import ImageDraw
        d = ImageDraw.Draw(canvas)
        d.text((10, 10), f"Fam (original)  |  {label}", fill=(230, 230, 230))
        d.text((W + 10, 10), "Teto (mod)", fill=(230, 230, 230))
        canvas.save(os.path.join(frames_dir, f"{k:05d}.png"), compress_level=1)
        k += 1

    def key_green(bgr):
        b, g, r = [bgr[..., i].astype(int) for i in range(3)]
        a = np.where((g - np.maximum(r, b)) < 60, 255, 0).astype(np.uint8)
        rgba = np.dstack([bgr[..., 2], bgr[..., 1], bgr[..., 0], a])
        return Image.fromarray(rgba, "RGBA")

    for clip in clips:
        if clip["type"] == "video":
            orig = cv2.VideoCapture(os.path.join(EXTRACTED, clip["target"]))
            new = cv2.VideoCapture(os.path.join(BUILD, "stage", NAME, clip["target"]))
            fr_o, fr_n = [], []
            while True:
                a, fo = orig.read()
                b, fn = new.read()
                if not (a and b):
                    break
                fr_o.append(key_green(fo)); fr_n.append(key_green(fn))
            reps = 2 if clip["frames"] < 60 else 1
            for _ in range(reps):
                for fo, fn in zip(fr_o, fr_n):
                    put(fo, fn, clip["name"])
        else:
            t = clip["textures"]
            src = os.path.join(EXTRACTED, t["dir"])
            counter = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
            from PIL import ImageDraw
            ImageDraw.Draw(counter).rectangle((0, 940, 1920, 1080), fill=(40, 25, 20, 255))
            seq = t["frames"] + [clip["frames"]]
            for _ in range(2):
                for n, nxt in zip(seq, seq[1:]):
                    pair = []
                    layers = t.get("layers", ["BACK", "FRONT"])
                    name_fmt = t.get("name", "{prefix}_{layer}_{n:04d}")
                    path_fmt = t.get("path", "{prefix}_{layer}/{name}")
                    for who in ("fam", "teto"):
                        ims = {}
                        for layer in layers:
                            if who == "fam":
                                nm = name_fmt.format(prefix=t["prefix"], layer=layer, n=n)
                                f = f"{src}/{path_fmt.format(prefix=t['prefix'], layer=layer, name=nm)}.png"
                            else:
                                f = os.path.join(BUILD, "frames", clip["name"], layer, f"{n:04d}.png")
                            ims[layer] = Image.open(f).convert("RGBA")
                        im = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
                        im.alpha_composite(ims["BACK"])
                        if "FRONT" in ims:
                            im.alpha_composite(counter); im.alpha_composite(ims["FRONT"])
                        pair.append(im)
                    for _ in range(nxt - n):
                        put(pair[0], pair[1], clip["name"] + " (flipbook BACK + balcão + FRONT)")
    out = os.path.join(BUILD, "preview.mp4")
    run([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-framerate", "24", "-i", os.path.join(frames_dir, "%05d.png"),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", out])
    print("  ", out)


def probe_mouth(clip, manifest_path, sprites=False):
    out = os.path.join(BUILD, "mouth", clip["name"] + ".json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    env = {"MOUTH_JSON": out}
    if sprites:
        env["MOUTH_SPRITES"] = os.path.join(BUILD, "mouth", "render", clip["name"])
        os.makedirs(env["MOUTH_SPRITES"], exist_ok=True)
    run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(ROOT, "tools-src", "blender", "render_clip.py"),
         "--", manifest_path, clip["name"], os.path.join(BUILD, "probe_tmp")], env=env)
    return json.load(open(out, encoding="utf-8"))


def mouth_table_job(manifest, manifest_path):
    """Sonda a boca da Teto nos clipes de idle do manifesto e monta o patch da DA_FamMouthTable."""
    table_clips = {"T_FAM_" + c["ClipName"] for c in mouth_table.load_table(ROOT)}
    default = manifest.get("mouth_default_clip", "T_FAM_STANDBY_A_TYPEA_01")
    teto = manifest.get("mouth_sprites") == "teto"
    from concurrent.futures import ThreadPoolExecutor
    todo = [c for c in manifest["clips"] if c["type"] == "video" and (c["name"] in table_clips or c["name"] == default)]
    with ThreadPoolExecutor(3) as ex:          # 3 Blenders cabem nos 6 GB da RTX
        probes = dict(zip((c["name"] for c in todo), ex.map(lambda c: probe_mouth(c, manifest_path, sprites=teto), todo)))
    for name, pr in probes.items():       # a tabela só desloca a boca em Y: a cabeça não pode andar para o lado
        xs = [(fr["A1"][0] + fr["A1"][2]) / 2 for fr in pr["frames"]]
        if max(xs) - min(xs) > 4:
            raise SystemExit(f"{name}: a boca anda {max(xs) - min(xs):.0f} px na horizontal; "
                             "clipes da tabela da boca só podem ter movimento vertical")
    entries = mouth_table.plan(ROOT, probes, probes[default])
    if teto:
        make_mouth_sprites(entries, probes, default)
    json.dump([{k: v for k, v in e.items() if k != "old"} for e in entries],
              open(os.path.join(BUILD, "mouth", "table_plan.json"), "w"), indent=1)
    print(f"  tabela da boca: {len(entries)} entradas, sondas de {sorted(probes)}")
    return ("DA_FamMouthTable", mouth_table.patcher(entries)), entries


def make_mouth_sprites(entries, probes, default):
    """Bocas A1/A2 da Teto: recorte do render a 150% (quadro 0) no retângulo exato da tabela.
    Alfa = só os pixels que mudam entre boca fechada e aberta (alargados 3 px); fora disso o sprite é
    transparente e aparece o próprio vídeo, que veio do mesmo render."""
    from PIL import ImageFilter
    table = {c["ClipName"]: c for c in mouth_table.load_table(ROOT)}
    outdir = os.path.join(BUILD, "mouth", "sprites")
    shutil.rmtree(outdir, ignore_errors=True)
    os.makedirs(outdir)
    done = set()
    for en in entries:
        c = table[en["clip"]]
        e = c[en["slot"]]
        objname = lambda t: (t["ObjectName"] if isinstance(t, dict) else t).split("'")[1]
        names = [objname(e["Texture"])] + [objname(x) for x in e["ExtraTextures"]]
        if all(n in done for n in names):
            continue                                    # CHEERS_Still reaproveita as texturas do idle 01
        probe = "T_FAM_" + en["clip"] if "T_FAM_" + en["clip"] in probes else default
        rd = os.path.join(BUILD, "mouth", "render", probe)
        tag = "A1" if en["slot"] == "SmallOpen" else "A2"
        closed = np.asarray(Image.open(os.path.join(rd, "closed.png")).convert("RGBA"), np.int16)
        opened = Image.open(os.path.join(rd, tag + ".png")).convert("RGBA")
        diff = np.abs(np.asarray(opened, np.int16) - closed).max(axis=2) > 10
        mask = Image.fromarray((diff * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(7))
        tx, ty = en["TexturePosition"]
        tw, th = e["TextureSize"]["X"], e["TextureSize"]["Y"]
        box = (tx, ty, tx + tw, ty + th)
        m = np.asarray(mask)
        inside = m[ty:ty + th, tx:tx + tw].sum()
        if inside < m.sum() * 0.97:
            print(f"  aviso: boca {names[0]} passa {100 - 100 * inside / max(1, m.sum()):.0f}% do retângulo {tw}x{th}")
        spr = opened.crop(box)
        spr.putalpha(mask.crop(box).filter(ImageFilter.GaussianBlur(0.8)))
        for n in names:
            spr.save(os.path.join(outdir, n + ".png"))
            done.add(n)
    print(f"  {len(done)} sprites de boca da Teto em {outdir}")


def verify_table(entries):
    j = os.path.join(BUILD, "verify_table")
    shutil.rmtree(j, ignore_errors=True)
    run([EXTRACTOR, "json", mouth_table.TABLE_JSON.split("extracted/files/")[1].replace(".uasset.json", ".uasset")],
        env={"DOTNET_ROOT": os.path.join(ROOT, "tools", "dotnet"), "MOD_DIR": OUT, "OUT_DIR": j})
    f = glob.glob(os.path.join(j, "**", "DA_FamMouthTable*.json"), recursive=True)[0]
    clips = json.load(open(f, encoding="utf-8"))[0]["Properties"]["Clips"]
    got = [(c["ClipName"], s, (c[s]["ImagePosition"]["X"], c[s]["ImagePosition"]["Y"]), c[s]["FrameOffsetY"])
           for c in clips for s in ("SmallOpen", "LargeOpen")]
    want = [(e["clip"], e["slot"], tuple(e["ImagePosition"]), e["FrameOffsetY"]) for e in entries]
    if got != want:
        raise SystemExit("tabela da boca lida do mod não bate com o plano")
    print(f"  tabela da boca OK ({len(entries)} entradas)")

# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=os.path.join(ROOT, "pipeline", "manifest.json"))
    ap.add_argument("--only", default="")
    ap.add_argument("--skip-render", action="store_true")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--preview-only", action="store_true", help="só refaz a prévia a partir do último build")
    ap.add_argument("--jobs", type=int, default=5, help="Blenders em paralelo no render")
    ap.add_argument("--resume", action="store_true", help="pula clipes já renderizados com o manifesto e o script atuais")
    ap.add_argument("--encode-jobs", type=int, default=8, help="encodes de vídeo em paralelo (CPU)")
    ap.add_argument("--casa-jobs", type=int, default=0, help="Blenders no servidor casa (CPU, pega os clipes pequenos)")
    ap.add_argument("--pc-livre", action="store_true", help="não usa o PC para render: tudo no servidor (lento)")
    ap.add_argument("--igpu-jobs", type=int, default=1, help="quantas dessas vagas rodam na GPU integrada")
    a = ap.parse_args()
    manifest = json.load(open(a.manifest, encoding="utf-8"))
    clips = manifest["clips"]
    global RESUME
    RESUME = a.resume
    if a.pc_livre:
        a.jobs, a.casa_jobs = 0, max(a.casa_jobs, 2)
    for _ in range(max(0, min(a.igpu_jobs, a.jobs - 1))):
        IGPU_SLOTS.release()
    if a.only:
        want = a.only.split(",")
        clips = [c for c in clips if c["name"] in want]
    for c in clips:
        if any(x in c["name"] or x in c.get("target", "") for x in manifest["exclude"]):
            raise SystemExit(f"{c['name']} está na lista de exclusão")
    if a.preview_only:
        preview(clips)
        return
    shutil.rmtree(os.path.join(BUILD, "stage"), ignore_errors=True)
    if not a.skip_render:
        step(f"render de {len(clips)} clipes ({sum(c['frames'] for c in clips)} quadros, {a.jobs} no PC + {a.casa_jobs} no servidor)")
        render_all(clips, os.path.abspath(a.manifest), a.jobs, a.casa_jobs)
    vids = [c for c in clips if c["type"] == "video"]
    if vids:                                   # cada encode usa ~2 threads: vários clipes ao mesmo tempo enchem a CPU
        from concurrent.futures import ThreadPoolExecutor
        step(f"encode de {len(vids)} vídeos ({a.encode_jobs} em paralelo)")
        with ThreadPoolExecutor(a.encode_jobs) as ex:
            for c, _ in zip(vids, ex.map(encode_video, vids)):
                print(f"  encode ok: {c['name']}", flush=True)
    table, entries = (None, None)
    if manifest.get("mouth_sprites", "transparent") != "transparent":
        step("boca de diálogo: sonda da boca da Teto e patch da tabela")
        table, entries = mouth_table_job(manifest, os.path.abspath(a.manifest))
    names = build_textures(texture_jobs(clips, manifest), table)
    step("empacotando MP4 no " + NAME + ".pak")
    pack_videos()
    verify(names)
    if entries:
        verify_table(entries)
    if a.preview:
        preview(clips)
    step("pronto: " + OUT)
    for f in sorted(os.listdir(OUT)):
        print(f"  {f}  {os.path.getsize(os.path.join(OUT, f)):,} bytes")


if __name__ == "__main__":
    main()
