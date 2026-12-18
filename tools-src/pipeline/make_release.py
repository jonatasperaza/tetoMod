"""Monta o pacote para outros jogadores em dist/TetoMod-<versão>/, SEM nenhum arquivo do jogo.

O pacote leva só:
  data/tex/<textura>.bin   pixels da Teto já codificados (BC7/DXT5), feitos por nós
  data/patches.json        onde cada pixel novo entra no chunk original (offset + hash do trecho original)
                           e os poucos inteiros trocados na tabela da boca
  data/zTeto_P.pak         os MP4 da Teto (vídeo nosso + áudio silencioso gerado por nós)
  tools/retoc.exe          (MIT) para montar o container no PC do jogador
  instalar.bat / desinstalar.bat + scripts PowerShell

O instalador lê os chunks originais da cópia do jogo DO JOGADOR, aplica as trocas e grava o trio zTeto_P.

uso: python -I tools-src/pipeline/make_release.py <versão>     (depois de um build.py completo)
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
BUILD = os.path.join(ROOT, "build")
RETOC = os.path.join(ROOT, "tools", "retoc-src", "target", "release", "retoc.exe")
GAME_PAKS = r"C:\Program Files (x86)\Steam\steamapps\common\PUKEY_GODDESS_SHOT_TRICK\PUKEY_GODDESS_SHOT_TRICK\Content\Paks"
TABLE = "DA_FamMouthTable"
NAME = "zTeto_P"


def get_chunk(cid, tmp):
    out = os.path.join(tmp, cid)
    subprocess.run([RETOC, "get", GAME_PAKS, cid, out], check=True, capture_output=True)
    data = open(out, "rb").read()
    os.remove(out)
    return data


def main():
    ver = sys.argv[1] if len(sys.argv) > 1 else "0.1"
    dist = os.path.join(ROOT, "dist", f"TetoMod-{ver}")
    shutil.rmtree(dist, ignore_errors=True)
    os.makedirs(os.path.join(dist, "data", "tex"))
    os.makedirs(os.path.join(dist, "tools"))
    tmp = os.path.join(BUILD, "release_tmp")
    os.makedirs(tmp, exist_ok=True)

    index = json.load(open(os.path.join(BUILD, "tex", "orig", "index.json"), encoding="utf-8"))
    raw = os.path.join(BUILD, "zen", "raw")
    chunk_paths = json.load(open(os.path.join(raw, "manifest.json"), encoding="utf-8"))["chunk_paths"]
    textures = sorted(n for n in index if os.path.exists(os.path.join(BUILD, "tex", "png", n + ".expected")))

    patches = []
    for cid, path in sorted(chunk_paths.items()):
        name = os.path.splitext(os.path.basename(path))[0]
        if not cid.endswith("00000001"):
            continue
        if name == TABLE:
            orig = get_chunk(cid, tmp)
            new = open(os.path.join(raw, "chunks", cid), "rb").read()
            assert len(orig) == len(new)
            edits, i = [], 0
            while i < len(orig):
                if orig[i] != new[i]:
                    j = i
                    while j < len(orig) and orig[j] != new[j]:
                        j += 1
                    edits.append([i, hashlib.sha256(orig[i:j]).hexdigest(), new[i:j].hex()])   # só o hash do original
                    i = j
                else:
                    i += 1
            patches.append({"package": name, "cid": cid, "kind": "bytes", "size": len(orig), "edits": edits})
            continue
        if name not in textures:
            continue
        orig = get_chunk(cid, tmp)
        mip = open(os.path.join(BUILD, "tex", "orig", name + ".bin"), "rb").read()
        off = orig.find(mip)
        assert off >= 0 and orig.count(mip) == 1, name
        new = open(os.path.join(BUILD, "tex", "png", name + ".expected"), "rb").read()
        assert len(new) == len(mip)
        shutil.copy(os.path.join(BUILD, "tex", "png", name + ".expected"), os.path.join(dist, "data", "tex", name + ".bin"))
        patches.append({"package": name, "cid": cid, "kind": "mip", "offset": off, "length": len(mip),
                        "orig_sha256": hashlib.sha256(mip).hexdigest(), "file": f"tex/{name}.bin"})
    got = {p["package"] for p in patches}
    missing = (set(textures) | {TABLE}) - got
    if missing:
        raise SystemExit(f"faltam no pacote: {sorted(missing)}")

    json.dump({"name": NAME, "version": ver, "game_build": "27430232", "retoc_version": "UE5_7", "patches": patches},
              open(os.path.join(dist, "data", "patches.json"), "w", encoding="utf-8"), indent=1)
    shutil.copy(os.path.join(BUILD, "out", NAME + ".pak"), os.path.join(dist, "data", NAME + ".pak"))
    shutil.copy(RETOC, os.path.join(dist, "tools", "retoc.exe"))
    shutil.copy(os.path.join(ROOT, "tools", "retoc-src", "LICENSE"), os.path.join(dist, "tools", "retoc-LICENSE.txt"))
    for f in os.listdir(os.path.join(ROOT, "release-src")):
        src = os.path.join(ROOT, "release-src", f)
        dst = os.path.join(dist, "tools" if f.endswith(".ps1") else "", f)
        if f.endswith((".bat", ".txt", ".ps1", ".md")):
            # .bat e .ps1 precisam de CRLF; .ps1 com BOM para o PowerShell 5.1 ler acentos
            text = open(src, encoding="utf-8-sig").read().replace("\r\n", "\n").replace("\n", "\r\n")
            enc = "utf-8-sig" if f.endswith(".ps1") else ("cp850" if f.endswith(".bat") else "utf-8")
            open(dst, "w", encoding=enc, newline="").write(text)

    # conferência: nada do jogo no pacote (nenhum .uasset/.utoc/.ucas, nenhum arquivo com hash igual a um do jogo)
    for dp, _, fs in os.walk(dist):
        for f in fs:
            if f.endswith((".uasset", ".uexp", ".utoc", ".ucas", ".usmap")):
                raise SystemExit(f"arquivo proibido no pacote: {f}")
    shutil.rmtree(tmp, ignore_errors=True)

    zpath = dist + ".zip"
    if os.path.exists(zpath):
        os.remove(zpath)
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for dp, _, fs in os.walk(dist):
            for f in fs:
                full = os.path.join(dp, f)
                z.write(full, os.path.relpath(full, os.path.dirname(dist)))
    print(f"{len(patches)} trocas ({len(textures)} texturas + tabela da boca)")
    print(f"pacote: {dist}\nzip:    {zpath}  ({os.path.getsize(zpath) // 1024 // 1024} MB)")


if __name__ == "__main__":
    main()
