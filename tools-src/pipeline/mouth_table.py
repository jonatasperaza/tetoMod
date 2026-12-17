"""Reposiciona a boca de diálogo (DA_FamMouthTable) trocando só inteiros no chunk original.

Layout medido no chunk cozido (int32 little-endian, contíguos) para cada SmallOpen/LargeOpen de cada clipe:
  ImagePosition(X,Y) ImageSize(X,Y) TexturePosition(X,Y) TextureSize(X,Y) | count | FrameOffsetY[count]
Coordenadas da tabela: imagem-fonte 3840x2160 = vídeo 2560x1440 x 1,5.
"""
import json
import os
import struct

TABLE_JSON = "extracted/files/PUKEY_GODDESS_SHOT_TRICK/Content/Bacchus/Art/Character/Fam/Mouth/DA_FamMouthTable.uasset.json"
SCALE = 1.5


def load_table(root):
    return json.load(open(os.path.join(root, TABLE_JSON), encoding="utf-8"))[0]["Properties"]["Clips"]


def plan(root, probes, default_probe):
    """probes: {nome_do_clipe_T_FAM_...: dados da sonda}. Devolve a lista de entradas novas, na ordem do chunk."""
    out = []
    for c in load_table(root):
        pr = probes.get("T_FAM_" + c["ClipName"], default_probe)
        for slot, tag in (("SmallOpen", "A1"), ("LargeOpen", "A2")):
            e = c[slot]
            boxes = [fr[tag] for fr in pr["frames"]]
            cx0 = (boxes[0][0] + boxes[0][2]) / 2 * SCALE
            cy0 = (boxes[0][1] + boxes[0][3]) / 2 * SCALE
            tw, th = e["TextureSize"]["X"], e["TextureSize"]["Y"]
            dx = e["ImagePosition"]["X"] - e["TexturePosition"]["X"]
            dy = e["ImagePosition"]["Y"] - e["TexturePosition"]["Y"]
            tx, ty = round(cx0 - tw / 2), round(cy0 - th / 2)
            n = len(e["FrameOffsetY"])
            offs = []
            for f in range(n):
                b = boxes[f] if f < len(boxes) else boxes[0]
                cy = (b[1] + b[3]) / 2 * SCALE
                offs.append(ty + dy + round(cy - cy0))
            out.append({"clip": c["ClipName"], "slot": slot, "old": e,
                        "ImagePosition": (tx + dx, ty + dy), "TexturePosition": (tx, ty), "FrameOffsetY": offs})
    return out


def patcher(entries):
    def patch(data):
        b = bytearray(data)
        cur = 0
        for en in entries:
            e = en["old"]
            head = struct.pack("<8i", e["ImagePosition"]["X"], e["ImagePosition"]["Y"], e["ImageSize"]["X"], e["ImageSize"]["Y"],
                               e["TexturePosition"]["X"], e["TexturePosition"]["Y"], e["TextureSize"]["X"], e["TextureSize"]["Y"])
            off = bytes(b).find(head, cur)
            if off < 0:
                raise SystemExit(f"tabela: {en['clip']} {en['slot']} não encontrado")
            n = len(e["FrameOffsetY"])
            cnt = struct.unpack_from("<i", b, off + 32)[0]
            if cnt != n or list(struct.unpack_from(f"<{n}i", b, off + 36)) != e["FrameOffsetY"]:
                raise SystemExit(f"tabela: layout inesperado em {en['clip']} {en['slot']}")
            struct.pack_into("<2i", b, off, *en["ImagePosition"])
            struct.pack_into("<2i", b, off + 16, *en["TexturePosition"])
            struct.pack_into(f"<{n}i", b, off + 36, *en["FrameOffsetY"])
            cur = off + 36 + 4 * n
        return bytes(b)
    return patch
