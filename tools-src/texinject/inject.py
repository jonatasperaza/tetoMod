"""Injeta uma imagem PNG nos dados de uma textura existente (asset legacy .uexp),
mantendo tamanho, formato e número de mips. Não usa o Unreal Editor.

Fluxo: PNG -> texconv (BC7/DXT5, 1 mip) -> bytes crus -> substitui no .uexp,
no mesmo offset e com o mesmo tamanho dos bytes originais do mip.

uso: python inject.py <uexp> <mip_original.bin> <novo.png> <BC7|DXT5> <largura> <altura>
"""
import os
import shutil
import struct
import subprocess
import sys
import tempfile

from PIL import Image

TEXCONV = os.path.join(os.path.dirname(__file__), "..", "..", "tools", "texconv", "texconv.exe")
FORMATS = {"BC7": "BC7_UNORM", "DXT5": "BC3_UNORM"}


def encode(png, fmt, w, h):
    """Codifica o PNG no formato de GPU e devolve só os bytes do mip 0."""
    im = Image.open(png)
    if im.size != (w, h):
        raise SystemExit(f"tamanho {im.size} diferente do original {(w, h)}")
    tmp = tempfile.mkdtemp()
    src = os.path.join(tmp, "in.png")
    im.convert("RGBA").save(src)
    subprocess.run([TEXCONV, "-nologo", "-y", "-m", "1", "-f", FORMATS[fmt], "-ft", "dds", "-o", tmp, src],
                   check=True, stdout=subprocess.DEVNULL)
    dds = open(os.path.join(tmp, "in.dds"), "rb").read()
    shutil.rmtree(tmp)
    header = 128 + (20 if dds[84:88] == b"DX10" else 0)
    return dds[header:]


def main():
    uexp, orig_bin, png, fmt, w, h = sys.argv[1:7]
    w, h = int(w), int(h)
    orig = open(orig_bin, "rb").read()
    data = bytearray(open(uexp, "rb").read())
    off = data.find(orig)
    if off < 0 or data.count(orig) != 1:
        raise SystemExit("bytes originais do mip não encontrados (ou ambíguos) no .uexp")
    new = encode(png, fmt, w, h)
    if len(new) != len(orig):
        raise SystemExit(f"tamanho codificado {len(new)} != original {len(orig)}")
    data[off:off + len(orig)] = new
    open(uexp, "wb").write(data)
    print(f"OK {os.path.basename(uexp)}: {len(new)} bytes trocados no offset {off}")


if __name__ == "__main__":
    main()
