"""Troca a imagem de uma textura direto no chunk zen ORIGINAL do jogo (sem conversão de versão).

O chunk ExportBundleData guarda os dados do mip sem compressão (a compressão é por bloco do .ucas).
Basta achar os bytes do mip original e substituir por bytes novos do mesmo tamanho.

uso: python patch_chunk.py <chunk_original.bin> <mip_original.bin> <novo.png> <BC7|DXT5> <largura> <altura> <saida_chunk>
"""
import sys

from inject import encode


def main():
    chunk_in, orig_bin, png, fmt, w, h, chunk_out = sys.argv[1:8]
    chunk = bytearray(open(chunk_in, "rb").read())
    orig = open(orig_bin, "rb").read()
    off = chunk.find(orig)
    if off < 0 or chunk.count(orig) != 1:
        raise SystemExit("mip original não encontrado (ou ambíguo) no chunk")
    new = encode(png, fmt, int(w), int(h))
    if len(new) != len(orig):
        raise SystemExit(f"tamanho codificado {len(new)} != original {len(orig)}")
    chunk[off:off + len(orig)] = new
    open(chunk_out, "wb").write(chunk)
    print(f"OK {len(new)} bytes trocados no offset {off} de {len(chunk)}")


if __name__ == "__main__":
    main()
