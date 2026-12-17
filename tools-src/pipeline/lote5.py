"""Lote 5: artes dos cut-ins dos truques e vídeos de evento com a Fam (rodar uma vez; idempotente)."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = os.path.join(ROOT, "pipeline", "manifest.json")
m = json.load(open(p, encoding="utf-8"))
EV = "PUKEY_GODDESS_SHOT_TRICK/Content/Bacchus/Movie/Event/"

new = [
    # --- artes dos cut-ins (não viram textura sozinhas; tricks.py recorta nas molduras originais)
    {"name": "ART_TRICK_BOTTLE", "type": "still", "lote": 5, "pose": "keys", "frames": 1,
     "size": [1280, 720], "fit": [-60, 2700], "dx": -260,
     "_nota": "close: rosto à direita, mão em garra avançando para a câmera pela esquerda",
     "shapes": {"にやり": [[0, 1]], "瞳小": [[0, 0.7]], "びっくり": [[0, 0.4]]},
     "keys": {"claw": [".R"], "arms": {".R": [[0, 2.8, 0.0, 1, 4.0]]},
              "bones": {"頭": {"roll": [[0, -10]]}}}},
    {"name": "ART_TRICK_CARD", "type": "still", "lote": 5, "pose": "keys", "frames": 1,
     "size": [1280, 720], "fit": [-700, 1900],
     "_nota": "busto visto de perto segurando uma carta vermelha brilhante com as duas mãos",
     "shapes": {"にやり": [[0, 0.8]], "じと目": [[0, 0.5]]},
     "keys": {"card": {"w": 0.9, "h": 1.3},
              "arms": {".R": [[0, 0.55, -2.4, 1, 1.8]], ".L": [[0, 0.55, -2.4, 1, 1.8]]}}},
    {"name": "ART_TRICK_RULE", "type": "still", "lote": 5, "pose": "keys", "frames": 1,
     "size": [900, 1200], "fit": [-40, 3000], "dx": 150,
     "_nota": "retrato: rosto à esquerda, mão espalmada erguida para a câmera à direita",
     "shapes": {"あ": [[0, 0.7]], "びっくり": [[0, 0.5]], "にやり": [[0, 0.6]]},
     "keys": {"claw": [".L"], "arms": {".L": [[0, 2.2, 0.9, 1, 4.0]]},
              "bones": {"頭": {"roll": [[0, 8]]}}}},
    # --- vídeos de evento (áudio original é mudo; geramos silêncio)
    {"name": "T_EVENT_010_090", "type": "video", "lote": 5, "pose": "keys", "frames": 26, "fps": 24,
     "size": [1320, 600], "target": EV + "T_EVENT_010_090.mp4",
     "_nota": "close rindo ('É isso aíii!')",
     "bg": {"top": [120, 40, 80], "bottom": [40, 10, 30], "vignette": 0.7},
     "anchor": {"bone": "頭", "x": 660, "y": 300},
     "shapes": {"笑い ": [[0, 1]], "あ": [[0, 0.9], [6, 0.6], [12, 1], [18, 0.6], [25, 0.9]]},
     "keys": {"bones": {"頭": {"roll": [[0, -5], [6, 5], [12, -5], [18, 5], [25, -3]], "pitch": [[0, -8]]}}},
     "obj": [[0, 0, 0, 0, 3.2, 3.2], [25, 0, -20, 0, 3.3, 3.3]]},
    {"name": "T_PRERENDER_PUKEY", "type": "video", "lote": 5, "pose": "keys", "frames": 70, "fps": 30,
     "size": [1920, 1080], "target": EV + "T_PRERENDER_PUKEY.mp4",
     "_nota": "apresentação: Teto surge na luz rosa, sorriso de desafio, câmera aproxima",
     "bg": {"top": [70, 20, 70], "bottom": [10, 4, 16], "vignette": 0.9, "pulse": 0.08},
     "anchor": {"bone": "頭", "x": 960, "y": 380},
     "shapes": {"にやり": [[0, 0.3], [40, 1]], "瞳小": [[30, 0], [45, 0.8]], "まばたき": [[0, 1], [20, 1], [28, 0]]},
     "keys": {"bones": {"頭": {"pitch": [[0, 18], [30, 0]], "roll": [[0, 0], [50, -6]]}}},
     "obj": [[0, 0, 0, 0, 1.6, 1.6], [69, 0, 120, 0, 2.6, 2.6]]},
    {"name": "T_PRERENDER_PUKEY_CORRIDO", "type": "video", "lote": 5, "pose": "keys", "frames": 70, "fps": 30,
     "size": [1920, 1080], "target": EV + "T_PRERENDER_PUKEY_CORRIDO.mp4",
     "_nota": "mesma apresentação no corredor (luz de vela)",
     "bg": {"top": [80, 40, 20], "bottom": [12, 6, 4], "vignette": 0.9, "pulse": 0.1},
     "anchor": {"bone": "頭", "x": 960, "y": 380},
     "shapes": {"にやり": [[0, 0.3], [40, 1]], "瞳小": [[30, 0], [45, 0.8]], "まばたき": [[0, 1], [20, 1], [28, 0]]},
     "keys": {"bones": {"頭": {"pitch": [[0, 18], [30, 0]], "roll": [[0, 0], [50, 6]]}}},
     "obj": [[0, 0, 0, 0, 1.6, 1.6], [69, 0, 120, 0, 2.6, 2.6]]},
]
for name, n, ink, roll in (("T_SPECIALART_000", 144, [210, 150, 160], -12),
                           ("T_SPECIALART_010", 241, [150, 200, 200], 10),
                           ("T_SPECIALART_020", 241, [160, 170, 210], -6)):
    new.append({"name": name, "type": "video", "lote": 5, "pose": "keys", "frames": n, "fps": 24,
                "size": [1920, 1080], "target": EV + name + ".mp4", "fx": "ink", "ink": ink,
                "_nota": "arte especial de final: Teto de olhos fechados em tons escuros, zoom lento",
                "bg": {"top": [24, 18, 22], "bottom": [6, 4, 6], "vignette": 0.9},
                "anchor": {"bone": "頭", "x": 960, "y": 420},
                "shapes": {"まばたき": [[0, 1]], "困る": [[0, 0.5]]},
                "keys": {"bones": {"頭": {"roll": [[0, roll], [n - 1, roll * 0.6]]}}},
                "obj": [[0, 0, 0, 0, 1.9, 1.9], [n - 1, 0, 60, 0, 2.3, 2.3]]})

names = {c["name"] for c in new}
m["clips"] = [c for c in m["clips"] if c["name"] not in names] + new
m["tricks"] = True
json.dump(m, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("lote 5:", len(new), "entradas")
