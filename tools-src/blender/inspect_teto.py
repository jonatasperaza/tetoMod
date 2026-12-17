# Inspeciona o FBX da Teto: objetos, materiais, texturas, bones e shape keys.
import bpy, sys
fbx = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=fbx)
for o in bpy.data.objects:
    print("OBJ", o.name, o.type, "dims", tuple(round(d, 3) for d in o.dimensions), "loc", tuple(round(v, 3) for v in o.location), "rot", tuple(round(v, 3) for v in o.rotation_euler), "scale", tuple(round(v, 3) for v in o.scale))
    if o.type == "MESH":
        me = o.data
        print("  verts", len(me.vertices), "polys", len(me.polygons), "uv", [u.name for u in me.uv_layers])
        print("  shape keys", [k.name for k in me.shape_keys.key_blocks] if me.shape_keys else None)
        print("  vgroups", len(o.vertex_groups))
    if o.type == "ARMATURE":
        print("  bones", len(o.data.bones)); print("  ", [b.name for b in o.data.bones])
for m in bpy.data.materials:
    imgs = [n.image.filepath for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image] if m.use_nodes else []
    print("MAT", m.name, imgs)
