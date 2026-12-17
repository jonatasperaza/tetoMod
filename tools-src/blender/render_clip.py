"""Renderiza um clipe do manifesto com a Teto (shader toon + contorno), quadro a quadro.

uso: blender -b --factory-startup --python render_clip.py -- <manifest.json> <clipe> <pasta_saida> [quadros]
  quadros (opcional): lista "0,10,20" para renderizar só esses (prévia rápida).

Saída:
  video    -> <saida>/0000.png ... (RGBA 2560x1440, fundo transparente)
  flipbook -> <saida>/BACK/0001.png e <saida>/FRONT/0001.png (RGBA 1920x1080), um por textura do jogo.

A câmera é a mesma para todos os clipes: calculada pela pose base (idle) e pela área segura do manifesto
(linha dos olhos em framing.eye_y, topo da cabeça em framing.top_y, rosto centrado em framing.center_x).
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
FBX = os.path.join(ROOT, "teto", "source", "Teto.fbx")
TEXDIR = os.path.join(ROOT, "teto", "textures")

argv = sys.argv[sys.argv.index("--") + 1:]
manifest_path, clip_name, outdir = argv[:3]
outdir = os.path.abspath(outdir)
only = [int(x) for x in argv[3].split(",")] if len(argv) > 3 and argv[3] else None
manifest = json.load(open(manifest_path, encoding="utf-8"))
clip = next(c for c in manifest["clips"] if c["name"] == clip_name)
FR = manifest["framing"]
VW, VH = 2560, 1440       # vídeo
FW, FH = 1920, 1080       # flipbook (mesma área do mundo, resolução menor)

TEX_FOR_MAT = {
    "Main Hair": "CRM_TE_000_hai_00.png", "Twin Drills": "CRM_TE_000_hai_00.png",
    "Head": "CRM_TE_000_fac_00.png", "Brows": "CRM_TE_000_fac_00.png", "Eyes": "CRM_TE_000_fac_00.png",
    "Inner Mouth": "CRM_TE_000_fac_00.png", "Teeth": "CRM_TE_000_fac_00.png",
    "Body 1": "CRM_TE_000_bod_00.png", "Body 2": "CRM_TE_000_bod_00.png", "Body 3": "CRM_TE_000_bod_00.png",
    "Normal Hands": "CRM_TE_000_bod_00.png",
}
STYLE = os.environ.get("TETO_STYLE", manifest.get("style", "A"))
# A = original; B = traço grosso + cor menos saturada; C = B + dobras; D = B com traço PRETO (cor linear ~0) + linhas entre materiais
SHADOW = (0.72, 0.66, 0.78) if STYLE == "A" else (0.80, 0.74, 0.86)
OUTLINE = (0.002, 0.0015, 0.002) if STYLE == "D" else (0.08, 0.05, 0.07)   # emissão é linear: 0.08 vira ~30% de cinza na tela
OUTLINE_W = 0.07 if STYLE == "A" else (0.10 if STYLE == "D" else 0.11)
TEX_INTERP = "Closest" if STYLE == "A" else "Linear"
TEX_SAT, TEX_VAL = (1.0, 1.0) if STYLE == "A" else (0.88, 1.06)
FLAT_MATS = {"Head", "Eyes", "Brows", "Inner Mouth", "Teeth"}
HAND_MAT = "Normal Hands"

# ---------------------------------------------------------------- cena
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
for o in list(bpy.data.objects):
    if o.type in {"CAMERA", "LIGHT"}:
        bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
mesh = next(o for o in bpy.data.objects if o.type == "MESH")
sc = bpy.context.scene


def toon_material(mat, image=None, color=None, flat=False):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    n, L = nt.nodes.new, nt.links.new
    dif = n("ShaderNodeBsdfDiffuse")
    s2r = n("ShaderNodeShaderToRGB")
    ramp = n("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = (1, 1, 1, 1) if flat else (*SHADOW, 1)
    ramp.color_ramp.elements[1].position = 0.35
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    mul = n("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1
    emi = n("ShaderNodeEmission")
    trn = n("ShaderNodeBsdfTransparent")
    mix = n("ShaderNodeMixShader")
    out = n("ShaderNodeOutputMaterial")
    L(dif.outputs["BSDF"], s2r.inputs["Shader"])
    L(s2r.outputs["Color"], ramp.inputs["Fac"])
    if image is not None:
        tex = n("ShaderNodeTexImage"); tex.image = image; tex.interpolation = TEX_INTERP
        hsv = n("ShaderNodeHueSaturation"); hsv.inputs["Saturation"].default_value = TEX_SAT; hsv.inputs["Value"].default_value = TEX_VAL
        L(tex.outputs["Color"], hsv.inputs["Color"])
        L(hsv.outputs["Color"], mul.inputs["A"])
        L(tex.outputs["Alpha"], mix.inputs["Fac"])
    else:
        mul.inputs["A"].default_value = (*color[:3], 1)
        mix.inputs["Fac"].default_value = color[3] if len(color) > 3 else 1
    L(ramp.outputs["Color"], mul.inputs["B"])
    L(mul.outputs["Result"], emi.inputs["Color"])
    L(trn.outputs["BSDF"], mix.inputs[1])
    L(emi.outputs["Emission"], mix.inputs[2])
    L(mix.outputs["Shader"], out.inputs["Surface"])
    mat.surface_render_method = "DITHERED"
    return mat


images = {}
for slot in mesh.material_slots:
    m = slot.material
    fname = TEX_FOR_MAT.get(m.name)
    if fname:
        images.setdefault(fname, bpy.data.images.load(os.path.join(TEXDIR, fname)))
        toon_material(m, images[fname], flat=m.name in FLAT_MATS)
for poly in mesh.data.polygons:
    poly.use_smooth = True

# grupo de vértices "hands" (para a camada FRONT dos flipbooks)
hand_idx = [i for i, s in enumerate(mesh.material_slots) if s.material.name == HAND_MAT]
vg = mesh.vertex_groups.new(name="hands")
hand_verts = {v for p in mesh.data.polygons if p.material_index in hand_idx for v in p.vertices}
vg.add(list(hand_verts), 1.0, "REPLACE")

outline_mat = bpy.data.materials.new("Outline")
outline_mat.use_nodes = True
outline_mat.use_backface_culling = True
e = outline_mat.node_tree.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*OUTLINE, 1)
outline_mat.node_tree.links.new(e.outputs["Emission"], outline_mat.node_tree.nodes["Material Output"].inputs["Surface"])
mesh.data.materials.append(outline_mat)
sol = mesh.modifiers.new("Outline", "SOLIDIFY")
sol.thickness, sol.offset, sol.use_flip_normals, sol.use_rim = OUTLINE_W, 1, True, False
# sem contorno na boca: o casco invertido da boca/dentes aparecia como riscos pretos nos cantos dos lábios
_no_out = {i for i, s_ in enumerate(mesh.material_slots) if s_.material.name in ("Inner Mouth", "Teeth")}
_mouth_v = {v for p_ in mesh.data.polygons if p_.material_index in _no_out for v in p_.vertices}
vg_o = mesh.vertex_groups.new(name="outline")
_w1 = [v.index for v in mesh.data.vertices if v.index not in _mouth_v]
if _mouth_v:                              # em volta da boca o traço some aos poucos (corte seco deixava cunhas pretas)
    _co = [mesh.data.vertices[i_].co for i_ in _mouth_v]
    _lo = Vector([min(c[k] for c in _co) for k in range(3)]); _hi = Vector([max(c[k] for c in _co) for k in range(3)])
    _r = (_hi - _lo).length
    _cen = (_lo + _hi) / 2
    _w1 = []
    for v in mesh.data.vertices:
        if v.index in _mouth_v:
            continue
        d = max(0.0, max(abs(v.co[k] - _cen[k]) - (_hi[k] - _lo[k]) / 2 for k in range(3)))
        w = min(1.0, max(0.0, (d - 0.15 * _r) / (0.6 * _r)))
        if w >= 1.0:
            _w1.append(v.index)
        else:
            vg_o.add([v.index], w, "REPLACE")
vg_o.add(_w1, 1.0, "REPLACE")
sol.vertex_group, sol.thickness_vertex_group = "outline", 0.0
sol.material_offset = len(mesh.data.materials) - 1

holdout = bpy.data.materials.new("Holdout")
holdout.use_nodes = True
h = holdout.node_tree.nodes.new("ShaderNodeHoldout")
holdout.node_tree.links.new(h.outputs["Holdout"], holdout.node_tree.nodes["Material Output"].inputs["Surface"])

# ---------------------------------------------------------------- pose
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
pb = arm.pose.bones
keys = mesh.data.shape_keys.key_blocks


def upd():
    bpy.context.view_layer.update()


upd()
FRONT_Y = -1.0 if (pb["目.L"].head.y < pb["頭"].head.y) else 1.0   # o modelo olha para -Y


def reset_pose():
    for b in pb:
        b.matrix_basis = Matrix.Identity(4)
    for k in keys:
        if k.name != "Basis":
            k.value = 0.0
    upd()


def rot(name, axis, deg):
    """Gira o bone em torno da própria cabeça, num eixo do espaço do armature."""
    b = pb[name]
    upd()
    hd = b.head.copy()
    r = Matrix.Rotation(math.radians(deg), 4, Vector(axis))
    b.matrix = Matrix.Translation(hd) @ r @ Matrix.Translation(-hd) @ b.matrix
    upd()


def aim(name, direction):
    b = pb[name]
    upd()
    hd, tl = b.head.copy(), b.tail.copy()
    r = (tl - hd).normalized().rotation_difference(Vector(direction).normalized()).to_matrix().to_4x4()
    b.matrix = Matrix.Translation(hd) @ r @ Matrix.Translation(-hd) @ b.matrix
    upd()


def arms_behind():
    for side, sx in ((".L", 1), (".R", -1)):
        aim("腕" + side, (sx * 0.22, -FRONT_Y * 0.35, -1.0))
        aim("ひじ" + side, (sx * -0.05, -FRONT_Y * 0.9, -0.8))


def smooth(a, b, f):
    x = min(1.0, max(0.0, (f - a) / float(b - a)))
    return x * x * (3 - 2 * x)


FWD = Vector((1, 0, 0)) * (-FRONT_Y)   # girar em +X (se olha para -Y) inclina para a frente


# IK do braço (cotovelo até o ombro), ligado só quando a pose pede
ik_targets = {}
for side in (".L", ".R"):
    tgt = bpy.data.objects.new("IK" + side, None)
    sc.collection.objects.link(tgt)
    # IK na ponta do antebraço (手捩, cuja cauda é o pulso); os bones de torção ficam travados
    c = pb["手捩" + side].constraints.new("IK")
    c.target, c.chain_count, c.influence = tgt, 4, 0.0
    for tw in ("腕捩", "手捩"):
        pb[tw + side].lock_ik_x = pb[tw + side].lock_ik_y = pb[tw + side].lock_ik_z = True
    pole = bpy.data.objects.new("POLE" + side, None)
    sc.collection.objects.link(pole)
    c.pole_target, c.pole_angle = pole, math.radians(float(os.environ.get("POLE", "180")))
    ik_targets[side] = (tgt, pole, c)


def ik(side, world_pos, pole_pos, influence=1.0):
    tgt, pole, c = ik_targets[side]
    tgt.location = world_pos
    pole.location = pole_pos
    c.influence = influence
    upd()


def ik_off():
    for tgt, pole, c in ik_targets.values():
        c.influence = 0.0
    upd()


def aim_to(name, child, target):
    """Gira o bone (no espaço do armature) até a junta filha apontar para target."""
    upd()
    b = pb[name]
    hd = b.head.copy()
    cur = pb[child].head - hd
    want = target - hd
    r = cur.normalized().rotation_difference(want.normalized()).to_matrix().to_4x4()
    b.matrix = Matrix.Translation(hd) @ r @ Matrix.Translation(-hd) @ b.matrix
    upd()


def two_bone(side, wrist_w, pole_w):
    """Braço por FK analítico: ombro (腕) -> cotovelo (ひじ) -> pulso (手首), cotovelo voltado para pole_w.
    Alvos em coordenadas do mundo."""
    inv = arm.matrix_world.inverted()
    W, P = inv @ Vector(wrist_w), inv @ Vector(pole_w)
    upd()
    S = pb["腕" + side].head.copy()
    L1 = (pb["ひじ" + side].head - S).length
    L2 = (pb["手首" + side].head - pb["ひじ" + side].head).length
    d = min((W - S).length, (L1 + L2) * 0.999)
    u = (W - S).normalized()
    a = (L1 * L1 - L2 * L2 + d * d) / (2 * d)
    hgt = math.sqrt(max(0.0, L1 * L1 - a * a))
    pv = (P - S) - u * (P - S).dot(u)
    E = S + u * a + pv.normalized() * hgt
    aim_to("腕" + side, "ひじ" + side, E)
    aim_to("ひじ" + side, "手首" + side, S + u * d)


def wpos(bone):
    return arm.matrix_world @ pb[bone].head


# copo de shot (prop do clipe de beber)
glass = None


def make_glass():
    """Copo de shot: parte de baixo rosa (bebida), faixa de cima clara (vidro), mais largo em cima, com contorno."""
    global glass
    bpy.ops.object.mode_set(mode="OBJECT")
    H, RB, RT, LIQ = 0.80, 0.20, 0.26, 0.84          # altura, raio base/topo, fração com bebida
    r_at = lambda z: RB + (RT - RB) * (z + H / 2) / H
    zl = -H / 2 + H * LIQ
    parts = []
    for z0, z1, col in ((-H / 2, zl, (0.96, 0.45, 0.66, 1.0)), (zl, H / 2, (0.97, 0.82, 0.88, 1.0))):
        bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r_at(z0), radius2=r_at(z1), depth=z1 - z0,
                                        location=(0, 0, (z0 + z1) / 2))
        o = bpy.context.active_object
        o.data.transform(Matrix.Translation(o.location))   # origem de todas as partes no centro do copo
        o.location = (0, 0, 0)
        o.data.materials.append(toon_material(bpy.data.materials.new("Glass"), color=col))
        o.data.materials.append(outline_mat)
        sm = o.modifiers.new("Outline", "SOLIDIFY")
        sm.thickness, sm.offset, sm.use_flip_normals, sm.use_rim, sm.material_offset = 0.035, 1, True, False, 1
        parts.append(o)
    glass = parts[1]
    global liquid, LIQ_BOTTOM
    liquid = parts[0]
    gs = float(os.environ.get("GSCALE", "1.5"))
    LIQ_BOTTOM = -H / 2 * gs
    for o in parts: o.data.transform(Matrix.Scale(gs, 4))
    parts[0].parent = glass
    parts[0].matrix_parent_inverse = Matrix.Identity(4)   # as duas partes já têm origem no centro do copo
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")


card = None
liquid = None
LIQ_BOTTOM = 0.0


def set_liquid(k):
    """Nível da bebida: 1 = cheio, 0 = vazio (escala a parte rosa a partir do fundo do copo)."""
    if liquid is None:
        return
    k = max(0.0, min(1.0, k))
    liquid.hide_render = k < 0.04
    liquid.scale = (1, 1, max(k, 0.04))
    liquid.location = (0, 0, LIQ_BOTTOM * (1 - max(k, 0.04)))


def make_card(w, h):
    """Carta vermelha brilhante (cut-in do truque CARD), segurada entre as duas mãos."""
    global card
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.mesh.primitive_cube_add(size=1)
    card = bpy.context.active_object
    card.scale = (w, 0.03, h)
    card.data.materials.append(toon_material(bpy.data.materials.new("Card"), color=(0.95, 0.12, 0.22, 1.0)))
    card.data.materials.append(outline_mat)
    sm = card.modifiers.new("Outline", "SOLIDIFY")
    sm.thickness, sm.offset, sm.use_flip_normals, sm.use_rim, sm.material_offset = 0.04, 1, True, False, 1
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")


orb = None


def make_orb(r):
    """Chama azul (painéis do evento 020): esfera emissiva com um halo maior e transparente."""
    global orb
    bpy.ops.object.mode_set(mode="OBJECT")
    parts = []
    for rad, strength, alpha in ((r, 6.0, 1.0), (r * 1.7, 2.0, 0.35)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rad, segments=24, ring_count=12)
        o = bpy.context.active_object
        m = bpy.data.materials.new("Orb")
        m.use_nodes = True
        nt = m.node_tree; nt.nodes.clear()
        em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.35, 0.65, 1.0, 1)
        em.inputs["Strength"].default_value = strength
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader"); mix.inputs["Fac"].default_value = alpha
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
        o.data.materials.append(m)
        parts.append(o)
    parts[1].parent = parts[0]
    orb = parts[0]
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")


def hand_frame(side):
    """Direção dos dedos, normal da palma e lado do polegar (espaço do armature), lidos dos bones."""
    upd()
    w = pb["手首" + side].head
    f = ((pb["中指１" + side].head + pb["人指１" + side].head) / 2 - w).normalized()
    across = (pb["人指１" + side].head - pb["小指１" + side].head).normalized()   # para o lado do polegar
    n = across.cross(f).normalized() * (1 if side == ".R" else -1)          # normal da palma
    return f, n, across



def grip(side, fdir, palm, curl=1.0, th=None):
    """Gira a mão para os dedos apontarem em fdir com a palma virada para palm, e fecha os dedos (punho em volta do copo)."""
    f1 = Vector(fdir).normalized()
    n1 = (Vector(palm) - Vector(palm).project(f1)).normalized()
    B = Matrix((f1, n1, f1.cross(n1))).transposed()
    b = pb["手首" + side]
    upd()
    hd = b.head.copy()
    cur_f, cur_n, _ = hand_frame(side)
    Ac = Matrix((cur_f, cur_n, cur_f.cross(cur_n))).transposed()
    Rc = (B @ Ac.transposed()).to_4x4()
    b.matrix = Matrix.Translation(hd) @ Rc @ Matrix.Translation(-hd) @ b.matrix
    upd()
    if th is not None:                                  # dedos retos e paralelos antes de fechar (sem dedo torto)
        hf, hn, _ = hand_frame(side)
        fan = float(os.environ.get("FAN", "4"))
        for k, fing in enumerate(("人指", "中指", "薬指", "小指")):
            want = Matrix.Rotation(math.radians(fan * (1.5 - k) * (1 if side == ".R" else -1)), 3, hn) @ hf
            for i in ("１", "２", "３"):
                aim(f"{fing}{i}{side}", want)
        angs_all = [tuple(float(v) for v in os.environ.get("FANG", "55,70,50").split(","))] * 4
    else:
        angs_all = [(60, 75, 45), (65, 80, 45), (70, 80, 45), (75, 80, 45)]
    for (fing, _), angs in zip((("人指", 0), ("中指", 0), ("薬指", 0), ("小指", 0)), angs_all):
        for i, ang in zip((1, 2, 3), angs):
            nm = f"{fing}{['１', '２', '３'][i - 1]}{side}"
            upd()
            bb = pb[nm]
            d = (bb.tail - bb.head).normalized()
            _, pn, _ = hand_frame(side)
            rot(nm, d.cross(pn), ang * curl * CURLS)
    t1, t2, tw = th or (float(v) for v in os.environ.get("TH", "15,30,0").split(","))
    for nm, ang in (("親指１", t1), ("親指２", t2)):
        upd()
        bb = pb[nm + side]
        d = (bb.tail - bb.head).normalized()
        cf, pn, _ = hand_frame(side)
        rot(nm + side, d.cross(pn), ang * curl)
        if tw:                                   # gira o polegar em volta dos dedos (para cima do copo)
            rot(nm + side, cf, tw * curl)


# mão segurando o copo: dedos para dentro do corpo, dorso para a câmera, polegar para cima
HOLD_X, HOLD_Z, HOLD_D = (float(v) for v in os.environ.get("HOLDP", "2.3,-2.6,1.6").split(","))
CURLS = float(os.environ.get("CURLS", "1"))   # sentido em que os dedos fecham
WRAP = os.environ.get("WRAP", "1") == "1"
WC = float(os.environ.get("WC", "1.15"))
WTH = tuple(float(v) for v in os.environ.get("WTH", "45,45,0").split(","))   # polegar atrás do copo
GCURL = float(os.environ.get("GCURL", "1.6"))   # dedos bem fechados atrás do copo
GSIGN = float(os.environ.get("GSIGN", "1"))   # sentido da inclinação do copo ao beber (no plano da tela)
HOLD_F = lambda sg: Vector((-sg, FRONT_Y * float(os.environ.get("HF", "0.25")), 0.0))
HOLD_N = lambda sg: Vector((sg * float(os.environ.get("HNX", "0")), FRONT_Y * float(os.environ.get("HNY", "1")), float(os.environ.get("HNZ", "0"))))


def glass_in_hand(side):
    """Centro do copo dentro do punho fechado (entre as falanges do meio e a palma)."""
    upd()
    _, pn, _ = hand_frame(side)
    mid = (pb["人指２" + side].head + pb["中指２" + side].head + pb["薬指２" + side].head + pb["小指２" + side].head) / 4
    base = (pb["人指１" + side].head + pb["小指１" + side].head) / 2
    f, _, _ = hand_frame(side)
    c = (base + f * float(os.environ.get("GF", "-0.25")) + pn * float(os.environ.get("GN", "0.35"))
         + Vector((0, 0, float(os.environ.get("GZ", "0.5")))))
    if os.environ.get("GDBG"):
        print("GDBG f", tuple(round(x, 2) for x in f), "pn", tuple(round(x, 2) for x in pn),
              "wrist", tuple(round(x, 2) for x in pb["手首" + side].head), "base", tuple(round(x, 2) for x in base),
              "tip", tuple(round(x, 2) for x in pb["中指３" + side].tail), "c", tuple(round(x, 2) for x in c))
    return arm.matrix_world @ c


# ---- poses por clipe (f = quadro, começando em 0)
def pose_idle(f, n):
    t = 2 * math.pi * f / n                      # loop perfeito
    arms_behind()
    rot("上半身2", FWD, 1.2 * math.sin(t))       # respiração
    rot("頭", Vector((0, 1, 0)), 2.0 * math.sin(t + 0.8))
    rot("頭", FWD, 1.0 * math.sin(t + 1.6))


def pose_drink(f, n):
    """Começa segurando o copo de lado (igual ao brinde), leva à boca pelo lado, bebe e volta à mesma pose."""
    lift = smooth(0, 10, f) - smooth(52, 64, f)
    tilt = smooth(10, 20, f) - smooth(40, 52, f)         # cabeça para trás enquanto bebe
    aim("腕.L", (0.22, -FRONT_Y * 0.35, -1.0)); aim("ひじ.L", (-0.05, -FRONT_Y * 0.9, -0.8))
    rot("上半身2", FWD, -6 * tilt)
    rot("頭", FWD, -22 * tilt)
    mouth, hsz = face_ref()
    hold = mouth + Vector((-HOLD_X * hsz, FRONT_Y * HOLD_D * hsz, HOLD_Z * hsz))
    wrist = mouth + Vector((-float(os.environ.get("WX", "1.0")) * hsz, FRONT_Y * 0.7 * hsz, -float(os.environ.get("WZ", "0.65")) * hsz))
    pole_low = wpos("腕.R") + Vector((-3.0, -FRONT_Y * 1.0, -8.0))
    pole_out = wpos("腕.R") + Vector((-8.0, FRONT_Y * 0.5, -2.0))
    two_bone(".R", hold.lerp(wrist, lift), pole_low.lerp(pole_out, lift))
    to_mouth = (mouth - wpos("手首.R")).normalized()
    ang = math.radians(float(os.environ.get("DTIP", "-70"))) * tilt * -FRONT_Y   # copo inclina: fundo sobe para a câmera
    R = Matrix.Rotation(ang, 3, "X")
    if WRAP:                                       # mesma pegada do brinde; a mão gira junto com o copo
        f0, n0 = Vector((float(os.environ.get("WI", "0.3")), FRONT_Y, 0)), Vector((1, 0, 0))
        f1 = Vector((float(os.environ.get("DFX", "0.3")), FRONT_Y * float(os.environ.get("DFY", "0.9")), float(os.environ.get("DFZ", "0.1"))))
        grip(".R", R @ f0.lerp(f1, lift), R @ n0, curl=WC, th=WTH)
    else:
        grip(".R", HOLD_F(-1).lerp(Vector((0.6, FRONT_Y * 0.4, 0.5)), lift), HOLD_N(-1).lerp(Vector((1, -FRONT_Y * 0.2, 0)), lift), curl=GCURL)
    if glass:
        lips = mouth + Vector((-0.1 * hsz, FRONT_Y * 0.35 * hsz, -0.05 * hsz))
        held = glass_in_hand(".R")
        glass.location = held if WRAP else held.lerp(lips, smooth(0.6, 1.0, lift) * 0.85)
        if WRAP:
            glass.rotation_euler = (ang, 0, 0)
            glass.location = held + Vector((0, 0, float(os.environ.get("DUP", "0.25")) * hsz * tilt))
        else:
            glass.rotation_euler = (0, math.radians(55 * tilt * GSIGN), 0)
        set_liquid(1 - smooth(12, 40, f))           # a bebida acaba enquanto ela bebe e o copo volta vazio


def pose_puke(f, n):
    lean = 35 + 40 * smooth(10, 15, f)
    rot("上半身", FWD, lean * 0.45)
    rot("上半身2", FWD, lean * 0.55)
    rot("頭", FWD, -25 + 50 * smooth(10, 15, f))   # olhando para a frente, depois cabeça baixa
    upd()
    for side, dx in ((".L", 0.9), (".R", -0.9)):
        tgt = px_to_world(HANDS_PX[0] + dx * 60, HANDS_PX[1], wpos("上半身").y + FRONT_Y * 2)
        ik(side, tgt, wpos("腕" + side) + Vector((dx * 4, -FRONT_Y * 2, 2)))


def pose_counter(f, n):
    """De frente, mãos apoiadas no balcão (camada FRONT); clip["drop"] = [[q, 0..1]] abaixa a cabeça até o balcão."""
    d = track(clip.get("drop", [[0, 0]]), f)[0]
    rot("上半身", FWD, 14 + 30 * d)
    rot("上半身2", FWD, 10 + 30 * d)
    rot("頭", FWD, -16 + 55 * d)
    upd()
    for side, (hx, hy) in zip((".L", ".R"), clip.get("hands_px", [[1315, 950], [665, 950]])):
        tgt = px_to_world(hx, hy - 40, wpos("上半身").y + FRONT_Y * 2)
        sg = 1 if side == ".L" else -1
        ik(side, tgt, wpos("腕" + side) + Vector((sg * 4, -FRONT_Y * 2, 1)))
        upd()
        grip(side, Vector((0, FRONT_Y * 0.7, -0.7)), Vector((0, 0, -1)), curl=0.35)   # palma no balcão, dedos para a câmera


def pose_chin(f, n):
    """Debruçada no balcão com o queixo apoiado no punho esquerdo (lado direito da tela); a direita solta no balcão.
    clip["chin"] = {"flat_px": [x, y], "roll": graus, "pitch": graus, "lean": graus}"""
    o = clip.get("chin", {})
    lean = o.get("lean", 24)
    rot("上半身", FWD, lean * 0.5)
    rot("上半身2", FWD, lean * 0.5)
    rot("頭", AXES["roll"], o.get("roll", -10))
    rot("頭", FWD, o.get("pitch", 4))
    upd()
    mouth, hsz = face_ref()
    wrist = mouth + Vector((0.55 * hsz, FRONT_Y * 0.9 * hsz, -1.55 * hsz))      # punho logo abaixo do queixo, na frente
    two_bone(".L", wrist, wpos("腕.L") + Vector((4, FRONT_Y * 2, -6)))
    upd()
    grip(".L", Vector((-0.45, -FRONT_Y * 0.25, 1)), Vector((-1, FRONT_Y * 0.3, 0)), curl=1.0)
    fx, fy = o.get("flat_px", [760, 880])
    tgt = px_to_world(fx, fy, wpos("上半身").y + FRONT_Y * 2)
    two_bone(".R", tgt, wpos("腕.R") + Vector((-5, FRONT_Y * 1, -3)))
    upd()
    grip(".R", Vector((0.5, FRONT_Y * 0.6, -0.5)), Vector((0, 0, -1)), curl=0.3)


def pose_sleep(f, n):
    """Debruçada no balcão, dormindo com a bochecha apoiada nos braços cruzados (como a Fam)."""
    E = os.environ
    br = 1.5 * math.sin(2 * math.pi * f / max(n, 1))
    rot("上半身", FWD, float(E.get("SL_L1", "22")))
    rot("上半身2", FWD, float(E.get("SL_L2", "22")) + br)
    rot("頭", AXES["roll"], float(E.get("SL_ROLL", "-28")))
    rot("頭", FWD, float(E.get("SL_PITCH", "-5")))
    upd()
    mouth, hsz = face_ref()
    dz = float(E.get("SL_DZ", "1.3")); dx = float(E.get("SL_DX", "1.3")); dy = float(E.get("SL_DY", "0.6"))
    for side, sg in ((".L", 1), (".R", -1)):        # punho do braço oposto, sob o queixo: braços cruzados
        wrist = mouth + Vector((-sg * dx * hsz, FRONT_Y * dy * hsz, -dz * hsz))
        two_bone(side, wrist, wpos("腕" + side) + Vector((sg * 6, FRONT_Y * 2, -4)))
        upd()
        grip(side, Vector((-sg, FRONT_Y * 0.2, 0)), Vector((0, 0, -1)), curl=float(E.get("SL_CURL", "1.0")))
        upd()


def track(tr, f):
    """Trilha [[quadro, v1, v2, ...], ...] -> valores interpolados com suavização (ease in/out)."""
    pts = sorted(tr, key=lambda p: p[0])
    if f <= pts[0][0]:
        return list(pts[0][1:])
    for a, b in zip(pts, pts[1:]):
        if a[0] <= f <= b[0]:
            t = (f - a[0]) / max(1e-6, b[0] - a[0])
            t = t * t * (3 - 2 * t)
            return [x + (y - x) * t for x, y in zip(a[1:], b[1:])]
    return list(pts[-1][1:])


AXES = {"pitch": FWD, "roll": Vector((0, 1, 0)) * FRONT_Y, "yaw": Vector((0, 0, 1))}


def face_ref():
    eye = (wpos("目.L") + wpos("目.R")) / 2
    hsz = (eye - wpos("頭")).length
    return eye + Vector((0, FRONT_Y * 0.6 * hsz, -1.0 * hsz)), hsz


def pose_keys(f, n):
    """Pose montada pelas trilhas de clip["keys"]:
      bones: {bone: {pitch|roll|yaw: [[q, graus], ...]}}   (eixos da tela; pitch + = inclina para a frente)
      arms:  {".R"|".L": [[q, x, z, peso], ...]}  pulso em unidades de cabeça a partir da boca
             (x + = para fora do lado daquele braço, z + = para cima); peso 0 = braço atrás das costas
    O balanço de respiração do idle vem sempre por baixo."""
    K = clip.get("keys", {})
    pose_idle(f, n)
    for bone, axes in K.get("bones", {}).items():
        for ax, tr in axes.items():
            rot(bone, AXES[ax], track(tr, f)[0])
    mouth, hsz = face_ref()
    for side, tr in K.get("arms", {}).items():
        v = track(tr, f)
        x, z, w = v[:3]
        depth = v[3] if len(v) > 3 else 2.5        # quanto o pulso fica à frente da boca (unidades de cabeça)
        if w <= 1e-3:
            continue
        sg = -1.0 if side == ".R" else 1.0
        behind = wpos("手首" + side)
        tgt = mouth + Vector((sg * x * hsz, FRONT_Y * depth * hsz, z * hsz))
        # cotovelo: para baixo e um pouco para fora; com o braço erguido, para o lado
        pole = Vector((sg * 8.0, FRONT_Y * 0.5, -2.0)) if z > 0 else Vector((sg * 3.0, -FRONT_Y * 1.0, -8.0))
        two_bone(side, behind.lerp(tgt, w), wpos("腕" + side) + pole)
        if K.get("glass", {}).get("hand") == side:                     # punho em volta do copo, polegar para cima
            if WRAP:                                   # mão do lado de fora do copo, dedos passam pela frente dele
                grip(side, Vector((-sg * float(os.environ.get("WI", "0.3")), FRONT_Y, float(os.environ.get("WU", "0.0")))),
                     Vector((-sg, 0, 0)), curl=WC, th=WTH)
            else:
                grip(side, HOLD_F(sg), HOLD_N(sg), curl=GCURL)
        elif side in K.get("claw", []):                                   # mão aberta em garra, palma para a câmera
            grip(side, Vector((sg * 0.25, 0, 1)), Vector((0, FRONT_Y, 0)), curl=0.6)
        else:
            aim("手首" + side, Vector((sg * 0.15, FRONT_Y * 0.35, 1.0)))
    if orb is not None:                            # chama sobre a palma da mão
        upd()
        side = K["orb"]["hand"]
        hf, hn, _ = hand_frame(side)
        c = (pb["中指１" + side].head + pb["手首" + side].head) / 2
        orb.location = arm.matrix_world @ (c - hn * 0.9 * hsz / max(arm.scale.x, 1e-6))
    if card is not None:                           # carta entre os pulsos, um pouco à frente
        upd()
        mid = (pb["手首.R"].head + pb["手首.L"].head) / 2
        card.location = arm.matrix_world @ mid + Vector((0, FRONT_Y * 0.35 * hsz, 0.35 * hsz))
    g = K.get("glass")
    if glass and g:
        side = g["hand"]
        pos = glass_in_hand(side)
        glass.rotation_euler = (0, 0, 0)
        hp = K.get("bones", {}).get("頭", {}).get("pitch")
        tilt = g["tilt"] if "tilt" in g else None
        if tilt is not None:
            glass.rotation_euler = (0, math.radians(track(tilt, f)[0] * GSIGN * (1 if side == ".R" else -1)), 0)
        elif hp:                                   # bebendo: a cabeça inclina para trás, o copo vira para a boca
            back = max(0.0, -track(hp, f)[0])
            glass.rotation_euler = (math.radians(-min(70.0, back * 2.5)) * -FRONT_Y, 0, 0)   # fundo sobe para a câmera
        if "fly" in g:                       # copo jogado para cima: [[q, dx, dz, giro], ...] a partir da mão
            dx, dz, spin = track(g["fly"], f)
            pos = pos + Vector((dx * hsz, 0, dz * hsz))
            glass.rotation_euler = (0, math.radians(spin), 0)
        glass.location = pos


POSES = {"idle": pose_idle, "drink": pose_drink, "puke_lean": pose_puke, "sleep": pose_sleep, "keys": pose_keys, "counter": pose_counter, "chin": pose_chin}

# ---------------------------------------------------------------- câmera (pose base = idle, quadro 0)
reset_pose()
pose_idle(0, 48)
bpy.ops.object.mode_set(mode="OBJECT"); upd()
dg = bpy.context.evaluated_depsgraph_get()
ev = mesh.evaluated_get(dg)
top = max((ev.matrix_world @ v.co).z for v in ev.data.vertices)
eye = ((wpos("目.L") + wpos("目.R")) / 2)
V = (top - eye.z) * VH / (FR["eye_y"] - FR["top_y"])          # altura do quadro no mundo
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
cam.data.type = "ORTHO"
cam.data.ortho_scale = V * VW / VH
sc.collection.objects.link(cam)
cam.location = (wpos("頭").x - (FR["center_x"] / VW - 0.5) * cam.data.ortho_scale,
                FRONT_Y * 50,
                eye.z - (0.5 - FR["eye_y"] / VH) * V)
cam.rotation_euler = (math.radians(90), 0, 0 if FRONT_Y < 0 else math.radians(180))
sc.camera = cam
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")


def px_to_world(px, py, depth_y, W=FW, H=FH):
    s = cam.data.ortho_scale
    return Vector((cam.location.x + (px / W - 0.5) * s, depth_y, cam.location.z + (0.5 - py / H) * s * H / W))


def world_to_px(p, W, H):
    s = cam.data.ortho_scale
    return ((p.x - cam.location.x) / s + 0.5) * W, (0.5 - (p.z - cam.location.z) / (s * H / W)) * H


sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(50), math.radians(-25), math.radians(-20 if FRONT_Y < 0 else 160))

for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        sc.render.engine = engine
        break
    except TypeError:
        pass
sc.eevee.taa_render_samples = 16
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"
if STYLE in ("C", "D"):                  # linhas internas (dobras e contornos de material), como traço de desenho
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = "ABSOLUTE"
    sc.render.line_thickness = 2.2 * sc.render.resolution_x / 2560
    ls = sc.view_layers[0].freestyle_settings.linesets[0] if sc.view_layers[0].freestyle_settings.linesets else sc.view_layers[0].freestyle_settings.linesets.new("L")
    ls.select_by_visibility = True
    ls.select_silhouette = False; ls.select_border = False
    ls.select_crease = STYLE == "C"; ls.select_material_boundary = True
    sc.view_layers[0].freestyle_settings.crease_angle = math.radians(125)
    if ls.linestyle is None:
        ls.linestyle = bpy.data.linestyles.new("Traço")
    ls.linestyle.color = OUTLINE
    ls.linestyle.thickness = 1.0

# ---------------------------------------------------------------- clipe
is_flip = clip["type"] == "flipbook"
W, H = (FW, FH) if is_flip else (VW, VH)
sc.render.resolution_x, sc.render.resolution_y = W, H
if clip["type"] == "video" and clip.get("size"):   # vídeo de evento com outro tamanho (largura do mundo igual)
    W, H = clip["size"]
    sc.render.resolution_x, sc.render.resolution_y = W, H
if clip["type"] == "still":            # ilustração fixa de corpo inteiro: tamanho próprio, Teto encaixada de fit[0] a fit[1] px na vertical
    W, H = clip["size"]
    sc.render.resolution_x, sc.render.resolution_y = W, H
    reset_pose(); ik_off(); POSES[clip["pose"]](0, clip["frames"])
    bpy.ops.object.mode_set(mode="OBJECT"); upd()
    _ev = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    _zs = [(_ev.matrix_world @ v.co).z for v in _ev.data.vertices]
    _top_px, _bot_px = clip["fit"]
    _hw = (max(_zs) - min(_zs)) * H / (_bot_px - _top_px)          # altura do quadro no mundo
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.ortho_scale = _hw * W / H                              # ortho_scale = largura (como no resto do script)
    cam.location = (wpos("頭").x + clip.get("dx", 0) / W * cam.data.ortho_scale, cam.location.y,
                    max(_zs) - (0.5 - _top_px / H) * _hw)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
HANDS_PX = (1180, 950)                 # mãos no balcão (camada FRONT do vômito da Fam)
pose_fn = POSES[clip["pose"]]
n = clip["frames"]
if clip["pose"] == "drink" or clip.get("keys", {}).get("glass"):
    make_glass()
if clip.get("keys", {}).get("orb"):
    make_orb(0.55 * face_ref()[1])
if clip.get("keys", {}).get("card"):
    _hsz = face_ref()[1]
    make_card(clip["keys"]["card"]["w"] * _hsz, clip["keys"]["card"]["h"] * _hsz)

if clip.get("anchor"):                 # vira a Teto de lado e posiciona o bone âncora no pixel pedido
    if clip["pose"] in ("puke_lean", "sleep"):
        _yaw = float(os.environ.get("SL_YAW", "-20")) if clip["pose"] == "sleep" else -50
        arm.rotation_euler = (0, 0, math.radians(_yaw * -FRONT_Y))
        upd()
    reset_pose(); ik_off()
    pose_fn(0, n)
    a = clip["anchor"]
    p = wpos(a["bone"])
    tx = px_to_world(a["x"], a["y"], p.y, W, H)
    arm.location += Vector((tx.x - p.x, 0, tx.z - p.z))
    upd()


base_loc, base_rot = arm.location.copy(), arm.rotation_euler.copy()
reset_pose(); ik_off(); pose_idle(0, 48)
pivot = wpos("頭")                      # a escala do corpo é feita em torno da cabeça (o pé fica fora do quadro)


def apply_obj(f):
    """clip["obj"]: [[q, dx_px, dy_px, giro_graus, escala_x, escala_z], ...] (px do vídeo; giro no plano da tela)."""
    tr = clip.get("obj")
    if not tr:
        return
    dx, dy, roll, sx, sz = track(tr, f)
    s_ = cam.data.ortho_scale
    arm.location = base_loc + Vector((dx / VW * s_ + (pivot.x - base_loc.x) * (1 - sx), 0,
                                      -dy / VW * s_ + (pivot.z - base_loc.z) * (1 - sz)))
    arm.rotation_euler = (base_rot.x, base_rot.y + math.radians(roll) * -FRONT_Y, base_rot.z)
    arm.scale = (sx, 1.0, sz)
    upd()


if clip.get("silhouette"):
    black = toon_material(bpy.data.materials.new("Silhouette"), color=(0.02, 0.01, 0.02, 1.0), flat=True)
    for sl in mesh.material_slots:
        if sl.material.name != "Outline":
            sl.material = black


def apply_shapes(f):
    for name, track in clip.get("shapes", {}).items():
        if name not in keys:
            raise SystemExit(f"shape key inexistente: {name!r}")
        pts = sorted(track)
        v = pts[0][1]
        for (f0, v0), (f1, v1) in zip(pts, pts[1:]):
            if f0 <= f <= f1:
                v = v0 + (v1 - v0) * (f - f0) / max(1, f1 - f0)
                break
            if f > f1:
                v = v1
        keys[name].value = v


def render_to(path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def render_front(path):
    """Só as mãos: o resto vira holdout (recorta as mãos atrás do corpo); contorno só nas mãos."""
    saved = [s.material for s in mesh.material_slots]
    for i, s in enumerate(mesh.material_slots):
        if s.material.name not in (HAND_MAT, "Outline"):
            s.material = holdout
    sol.vertex_group, sol.thickness_vertex_group = "hands", -0.5   # negativo: o contorno do resto do corpo fica escondido dentro dele
    _fs = sc.render.use_freestyle
    sc.render.use_freestyle = False          # as linhas do Freestyle ignoram o holdout: riscariam o balcão
    render_to(path)
    sc.render.use_freestyle = _fs
    sol.vertex_group, sol.thickness_vertex_group = "outline", 0.0
    for s, m in zip(mesh.material_slots, saved):
        s.material = m



# ---------------------------------------------------------------- sonda da boca (MOUTH_JSON=arquivo)
# Mede, por quadro, a caixa da boca em pixels do vídeo com a shape key あ em 0 / 0,4 / 1,0,
# e (MOUTH_SPRITES=pasta) renderiza as bocas A1 (あ 0,4) e A2 (あ 1,0) recortadas.
MOUTH_JSON = os.environ.get("MOUTH_JSON")
if MOUTH_JSON:
    basis = keys["Basis"].data
    a_key = keys["あ"].data
    mouth_v = [i for i in range(len(basis)) if (a_key[i].co - basis[i].co).length > 1e-4]

    def mouth_box():
        bpy.ops.object.mode_set(mode="OBJECT"); upd()
        dg2 = bpy.context.evaluated_depsgraph_get()
        me = mesh.evaluated_get(dg2).data
        pts = [world_to_px(mesh.matrix_world @ me.vertices[i].co, W, H) for i in mouth_v]
        bpy.context.view_layer.objects.active = arm
        bpy.ops.object.mode_set(mode="POSE")
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return [min(xs), min(ys), max(xs), max(ys)]

    res = []
    for f in range(n):
        reset_pose(); ik_off(); apply_obj(f); pose_fn(f, n); apply_shapes(f)
        base = keys["あ"].value
        row = {}
        for tag, wv in (("closed", 0.0), ("A1", 0.4), ("A2", 1.0)):
            keys["あ"].value = wv
            row[tag] = [round(v, 1) for v in mouth_box()]
        keys["あ"].value = base
        res.append(row)
    json.dump({"clip": clip_name, "W": W, "H": H, "frames": res}, open(MOUTH_JSON, "w"), indent=0)
    print("MOUTH OK", MOUTH_JSON, res[0])
    sdir = os.environ.get("MOUTH_SPRITES")
    if sdir:                                  # quadro 0 a 150% (espaço 3840x2160 da tabela): boca fechada, A1, A2
        sc.render.resolution_percentage = 150
        reset_pose(); ik_off(); apply_obj(0); pose_fn(0, n); apply_shapes(0)
        base = keys["あ"].value
        for tag, wv in (("closed", base), ("A1", max(base, 0.4)), ("A2", max(base, 1.0))):
            keys["あ"].value = wv
            render_to(os.path.join(os.path.abspath(sdir), tag + ".png"))
        print("MOUTH SPRITES OK", sdir)
    sys.exit(0)

frames = sorted({x - 1 for x in clip["textures"]["frames"]} | {e["frame"] - 1 for e in clip["textures"].get("extra", [])}) if is_flip else list(range(n))
if only is not None:
    frames = [f for f in frames if f in only] or only
os.makedirs(outdir, exist_ok=True)
for f in frames:
    reset_pose(); ik_off()
    apply_obj(f)
    pose_fn(f, n)
    apply_shapes(f)
    if is_flip:
        name = f"{f + 1:04d}.png"
        render_to(os.path.join(outdir, "BACK", name))
        if clip["textures"].get("layers", ["BACK", "FRONT"]) != ["BACK"]:
            render_front(os.path.join(outdir, "FRONT", name))
    else:
        render_to(os.path.join(outdir, f"{f:04d}.png"))
    print("QUADRO", clip_name, f, flush=True)

eyepx = world_to_px((wpos("目.L") + wpos("目.R")) / 2, W, H)
print("CLIPE OK", clip_name, len(frames), "quadros; olhos no pixel", [round(c) for c in eyepx])
