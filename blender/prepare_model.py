"""Prepara um modelo do HY 3D para o Mixamo e para a Unity (Blender em segundo plano).

Uso:
  blender.exe -b --factory-startup --python prepare_model.py -- <entrada.fbx|glb> <saida.fbx> <altura_m> <tris_alvo> <textura_px> <pasta_previas>

O que faz: importa, junta as malhas, põe os pés no chão e o centro no meio, escala para a altura pedida,
reduz os triângulos (Decimate, mantém as UVs), mantém só a textura de cor (reduzida) e exporta FBX com a
textura embutida (Y para cima, frente +Z: o padrão que o Mixamo e a Unity esperam). Gera prévias.
"""
import bpy, sys, os
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
src, dst, height, target_tris, tex_px, prev = a[0], a[1], float(a[2]), int(a[3]), int(a[4]), a[5]
name = os.path.splitext(os.path.basename(dst))[0]

bpy.ops.wm.read_factory_settings(use_empty=True)
if src.lower().endswith((".glb", ".gltf")):
    bpy.ops.import_scene.gltf(filepath=src)
else:
    bpy.ops.import_scene.fbx(filepath=src)

meshes = [o for o in bpy.data.objects if o.type == 'MESH']
for o in bpy.data.objects:
    o.select_set(o in meshes)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
obj.name = name
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# Pés no chão, centro no meio (x, y), altura pedida.
def bounds(o):
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector(map(min, *pts)), Vector(map(max, *pts))
mn, mx = bounds(obj)
s = height / (mx.z - mn.z)
obj.scale = (s, s, s)
bpy.ops.object.transform_apply(scale=True)
mn, mx = bounds(obj)
obj.location -= Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
bpy.ops.object.transform_apply(location=True)

# Reduz triângulos.
tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
ratio = min(1.0, target_tris / max(1, tris))
mod = obj.modifiers.new("Reduzir", 'DECIMATE')
mod.ratio = ratio
mod.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier=mod.name)
tris2 = sum(len(p.vertices) - 2 for p in obj.data.polygons)
print(f"[{name}] tris {tris} -> {tris2} (ratio {ratio:.4f}), altura {height} m")

# Só a cor: material simples com a textura base reduzida e salva ao lado do FBX.
base = None
mat = obj.data.materials[0] if obj.data.materials else None
if mat and mat.use_nodes:
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf and bsdf.inputs['Base Color'].is_linked:
        node = bsdf.inputs['Base Color'].links[0].from_node
        if node.type == 'TEX_IMAGE':
            base = node.image
if base is None:  # cai para a maior imagem sem "normal/metal/rough" no nome
    cands = [i for i in bpy.data.images if not any(k in i.name.lower() for k in ("normal", "metal", "rough"))]
    base = max(cands, key=lambda i: i.size[0]) if cands else None

new_mat = bpy.data.materials.new(name + "_Cor")
new_mat.use_nodes = True
nt = new_mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
bsdf.inputs['Roughness'].default_value = 1.0
if base is not None:
    img = base.copy()
    img.name = name + "_cor"
    img.scale(tex_px, tex_px)
    tex_path = os.path.join(os.path.dirname(dst), name + "_cor.png")
    img.filepath_raw = tex_path
    img.file_format = 'PNG'
    img.save()
    # Recarrega do arquivo: a cópia guarda o PNG 4K empacotado, que iria embutido no FBX.
    small = bpy.data.images.load(tex_path)
    small.name = name + "_cor_png"
    bpy.data.images.remove(img)
    tnode = nt.nodes.new('ShaderNodeTexImage')
    tnode.image = small
    nt.links.new(tnode.outputs['Color'], bsdf.inputs['Base Color'])
    print(f"[{name}] textura {base.size[0]}px -> {tex_px}px: {tex_path}")
obj.data.materials.clear()
obj.data.materials.append(new_mat)
for img in list(bpy.data.images):
    if img.users == 0:
        bpy.data.images.remove(img)

os.makedirs(os.path.dirname(dst), exist_ok=True)
bpy.ops.export_scene.fbx(filepath=dst, use_selection=False, object_types={'MESH'},
                         apply_scale_options='FBX_SCALE_ALL', axis_forward='-Z', axis_up='Y',
                         path_mode='COPY', embed_textures=True, mesh_smooth_type='FACE')
print(f"[{name}] exportado: {dst} ({os.path.getsize(dst) / 1e6:.1f} MB)")

# Prévias (frente, 3/4, rosto).
scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'
scn.display.shading.light = 'STUDIO'
scn.display.shading.color_type = 'TEXTURE'
scn.render.resolution_x = 600; scn.render.resolution_y = 800
scn.world = bpy.data.worlds.new("w")
mn, mx = bounds(obj)
center = (mn + mx) / 2
h = mx.z - mn.z
cd = bpy.data.cameras.new("cam"); cd.type = 'ORTHO'
cam = bpy.data.objects.new("cam", cd); scn.collection.objects.link(cam); scn.camera = cam
for label, d, sc, ctr in [("frente", Vector((0, -1, 0)), 1.15, center),
                          ("tres_quartos", Vector((0.7, -0.7, 0.15)), 1.15, center),
                          ("rosto", Vector((0.3, -1, 0.05)), 0.32, Vector((center.x, center.y, mx.z - h * 0.1)))]:
    cd.ortho_scale = h * sc
    cam.location = ctr + d.normalized() * h * 3
    cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scn.render.filepath = os.path.join(prev, f"{name}_{label}.png")
    bpy.ops.render.render(write_still=True)
print(f"[{name}] previas ok")
