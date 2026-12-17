"""Render de amostra da Teto no enquadramento do idle da Fam (2560x1440).

Shader toon (rampa de 2 tons sobre a textura, sem PBR), contorno por casco invertido,
câmera ortográfica frontal calibrada pelos bones (topo da cabeça ~8%, olhos ~32% da altura).

uso: blender -b --factory-startup --python render_sample.py -- <Teto.fbx> <pasta_texturas> <saida.png>
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

fbx, texdir, out = sys.argv[sys.argv.index("--") + 1:][:3]

# Material do FBX -> textura PSP (atlas): cabelo, rosto e corpo.
TEX_FOR_MAT = {
    "Main Hair": "CRM_TE_000_hai_00.png", "Twin Drills": "CRM_TE_000_hai_00.png",
    "Head": "CRM_TE_000_fac_00.png", "Brows": "CRM_TE_000_fac_00.png", "Eyes": "CRM_TE_000_fac_00.png",
    "Inner Mouth": "CRM_TE_000_fac_00.png", "Teeth": "CRM_TE_000_fac_00.png",
    "Body 1": "CRM_TE_000_bod_00.png", "Body 2": "CRM_TE_000_bod_00.png", "Body 3": "CRM_TE_000_bod_00.png",
    "Normal Hands": "CRM_TE_000_bod_00.png",
}
SHADOW = (0.72, 0.66, 0.78)      # tom da sombra (multiplica a textura), levemente arroxeado como na arte da Fam
OUTLINE = (0.08, 0.05, 0.07)     # cor do contorno
OUTLINE_W = 0.07                 # espessura do contorno (unidades do modelo, ~21 de altura)
FLAT_MATS = {"Head", "Eyes", "Brows", "Inner Mouth", "Teeth"}  # rosto sem rampa (luz chapada, estilo anime)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
for o in list(bpy.data.objects):
    if o.type in {"CAMERA", "LIGHT"}:
        bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
mesh = next(o for o in bpy.data.objects if o.type == "MESH")


def toon_material(mat, image, flat=False):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    n = nt.nodes.new
    tex = n("ShaderNodeTexImage"); tex.image = image; tex.interpolation = "Closest"  # pixels nítidos da era PSP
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
    outn = n("ShaderNodeOutputMaterial")
    L = nt.links.new
    L(dif.outputs["BSDF"], s2r.inputs["Shader"])
    L(s2r.outputs["Color"], ramp.inputs["Fac"])
    L(tex.outputs["Color"], mul.inputs["A"])
    L(ramp.outputs["Color"], mul.inputs["B"])
    L(mul.outputs["Result"], emi.inputs["Color"])
    L(tex.outputs["Alpha"], mix.inputs["Fac"])
    L(trn.outputs["BSDF"], mix.inputs[1])
    L(emi.outputs["Emission"], mix.inputs[2])
    L(mix.outputs["Shader"], outn.inputs["Surface"])
    mat.surface_render_method = "DITHERED"


images = {}
for slot in mesh.material_slots:
    m = slot.material
    fname = TEX_FOR_MAT.get(m.name)
    if not fname:
        print("AVISO: material sem textura:", m.name)
        continue
    if fname not in images:
        images[fname] = bpy.data.images.load(os.path.join(texdir, fname))
    toon_material(m, images[fname], flat=m.name in FLAT_MATS)

# Sombreamento suave (evita facetas de triângulo na rampa toon).
for poly in mesh.data.polygons:
    poly.use_smooth = True

# Contorno: casco invertido (Solidify com normais invertidas e só as faces de trás visíveis).
ol = bpy.data.materials.new("Outline")
ol.use_nodes = True
ol.use_backface_culling = True
e = ol.node_tree.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*OUTLINE, 1)
ol.node_tree.links.new(e.outputs["Emission"], ol.node_tree.nodes["Material Output"].inputs["Surface"])
mesh.data.materials.append(ol)
sol = mesh.modifiers.new("Outline", "SOLIDIFY")
sol.thickness = OUTLINE_W
sol.offset = 1
sol.use_flip_normals = True
sol.use_rim = False
sol.material_offset = len(mesh.data.materials) - 1

# Pose de idle: braços para baixo e um pouco para trás (a Fam fica com as mãos nas costas).
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="POSE")
pb = arm.pose.bones


def aim_bone(name, target_dir):
    """Gira o bone em torno da própria cabeça até apontar para target_dir (espaço do armature)."""
    b = pb[name]
    bpy.context.view_layer.update()
    head, tail = b.head.copy(), b.tail.copy()
    rot = (tail - head).normalized().rotation_difference(Vector(target_dir).normalized()).to_matrix().to_4x4()
    b.matrix = Matrix.Translation(head) @ rot @ Matrix.Translation(-head) @ b.matrix
    bpy.context.view_layer.update()


# Frente do modelo: lado para onde os olhos estão em relação ao centro da cabeça.
bpy.context.view_layer.update()
front_y = -1.0 if (pb["目.L"].head.y < pb["頭"].head.y) else 1.0
for side, sx in ((".L", 1), (".R", -1)):
    aim_bone("腕" + side, (sx * 0.22, -front_y * 0.35, -1.0))   # braço: para baixo, levemente para trás
    aim_bone("ひじ" + side, (sx * -0.05, -front_y * 0.9, -0.8))  # antebraço: dobra para trás do corpo
bpy.ops.object.mode_set(mode="OBJECT")
bpy.context.view_layer.update()

# Enquadramento: medidas pelo mesh deformado.
dg = bpy.context.evaluated_depsgraph_get()
ev = mesh.evaluated_get(dg)
zs = [(ev.matrix_world @ v.co).z for v in ev.data.vertices]
top = max(zs)
eye = (arm.matrix_world @ pb["目.L"].head).z
cx = (arm.matrix_world @ pb["頭"].head).x
W, H = 2560, 1440
ZOOM = float(os.environ.get("ZOOM", "1.0"))  # >1 aproxima (a Fam é desenhada com cabeça/ombros maiores)
V = (top - eye) / 0.24 / ZOOM               # altura visível do quadro no mundo
cam_data = bpy.data.cameras.new("Cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = V * W / H
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.scene.collection.objects.link(cam)
cam.location = (cx, front_y * 50, top - 0.42 * V)  # topo a 8% do quadro, centro a 50%
cam.rotation_euler = (math.radians(90), 0, 0 if front_y < 0 else math.radians(180))
bpy.context.scene.camera = cam

# Luz principal de cima/esquerda-frente (define onde cai a sombra da rampa).
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
bpy.context.scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(50), math.radians(-25), math.radians(-20 if front_y < 0 else 160))

sc = bpy.context.scene
for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        sc.render.engine = engine
        break
    except TypeError:
        pass
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.view_settings.view_transform = "Standard"    # cores da textura sem curva AgX
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RENDER OK", out, "front_y", front_y, "top", round(top, 3), "eye", round(eye, 3))
