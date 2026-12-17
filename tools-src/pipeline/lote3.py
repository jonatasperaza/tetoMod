"""Acrescenta ao manifesto os clipes do lote 3 (bebida B/C, vômito 03-05, resultado, sugestão, vitória, sim, reverência).
Fora de propósito: T_FAM_RULE_CUTIN (rabiscos, sem a Fam) e T_FAM_PUKE_A_06 (silhuetas abstratas)."""
import glob, json, os
import cv2

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MOV = os.path.join(ROOT, "extracted", "files", "PUKEY_GODDESS_SHOT_TRICK", "Content", "Bacchus", "Movie", "Fam")
H = [2.3, -2.6, 1, 1.6]                       # segurando o copo de lado
UP = [3.8, 2.2, 1]                            # copo erguido
MOUTH = [0.9, 0.2, 1, 1.2]                    # copo na boca
FACE = [0.45, -0.35, 1, 1.0]                  # mão cobrindo a boca
CHEST = [0.9, -2.0, 1, 1.6]                   # mãos juntas no peito
OPEN = [2.8, -2.4, 1, 1.9]                    # mão aberta oferecendo
BACK = [1.9, -3, 0]                           # braço atrás das costas


def k(q, v):
    return [q] + list(v)


C = {
 "T_FAM_BOW_A": dict(shapes={"にこり": [[0, 0.8]], "まばたき": [[0, 0], [6, 1], [26, 1], [33, 0]]},
     keys={"bones": {"上半身": {"pitch": [[0, 0], [8, 22], [24, 22], [33, 0]]}, "頭": {"pitch": [[0, 0], [8, 10], [24, 10], [33, 0]]}}}),
 "T_FAM_DRINK_A_KEY": dict(shapes={"まばたき": [[0, 0], [12, 1], [60, 1], [68, 0.3]], "う": [[0, 0], [14, 0.8], [58, 0.8], [66, 0]]},
     keys={"arms": {".R": [k(0, H), k(12, MOUTH), k(60, MOUTH), k(68, H)]},
           "bones": {"頭": {"pitch": [[0, 0], [14, -28], [58, -28], [68, 0]]}, "上半身2": {"pitch": [[0, 0], [14, -12], [58, -12], [68, 0]]}},
           "glass": {"hand": ".R"}},
     obj=[[0, 0, 0, 0, 1, 1], [14, 260, 120, -20, 1, 1], [58, 260, 120, -20, 1, 1], [68, 0, 0, 0, 1, 1]]),
 "T_FAM_DRINK_A_TYPEA_02": dict(shapes={"まばたき": [[0, 1], [40, 1], [46, 0]], "う": [[0, 0.7], [30, 0.7], [38, 0]], "笑い ": [[44, 0], [50, 1]], "あ": [[44, 0], [50, 0.9]]},
     keys={"arms": {".R": [k(0, MOUTH), k(30, MOUTH), k(46, UP), k(85, UP)], ".L": [k(0, BACK), k(40, BACK), k(48, [3.4, -0.6, 1, 1.0]), k(85, [3.4, -0.6, 1, 1.0])]},
           "bones": {"頭": {"pitch": [[0, -15], [30, -15], [40, 0]], "roll": [[44, 0], [52, -6], [85, -6]]}}, "glass": {"hand": ".R"}}),
 "T_FAM_DRINK_A_TYPEC_01": dict(shapes={"まばたき": [[0, 0], [12, 1], [76, 1], [83, 0.5]], "う": [[0, 0], [14, 0.8], [74, 0.8], [82, 0]], "はぅ": [[74, 0], [83, 0.6]]},
     keys={"arms": {".R": [k(0, H), k(12, UP), k(83, UP)]},
           "bones": {"頭": {"pitch": [[0, 0], [14, -32], [83, -32]]}, "上半身2": {"pitch": [[0, 0], [14, -14], [83, -14]]}},
           "glass": {"hand": ".R"}},
     obj=[[0, 0, 0, 0, 1, 1], [14, 300, 160, -24, 1, 1], [83, 320, 170, -26, 1, 1]]),
 "T_FAM_DRINK_A_TYPEC_02": dict(shapes={"まばたき": [[0, 0], [12, 1], [60, 1], [70, 0]], "う": [[0, 0], [14, 0.8], [58, 0.8], [66, 0]],
                                        "びっくり": [[70, 0], [78, 1]], "あ": [[70, 0], [78, 1]], "笑い ": [[70, 0], [78, 0.6]]},
     keys={"arms": {".R": [k(0, H), k(12, UP), k(62, UP), k(78, [3.0, 0.0, 1, 2.0]), k(103, [3.0, 0.0, 1, 2.0])],
                    ".L": [k(0, BACK), k(66, BACK), k(78, [3.0, 0.0, 1, 2.0]), k(103, [3.0, 0.0, 1, 2.0])]},
           "bones": {"頭": {"pitch": [[0, 0], [14, -32], [62, -32], [74, 0]]}, "上半身2": {"pitch": [[0, 0], [14, -14], [62, -14], [74, 0]]}},
           "glass": {"hand": ".R"}},
     obj=[[0, 0, 0, 0, 1, 1], [14, 300, 160, -24, 1, 1], [62, 320, 170, -26, 1, 1], [72, 0, 0, 0, 1, 1], [80, 0, 260, 0, 1.6, 1.6], [103, 0, 260, 0, 1.6, 1.6]]),
 "T_FAM_DRINK_B_TYPEA_01": dict(shapes={"なごみ": [[0, 0.6]], "まばたき": [[10, 0], [16, 1], [28, 1], [34, 0]], "う": [[14, 0], [18, 0.7], [28, 0.7], [32, 0]], "にこり": [[34, 0], [42, 0.7]]},
     keys={"arms": {".R": [k(0, H), k(14, MOUTH), k(30, MOUTH), k(42, H), k(62, H)]},
           "bones": {"頭": {"pitch": [[14, 0], [20, -14], [28, -14], [34, 0]]}}, "glass": {"hand": ".R"}}),
 "T_FAM_DRINK_B_TYPEA_02": dict(shapes={"まばたき": [[0, 0.6], [16, 1], [30, 1], [36, 0]], "う": [[8, 0], [14, 0.7], [28, 0.7], [32, 0]], "笑い ": [[40, 0], [48, 1]], "あ": [[50, 0], [56, 0.8]]},
     keys={"arms": {".R": [k(0, H), k(12, MOUTH), k(30, MOUTH), k(40, UP), k(50, UP), k(58, [3.6, 0.2, 1, 1.4]), k(69, [3.6, 0.2, 1, 1.4])],
                    ".L": [k(0, BACK), k(52, BACK), k(60, [3.4, -0.6, 1, 1.0]), k(69, [3.4, -0.6, 1, 1.0])]},
           "bones": {"頭": {"pitch": [[12, 0], [18, -16], [28, -16], [34, 0]]}}, "glass": {"hand": ".R"}}),
 "T_FAM_PUKE_A_03": dict(shapes={"困る": [[0, 0.8]], "まばたき": [[0, 0.4], [12, 1]], "口角下げ": [[0, 0.8]]},
     keys={"arms": {".R": [k(0, FACE)], ".L": [k(0, [0.2, -0.6, 1, 0.9])]}, "bones": {"頭": {"pitch": [[0, 4], [12, 10], [23, 6]]}}}),
 "T_FAM_PUKE_A_04": dict(shapes={"困る": [[0, 0.6], [80, 1]], "じと目": [[0, 0.3], [80, 0.8]], "口角下げ": [[0, 0.5], [80, 1]], "はぅ": [[90, 0], [100, 1]]},
     keys={"bones": {"頭": {"roll": [[q, (3 if (q // 4) % 2 else -3)] for q in range(0, 88, 4)] + [[96, 0]], "pitch": [[0, 0], [88, 6], [100, 34], [118, 34]]},
                     "上半身": {"pitch": [[88, 0], [100, 25], [118, 25]]}}},
     obj=[[0, 0, 0, 0, 1, 1], [88, 0, 0, 0, 1, 1], [100, 0, 220, 0, 1, 1], [118, 0, 240, 0, 1, 1]]),
 "T_FAM_PUKE_A_05": dict(shapes={"まばたき": [[0, 1]], "困る": [[0, 1]], "あ": [[0, 0.8]]},
     keys={"bones": {"頭": {"pitch": [[0, -10], [12, -12], [23, -10]]}}}, tint=[0.35, 0.1, 0.25, 0.35]),
 "T_FAM_RESULT_A_TYPEA_02": dict(shapes={"にこり": [[0, 0.9]], "まばたき": [[0, 1]]}, keys={}),
 "T_FAM_RESULT_A_TYPEB_02": dict(shapes={"じと目": [[0, 0.7], [5, 0]], "お": [[4, 0], [8, 0.8]], "びっくり": [[4, 0], [8, 0.6]]}, keys={}),
 "T_FAM_RESULT_A_TYPEC": dict(shapes={"まばたき": [[0, 1], [5, 0]], "びっくり": [[5, 0], [8, 1]], "あ": [[5, 0], [8, 0.9]]},
     keys={"arms": {".R": [k(0, FACE), k(5, FACE), k(9, [2.4, 0.4, 1, 1.4]), k(22, [2.4, 0.4, 1, 1.4])],
                    ".L": [k(0, [0.2, -0.6, 1, 0.9]), k(5, [0.2, -0.6, 1, 0.9]), k(9, [2.4, -1.4, 1, 1.4]), k(22, [2.4, -1.4, 1, 1.4])]},
           "bones": {"頭": {"roll": [[8, 0], [14, -8], [22, -8]]}}}),
 "T_FAM_SHUFFLE_A_TYPEB": dict(shapes={"まばたき": [[0, 1]], "にこり": [[0, 0.6]]},
     keys={"arms": {".R": [k(0, [1.4, -2.8, 1, 1.8]), k(8, [0.6, -2.8, 1, 1.8]), k(16, [2.6, -2.8, 1, 1.9]), k(22, [2.6, -2.8, 1, 1.9])],
                    ".L": [k(0, [1.4, -2.8, 1, 1.8]), k(22, [1.4, -2.8, 1, 1.8])]}}),
}
for t, faces in (("A", {"にこり": [[0, 0.5], [8, 0.9]]}), ("B", {"笑い ": [[6, 0], [10, 1]], "あ": [[6, 0], [10, 0.7]]}),
                 ("C", {"じと目": [[0, 0.6]], "困る": [[0, 0.4]], "口角上げ": [[6, 0], [10, 0.7]]})):
    C[f"T_FAM_SUGGEST_A_TYPE{t}"] = dict(shapes=faces, keys={"arms": {s: [k(0, CHEST), k(5, CHEST), k(10, OPEN), k(13, OPEN)] for s in (".R", ".L")}})
C["T_FAM_WIN_A_TYPEB"] = dict(shapes={"笑い ": [[0, 1]], "あ": [[0, 0.9]]},
     keys={"arms": {s: [k(0, [3.2, 0.4, 1, 1.2]), k(6, [3.4, 0.8, 1, 1.2]), k(11, [3.2, 0.4, 1, 1.2])] for s in (".R", ".L")},
           "bones": {"頭": {"roll": [[0, -4], [6, 4], [11, -4]]}}})
for t, faces in (("A", {"ウィンク": [[0, 1]], "にこり": [[0, 0.8]]}), ("B", {"笑い ": [[0, 1]], "あ": [[4, 0], [7, 0.8]]}),
                 ("C", {"じと目": [[0, 0.6]], "口角上げ": [[0, 0.8]], "あ": [[4, 0], [7, 0.5]]})):
    C[f"T_FAM_YES_A_TYPE{t}"] = dict(shapes=faces, keys={"arms": {s: [k(0, [1.3, 0.1, 1, 1.0]), k(3, [1.3, 0.1, 1, 1.0]), k(5, [2.8, -1.0, 1, 1.9]), k(7, [2.8, -1.0, 1, 1.9])] for s in (".R", ".L")}})

p = os.path.join(ROOT, "pipeline", "manifest.json")
m = json.load(open(p, encoding="utf-8"))
have = {c["name"] for c in m["clips"]}
added = 0
for name, spec in C.items():
    if name in have:
        continue
    src = glob.glob(os.path.join(MOV, "**", name + ".mp4"), recursive=True)[0]
    n = int(cv2.VideoCapture(src).get(cv2.CAP_PROP_FRAME_COUNT))
    target = "PUKEY_GODDESS_SHOT_TRICK/Content/Bacchus/Movie/Fam/" + os.path.relpath(src, MOV).replace("\\", "/")
    clip = {"name": name, "type": "video", "target": target, "frames": n, "pose": "keys", "lote": 3}
    clip.update(spec)
    m["clips"].append(clip)
    added += 1
json.dump(m, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("lote 3:", added, "clipes no manifesto")
