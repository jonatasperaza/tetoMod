"""Lote 6: miniaturas da galeria de finais (rodar uma vez; idempotente).
T_ENDING_060 (cena com sangue, a mesma arte da SPECIALART_030) fica com a Fam por decisão.
030 (chama), 040 (escada) e 050 (carta) não mostram a Fam."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
p = os.path.join(ROOT, "pipeline", "manifest.json")
m = json.load(open(p, encoding="utf-8"))
T = "PUKEY_GODDESS_SHOT_TRICK/Content/Bacchus/Art/UI/Ending/Thumbnail/"
GRAY_DARK = {"top": [70, 70, 70], "bottom": [15, 15, 15], "vignette": 0.8}
GRAY_LIGHT = {"top": [200, 200, 200], "bottom": [110, 110, 110], "vignette": 0.6}


def th(name, size, fit, dx=0, fx="gray", bg=GRAY_DARK, shapes=None, keys=None, note=""):
    return {"name": "TH_" + name, "type": "still", "lote": 6, "pose": "keys", "frames": 1,
            "size": size, "fit": fit, "dx": dx, "fx": fx, "bg": bg, "texture": T + name + ".uasset",
            "_nota": note, "shapes": shapes or {}, "keys": keys or {}}


new = [
    th("T_ENDING_000", [1708, 960], [60, 2300], dx=-150, note="sorriso, mão estendida",
       shapes={"にやり": [[0, 1]], "じと目": [[0, 0.3]]},
       keys={"claw": [".R"], "arms": {".R": [[0, 2.4, -0.8, 1, 3.5]]}}),
    th("T_ENDING_010", [1780, 1000], [90, 1900], bg=GRAY_LIGHT, note="em pé, olhar cansado",
       shapes={"じと目": [[0, 0.6]], "困る": [[0, 0.6]]}),
    th("T_ENDING_020", [780, 560], [-60, 1500], dx=-230, note="espiando de lado no escuro",
       shapes={"じと目": [[0, 0.5]], "にやり": [[0, 0.5]]},
       keys={"bones": {"頭": {"roll": [[0, 12]]}}}),
    th("T_ENDING_070", [1920, 1080], [-150, 4200], note="close: olhos arregalados e boca aberta",
       shapes={"びっくり": [[0, 1]], "瞳小": [[0, 1]], "あ": [[0, 1]]}),
    th("T_ENDING_080", [1920, 1080], [120, 2500], note="braços abertos, olhos fechados",
       shapes={"まばたき": [[0, 1]], "困る": [[0, 0.5]]},
       keys={"arms": {".R": [[0, 5.0, 0.2, 1, 0.5]], ".L": [[0, 5.0, 0.2, 1, 0.5]]}}),
    th("T_ENDING_090", [1920, 1080], [80, 2400], dx=80, fx=None,
       bg={"top": [210, 70, 150], "bottom": [50, 15, 50], "vignette": 0.7},
       note="brindando no bar, copo erguido", shapes={"笑い ": [[0, 1]], "あ": [[0, 0.7]]},
       keys={"arms": {".R": [[0, 3.8, 2.8, 1]]}, "glass": {"hand": ".R"}}),
    th("T_ENDING_100", [1920, 1080], [-40, 2300], fx=None,
       bg={"top": [150, 60, 200], "bottom": [30, 10, 50], "vignette": 0.7},
       note="tonta segurando o copo", shapes={"にこり": [[0, 0.8]], "じと目": [[0, 0.4]], "ω": [[0, 0.6]]},
       keys={"arms": {".R": [[0, 2.3, -2.6, 1, 1.6]]}, "glass": {"hand": ".R"},
             "bones": {"頭": {"roll": [[0, -10]]}}}),
]
names = {c["name"] for c in new}
m["clips"] = [c for c in m["clips"] if c["name"] not in names] + new
json.dump(m, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("lote 6:", len(new), "miniaturas")
