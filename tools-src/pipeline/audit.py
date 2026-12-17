"""Auditoria: lista tudo do jogo que tem a Fam (texturas da pasta Character/Fam, vídeos Fam/Event/Player,
miniaturas dos finais) e diz o que o pacote troca, o que fica de propósito e o que ainda falta.
Uso: python -I tools-src/pipeline/audit.py  (depois de um build: lê build/tex/packages.txt)"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
G = "PUKEY_GODDESS_SHOT_TRICK/Content/Bacchus/"
files = [l.strip() for l in open(os.path.join(ROOT, "extracted", "filelist.txt"), encoding="utf-8")]
m = json.load(open(os.path.join(ROOT, "pipeline", "manifest.json"), encoding="utf-8"))
pk = os.path.join(ROOT, "build", "tex", "packages.txt")
done = {l.strip() for l in open(pk, encoding="utf-8")} if os.path.exists(pk) else set()
done |= {c["target"] for c in m["clips"] if c.get("target")}

# fica com a Fam por decisão ou não mostra a Fam
KEEP = {
    "Movie/Player/T_PLAYER_PUKEYKISS_A": "Pukey Kiss (regra 3)",
    "Movie/Event/T_SPECIALART_030": "arte com sangue (decisão)",
    "Art/UI/Ending/Thumbnail/T_ENDING_060": "miniatura da arte 030 (decisão)",
    "Movie/Event/T_EVENT_030_030": "mão do jogador (luva branca), sem a Fam",
    "Movie/Fam/T_FAM_PUKE_A_06": "silhuetas abstratas, sem a Fam",
    "Movie/Fam/T_FAM_RULE_CUTIN": "rabiscos, sem a Fam",
    "Art/UI/Ending/Thumbnail/T_ENDING_030": "chama, sem a Fam",
    "Art/UI/Ending/Thumbnail/T_ENDING_040": "escada, sem a Fam",
    "Art/UI/Ending/Thumbnail/T_ENDING_050": "carta, sem a Fam",
    "Movie/Logo/T_PRERENDER_OP": "abertura animada com música e créditos (fora do escopo)",    "EventScript/Event/EVENT_000/T_EVENT_000_040": "porta, sem a Fam",
    "EventScript/Event/EVENT_000/T_EVENT_000_050": "fechaduras, sem a Fam",
    "EventScript/Event/EVENT_000/T_EVENT_000_060_Wave": "onda de mãos escuras, sem a Fam",
    "EventScript/Event/EVENT_000/T_EVENT_000_080": "mão do jogador (luva branca), sem a Fam",
    "EventScript/Event/EVENT_020/T_EVENT_020_001": "respingos, sem a Fam",
    "EventScript/Event/EVENT_020/T_EVENT_020_002": "respingos, sem a Fam",
    "EventScript/Event/EVENT_020/T_EVENT_020_003": "respingos, sem a Fam",
    "EventScript/Event/EVENT_END02/T_EVENT_010_050": "fechaduras, sem a Fam",
    "EventScript/Event/EVENT_END02/T_EVENT_030_000": "porta, sem a Fam",
    "EventScript/Event/EVENT_END02/T_EVENT_030_005": "corredor, sem a Fam",
    "EventScript/Event/EVENT_END02/T_EVENT_030_025": "corredor, sem a Fam",
    "EventScript/Event/EVENT_END02/T_EVENT_030_040": "papel amassado, sem a Fam",
    "EventScript/Event/EVENT_END02/T_EVENT_030_050": "papel amassado, sem a Fam",
    "EventScript/Event/EVENT_END02/T_EVENT_030_060": "papel amassado, sem a Fam",
    "EventScript/Event/EVENT_090/T_EVENT_040_030": "mão do jogador (luva branca), sem a Fam",
}
PLAYER_HANDS = "Movie/Player/T_PLAYER_"      # mãos do jogador, não a Fam

cands = []
for f in files:
    if not f.startswith(G):
        continue
    r = f[len(G):]
    if r.startswith("Art/Character/Fam/Texture/") and f.endswith(".uasset") and "_Sprite" not in r and "/Mouth/" not in r:
        if os.path.exists(os.path.join(ROOT, "extracted", "files", f[:-7] + ".png")):
            cands.append(f)
    elif r.startswith(("Movie/Fam/", "Movie/Event/T_EVENT", "Movie/Event/T_PRERENDER_PUKEY", "Movie/Event/T_SPECIALART",
                       "Movie/Logo/T_PRERENDER_OP", "Movie/Player/T_PLAYER_PUKEYKISS")) and f.endswith(".mp4"):
        cands.append(f)
    elif r.startswith("EventScript/Event/") and f.endswith(".uasset") and "/T_EVENT_" in r:
        cands.append(f)
    elif r.startswith("Art/UI/Ending/Thumbnail/") and f.endswith(".uasset"):
        cands.append(f)

def empty(f):
    from PIL import Image
    im = Image.open(os.path.join(ROOT, "extracted", "files", f[:-7] + ".png"))
    return im.mode == "RGBA" and im.getchannel("A").getbbox() is None


ok, keep, miss = [], [], []
for f in sorted(cands):
    r = f[len(G):].rsplit(".", 1)[0]
    if f in done or (f[:-7] + ".uasset") in done:
        ok.append(r)
    elif f.endswith(".uasset") and empty(f):
        keep.append((r, "quadro vazio (transparente)"))
    elif any(r.startswith(k) for k in KEEP):
        keep.append((r, next(v for k, v in KEEP.items() if r.startswith(k))))
    else:
        miss.append(r)
print(f"trocados: {len(ok)}   ficam de propósito: {len(keep)}   faltam: {len(miss)}")
for r, why in keep:
    print("  fica:", r, "-", why)
for r in miss:
    print("  FALTA:", r)
