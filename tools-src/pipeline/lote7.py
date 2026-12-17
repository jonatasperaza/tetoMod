"""Lote 7: painéis de quadrinho dos eventos (EventScript/Event) que mostram a Fam (rodar uma vez; idempotente).
Cada painel vira uma arte da Teto do tamanho do retângulo do painel, colada num quadro preto do tamanho original.
Sem sangue. Painéis sem a Fam (portas, papel, respingos, onda) ficam como estão."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = os.path.join(ROOT, "pipeline", "manifest.json")
m = json.load(open(p, encoding="utf-8"))
E = "PUKEY_GODDESS_SHOT_TRICK/Content/Bacchus/EventScript/Event/"
BAR = {"top": [150, 40, 110], "bottom": [40, 8, 34], "vignette": 0.75}          # luz rosa do bar
DARK = {"top": [60, 30, 50], "bottom": [10, 4, 10], "vignette": 0.9}
HALL = {"top": [40, 34, 40], "bottom": [8, 6, 8], "vignette": 0.9}


def panel(tex, folder, box, fit, dx=0, bg=BAR, shapes=None, keys=None, note="", **kw):
    x0, y0, x1, y1 = box
    c = {"name": "EV_" + tex, "type": "still", "lote": 7, "pose": "keys", "frames": 1,
         "size": [x1 - x0, y1 - y0], "fit": fit, "dx": dx, "bg": bg, "panel": box,
         "texture": E + folder + "/T_EVENT_" + tex + ".uasset",
         "_nota": note, "shapes": shapes or {}, "keys": keys or {}}
    c.update(kw)
    return c


SMILE = {"にやり": [[0, 0.8]]}
new = [
    panel("000_020", "EVENT_000", [474, 369, 1447, 837], [30, 1500], dx=-120,
          shapes={"にこり": [[0, 0.8]]}, note="Teto atrás do balcão, vista de baixo, sorriso"),
    panel("000_095", "EVENT_000", [298, 246, 1622, 833], [-80, 4200],
          shapes={"笑い ": [[0, 1]], "あ": [[0, 0.8]]},
          keys={"bones": {"頭": {"roll": [[0, -8]], "pitch": [[0, -6]]}}}, note="close rindo"),
    panel("000_100", "EVENT_000", [457, 420, 1465, 761], [-120, 4600], dx=-200,
          shapes={"にやり": [[0, 1]], "じと目": [[0, 0.6]]},
          keys={"claw": [".L"], "arms": {".L": [[0, 0.9, 0.6, 1, 1.2]]}},
          note="close dos olhos semicerrados, mão no rosto ('Que tal morrer?')"),
    panel("000_120", "EVENT_000", [0, 0, 1920, 1080], [180, 2100],
          shapes={"にこり": [[0, 1]], "なごみ": [[0, 0.6]]},
          keys={"arms": {".R": [[0, 0.8, 0.1, 1, 0.8]], ".L": [[0, 0.8, 0.1, 1, 0.8]]}},
          note="mãos nas bochechas, feliz (sem sangue)"),
    panel("020_010", "EVENT_020", [431, 318, 1491, 880], [60, 2000], dx=160,
          shapes={"あ": [[0, 0.6]], "にやり": [[0, 0.7]]},
          keys={"orb": {"hand": ".R"}, "arms": {".R": [[0, 2.6, -0.6, 1, 2.0]]}},
          note="chama azul na mão erguida"),
    panel("020_020", "EVENT_020", [430, 318, 1491, 880], [-300, 3600], dx=-120,
          shapes={"にやり": [[0, 1]], "じと目": [[0, 0.5]]},
          keys={"orb": {"hand": ".R"}, "arms": {".R": [[0, 0.9, -2.4, 1, 2.2]]}},
          note="close segurando a chama azul junto ao peito"),
    panel("020_025", "EVENT_020", [0, 0, 1920, 1080], [-300, 3600], dx=-160,
          shapes={"にやり": [[0, 1]], "じと目": [[0, 0.5]]},
          keys={"orb": {"hand": ".R"}, "arms": {".R": [[0, 0.9, -2.4, 1, 2.2]]}},
          note="mesmo close, tela cheia"),
    panel("040_020", "EVENT_090", [328, 313, 1588, 888], [-150, 2300], bg=DARK,
          shapes={"真面目": [[0, 1]]},
          keys={"arms": {".R": [[0, 1.4, -2.6, 1, 1.4]], ".L": [[0, 1.4, -2.6, 1, 1.4]]}},
          note="busto com os punhos fechados"),
    panel("040_040", "EVENT_090", [0, 0, 1920, 1080], [-80, 2600], bg=DARK,
          shapes={"あ": [[0, 1]], "まばたき": [[0, 1]]},
          keys={"claw": [".R", ".L"], "arms": {".R": [[0, 2.8, 0.4, 1, 4.0]], ".L": [[0, 2.8, 0.4, 1, 4.0]]}},
          note="mãos em garra avançando para a câmera, boca aberta"),
    panel("040_050", "EVENT_090", [0, 18, 1788, 1069], [240, 1000], dx=120, bg=DARK,
          shapes={"困る": [[0, 0.8]], "じと目": [[0, 0.6]]},
          note="corpo inteiro, cabisbaixa (sem correntes)"),
    panel("030_010", "EVENT_END02", [569, 321, 1353, 883], [-60, 2400], dx=-300, bg=HALL,
          shapes={"にやり": [[0, 0.7]], "じと目": [[0, 0.5]]},
          keys={"bones": {"頭": {"roll": [[0, 10]]}}},
          draw=[{"rect": [0, 0, 470, 562], "color": [22, 20, 22, 255], "front": True}],
          note="espiando pela porta (porta escura à esquerda)"),
    panel("030_020", "EVENT_END02", [569, 321, 1353, 883], [-60, 2400], dx=-120, bg=HALL,
          shapes={"じと目": [[0, 0.8]], "口角下げ": [[0, 0.5]]},
          keys={"bones": {"頭": {"roll": [[0, 14]]}}},
          draw=[{"rect": [0, 0, 300, 562], "color": [22, 20, 22, 255], "front": True},
                {"rect": [560, 0, 784, 562], "color": [18, 16, 18, 255], "front": True}],
          note="espiando pela fresta da porta"),
    panel("060_020", "EVENT_END10", [377, 338, 1541, 853], [-200, 3000], dx=-240,
          shapes={"にこり": [[0, 0.8]], "じと目": [[0, 0.3]]},
          keys={"bones": {"頭": {"roll": [[0, 8]], "yaw": [[0, -25]]}}},
          note="de perfil, sorriso tranquilo"),
    panel("060_030", "EVENT_END10", [377, 338, 1541, 853], [-200, 3000], dx=-240,
          shapes={"にこり": [[0, 1]], "まばたき": [[0, 1]]},
          keys={"bones": {"頭": {"roll": [[0, 8]], "yaw": [[0, -25]]}}},
          note="de perfil, olhos fechados"),
    panel("060_040", "EVENT_END10", [0, 0, 1920, 1080], [60, 2300], dx=-120,
          shapes={"笑い ": [[0, 1]], "あ": [[0, 0.8]]},
          keys={"arms": {".R": [[0, 3.0, 0.6, 1, 3.5]]}, "glass": {"hand": ".R"}},
          note="estendendo o copo para a câmera, rindo"),
    # painéis só com arte de IA (o render 3D é só reserva)
    panel("040_010", "EVENT_090", [360, 325, 1562, 892], [-40, 3000], bg=DARK, note="dormindo no sofá (IA)"),
    panel("060_010", "EVENT_END10", [498, 389, 1438, 806], [-1500, 4000], note="aperto de mão (IA)"),
    panel("050_030", "EVENT_END09", [684, 339, 1236, 890], [-1500, 4000], bg=DARK, note="chave na palma (IA, sem sangue)"),
    panel("050_040", "EVENT_END09", [685, 339, 1236, 890], [-1500, 4000], bg=DARK, note="chave dourada na palma (IA)"),
    panel("050_060", "EVENT_END09", [684, 339, 1236, 890], [-100, 4000], bg=DARK, note="rosa no olho (IA, sem sangue)"),
    panel("050_070", "EVENT_END09", [0, 0, 1920, 1080], [80, 2400], bg=DARK, note="diante da cruz (IA, sem ferimentos)"),
    panel("050_080", "EVENT_END09", [474, 332, 1491, 873], [-200, 4200], bg=DARK, note="rosa no olho, escuro (IA)"),
]
names = {c["name"] for c in new}
m["clips"] = [c for c in m["clips"] if c["name"] not in names] + new
json.dump(m, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("lote 7:", len(new), "painéis")
