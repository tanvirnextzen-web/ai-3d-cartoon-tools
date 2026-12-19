"""Arif head Round 2: front/side/3-4/back + expression strip, grey bg."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import common as C
import cast

t0 = time.time()
a = C.script_args()
out = a[a.index('--out') + 1] if '--out' in a else 'renders/arif_head'
os.makedirs(out, exist_ok=True)

def hide_below(zmin=1.02):
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        zs = [(o.matrix_world @ Vector(c)).z for c in o.bound_box]
        if max(zs) < zmin:
            o.hide_render = True

def hair_rough():
    for m in bpy.data.materials:
        if 'hair' in m.name and m.use_nodes:
            for nd in m.node_tree.nodes:
                if nd.type == 'BSDF_PRINCIPLED' and 'Roughness' in nd.inputs:
                    nd.inputs['Roughness'].default_value = 0.55

C.reset_scene()
C.setup_render(900, 900, samples=32)
C.setup_world(bg='#8a8a8a', ambient=0.5)
C.add_lights()
cast.build('arif', location=(0, 0, 0))
hide_below()
hair_rough()
head_z = 1.23
cam = C.add_camera(lens=55)
shots = [('front', (0, -1.05, head_z)), ('side', (1.05, 0, head_z)),
         ('three_quarter', (0.74, -0.74, head_z + 0.08)),
         ('back', (0, 1.05, head_z))]
for name, loc in shots:
    cam.location = Vector(loc)
    C.aim(cam, Vector((0, 0, head_z)))
    print(f'[head] {name}: {C.render_still(os.path.join(out, f"arif_head_{name}.png")):.1f}s')

# expression strip: happy / surprised / mouth_D ("aa") side by side
C.reset_scene()
C.setup_render(1800, 700, samples=32)
C.setup_world(bg='#8a8a8a', ambient=0.5)
C.add_lights()
for i, expr in enumerate(('happy', 'surprised', 'mouth_D')):
    cast.build('arif', location=((i - 1) * 0.62, 0, 0))
    face = bpy.data.objects.get('Arif_face')
    if face and face.data.shape_keys:
        kb = face.data.shape_keys.key_blocks.get(expr)
        if kb:
            kb.value = 1.0
    # rename so next build gets fresh names handled by Blender suffixes
    for o in list(bpy.data.objects):
        if o.name.startswith('Arif'):
            o.name = o.name + f'_{i}'
hide_below()
hair_rough()
cam = C.add_camera(lens=50)
cam.location = Vector((0, -2.0, head_z))
C.aim(cam, Vector((0, 0, head_z)))
print(f'[head] expressions: {C.render_still(os.path.join(out, "arif_head_expressions.png")):.1f}s')
print(f'[head] total {time.time()-t0:.1f}s blender {bpy.app.version_string}')
