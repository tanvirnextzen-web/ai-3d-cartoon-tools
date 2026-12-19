"""imported.py: hand/agent-made Blender character models -> our rig contract.

A character modelled by hand in Blender (smooth film look) replaces the procedural
model automatically once its file exists:

    assets3d/<id>/<id>.blend      (or $CARTOON_ASSETS/<id>/<id>.blend)

What the file must contain is in blender/MODEL-SPEC.md. In short: one collection named
<id> with the meshes, joint marker empties J_<joint>, and the face shape keys
(happy, sad, ..., blink, mouth_A..H). This module builds OUR armature from the markers
(same bone names and axis conventions as the procedural cast, so animate.py works
unchanged), skins the meshes, wires the controls and writes the metadata.

Start from the template made by make_model_template.py (markers already placed on the
current procedural model) and check with validate_model.py.
"""
import os
import re

import bpy
from mathutils import Vector

import common as C
import rigkit as K
from puchu_model import add_driver

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VISEMES = tuple('mouth_' + c for c in 'ABCDEFGH')
EXPR_ORDER = ('happy', 'sad', 'scared', 'surprised', 'angry')
REQUIRED_EXPR = {'biped': ('happy', 'sad', 'scared', 'surprised', 'angry'),
                 'quadruped': ('happy', 'sad', 'scared', 'surprised')}
NON_DEFORM = ('root',)          # + every eye_* and lid_* bone
LID_RE = re.compile(r'_lid_([LR])$')
# lid rotation per control, same numbers as rigkit.wire_drivers (procedural people)
LID_COEFFS = {'blink': None, 'sad': -0.55, 'happy': -0.12, 'scared': 0.45,
              'surprised': 0.45, 'angry': -0.70}


def assets_dir():
    return os.environ.get('CARTOON_ASSETS') or os.path.join(ROOT, 'assets3d')


def asset_path(cid):
    return os.path.join(assets_dir(), cid, cid + '.blend')


def available(cid):
    return os.path.isfile(asset_path(cid))


# --------------------------------------------------------------------------
# joint markers
# --------------------------------------------------------------------------
def required_joints(kind):
    if kind == 'biped':
        j = ['hips', 'neck', 'head_top', 'mouth']
        for s in 'LR':
            j += [f'{n}_{s}' for n in ('eye', 'shoulder', 'elbow', 'wrist', 'hip', 'knee', 'ankle', 'toe')]
        return j
    j = ['body', 'neck', 'head_top', 'mouth', 'eye_L', 'eye_R']
    for leg in ('FL', 'FR', 'BL', 'BR'):
        j += [f'leg_{leg}', f'knee_{leg}', f'ankle_{leg}']
    return j


def optional_joints(kind):
    if kind == 'biped':
        return ['hand_tip_L', 'hand_tip_R']
    return ['ear_L', 'ear_R', 'ear_tip_L', 'ear_tip_R'] + [f'tail_{i}' for i in range(5)]


def base_name(name):
    """'J_hips.001' -> 'J_hips' (Blender renames on append when names collide)."""
    return re.sub(r'\.\d{3}$', '', name)


def joints_of(objects):
    return {base_name(o.name)[2:]: o.matrix_world.translation.copy()
            for o in objects if o.type == 'EMPTY' and base_name(o.name).startswith('J_')}


def biped_specs(J):
    up = Vector((0, 0, 1))
    hips, neck, top = J['hips'], J['neck'], J['head_top']
    s = [('root', (0, 0, 0), (0, 0, 0.2), None),
         ('hips', tuple(hips), tuple(hips + up * 0.12), 'root'),
         ('spine', tuple(hips + up * 0.02), tuple(neck - up * 0.01), 'hips'),
         ('head', tuple(neck), tuple(top), 'spine')]
    for side in 'LR':
        c = J[f'eye_{side}']
        s.append((f'eye_{side}', tuple(c), tuple(c - Vector((0, 0.08, 0))), 'head'))
        wr = J[f'wrist_{side}']
        tip = J.get(f'hand_tip_{side}', wr - up * 0.08)
        s += [(f'arm_{side}', tuple(J[f'shoulder_{side}']), tuple(J[f'elbow_{side}']), 'spine'),
              (f'forearm_{side}', tuple(J[f'elbow_{side}']), tuple(wr), f'arm_{side}'),
              (f'hand_{side}', tuple(wr), tuple(tip), f'forearm_{side}'),
              (f'leg_{side}', tuple(J[f'hip_{side}']), tuple(J[f'knee_{side}']), 'hips'),
              (f'shin_{side}', tuple(J[f'knee_{side}']), tuple(J[f'ankle_{side}']), f'leg_{side}'),
              (f'foot_{side}', tuple(J[f'ankle_{side}']), tuple(J[f'toe_{side}']), f'shin_{side}')]
    return s


def quad_specs(J):
    up = Vector((0, 0, 1))
    s = [('root', (0, 0, 0), (0, 0, 0.3), None),
         ('body', tuple(J['body']), tuple(J['body'] + up * 0.25), 'root'),
         ('head', tuple(J['neck']), tuple(J['head_top']), 'body')]
    for side in 'LR':
        c = J[f'eye_{side}']
        s.append((f'eye_{side}', tuple(c), tuple(c - Vector((0, 0.10, 0))), 'head'))
        if f'ear_{side}' in J and f'ear_tip_{side}' in J:
            s.append((f'ear_{side}', tuple(J[f'ear_{side}']), tuple(J[f'ear_tip_{side}']), 'head'))
    if all(f'tail_{i}' in J for i in range(5)):
        parent = 'body'
        for i in range(4):
            s.append((f'tail_{i + 1}', tuple(J[f'tail_{i}']), tuple(J[f'tail_{i + 1}']), parent))
            parent = f'tail_{i + 1}'
    for leg in ('FL', 'FR', 'BL', 'BR'):
        s += [(f'leg_{leg}', tuple(J[f'leg_{leg}']), tuple(J[f'knee_{leg}']), 'body'),
              (f'shin_{leg}', tuple(J[f'knee_{leg}']), tuple(J[f'ankle_{leg}']), f'leg_{leg}')]
    return s


# --------------------------------------------------------------------------
# loading
# --------------------------------------------------------------------------
def load_collection(cid, path=None):
    """Append collection <cid> (with everything it uses) from the asset file."""
    path = path or asset_path(cid)
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        if cid not in src.collections:
            raise RuntimeError(f'{path}: no collection named {cid!r} (found: {list(src.collections)})')
        dst.collections = [cid]
    coll = dst.collections[0]
    bpy.context.scene.collection.children.link(coll)
    bpy.context.view_layer.update()
    return coll


def lid_objects(meshes):
    """Eyelid shells <id>_lid_L / <id>_lid_R (rotated by lid bones), by side."""
    out = {}
    for o in meshes:
        m = LID_RE.search(base_name(o.name))
        if m:
            out[m.group(1)] = o
    return out


def shape_key_names(meshes):
    names = set()
    for o in meshes:
        if o.data.shape_keys:
            names.update(kb.name for kb in o.data.shape_keys.key_blocks)
    return names


def world_bounds(meshes):
    """(lowest z, highest z) over all meshes, world space."""
    zs = [(o.matrix_world @ Vector(corner)).z for o in meshes for corner in o.bound_box]
    return (min(zs), max(zs)) if zs else (0.0, 0.0)


def _clear_parent_keep(o):
    mw = o.matrix_world.copy()
    o.parent = None
    o.matrix_world = mw
    for m in [m for m in o.modifiers if m.type == 'ARMATURE']:
        o.modifiers.remove(m)


def _rigid_bone(o, bone_names):
    """Bone for a rigidly attached part: custom prop 'bone', or *_eye_L/R by name."""
    b = o.get('bone')
    if b:
        return b if b in bone_names else None
    m = re.search(r'_eye_([LR])$', base_name(o.name))
    if m and f'eye_{m.group(1)}' in bone_names:
        return f'eye_{m.group(1)}'
    m = LID_RE.search(base_name(o.name))
    if m and f'lid_{m.group(1)}' in bone_names:
        return f'lid_{m.group(1)}'
    return None


def build_imported(cid, kind, spec=None, location=(0, 0, 0), label=None, path=None):
    """Load assets3d/<cid>/<cid>.blend and return a rig that animate.py can drive."""
    spec = spec or {}
    label = label or spec.get('name') or cid.capitalize()
    coll = load_collection(cid, path)
    objs = list(coll.all_objects)
    J = joints_of(objs)
    missing = [j for j in required_joints(kind) if j not in J]
    if missing:
        raise RuntimeError(f'{cid}: missing joint markers: ' + ', '.join('J_' + m for m in missing))
    meshes = [o for o in objs if o.type == 'MESH']
    for o in meshes:                  # unparent first (keeps world placement) ...
        _clear_parent_keep(o)
    for arm in [o for o in objs if o.type == 'ARMATURE']:   # ... then drop any own rig
        bpy.data.objects.remove(arm, do_unlink=True)

    keys = shape_key_names(meshes)
    exprs = [e for e in EXPR_ORDER if e in keys]
    props = tuple(exprs) + ('blink',) + VISEMES + ('look_x', 'look_z')
    z_min, z_max = world_bounds(meshes)
    if kind == 'biped':
        hip_z = (J['hip_L'].z + J['hip_R'].z) / 2
        gait_T, gait_A = spec.get('gait_T', 0.95), spec.get('gait_A', 24.0)
    else:
        hip_z = sum(J[f'leg_{leg}'].z for leg in ('FL', 'FR', 'BL', 'BR')) / 4
        gait_T, gait_A = spec.get('gait_T', 0.70), spec.get('gait_A', 22.0)
    meta = {
        'cast_name': label, 'cast_kind': kind, 'gait': spec.get('gait', 'walk'),
        'height': z_max - min(0.0, z_min), 'hip_z': hip_z, 'gait_T': gait_T, 'gait_A': gait_A,
        'mouth_rest': list(J['mouth']), 'head_top': list(J['head_top']),
        'stoop': spec.get('stoop', 0.0), 'model_source': os.path.basename(path or asset_path(cid)),
    }
    specs = biped_specs(J) if kind == 'biped' else quad_specs(J)
    lids = lid_objects(meshes)
    if len(lids) == 2:          # eyelid shells: a lid bone per eye, at the eyeball centre
        for side in 'LR':
            c = J[f'eye_{side}']
            specs.append((f'lid_{side}', tuple(c), tuple(c - Vector((0, 0.08, 0))), 'head'))
    rig = K.build_armature(label, specs, props, meta)
    bone_names = set(rig.data.bones.keys())
    for b in rig.data.bones:
        if b.name in NON_DEFORM or b.name.startswith(('eye_', 'lid_')):
            b.use_deform = False

    # rigid parts (eyes, hair pieces, glasses, props) follow one bone
    skinned = []
    for o in meshes:
        b = _rigid_bone(o, bone_names)
        if b:
            K.parent_to_bone(o, rig, b)
        else:
            skinned.append(o)
    # skinned meshes: artist weights if the vertex groups use our bone names, else auto
    auto = []
    for o in skinned:
        if any(vg.name in bone_names for vg in o.vertex_groups):
            mw = o.matrix_world.copy()
            o.parent = rig
            o.matrix_world = mw
            mod = o.modifiers.new('Armature', 'ARMATURE')
            mod.object = rig
        else:
            auto.append(o)
    if auto:
        _auto_weights(auto, rig)
        for o in auto:
            tidy_weights(o, rig, J, kind)

    # controls: every shape key named like a control follows it
    for o in meshes:
        if not o.data.shape_keys:
            continue
        for kb in o.data.shape_keys.key_blocks:
            name = kb.name
            if name in ('blink_L', 'blink_R'):
                name = 'blink'
            if name in props:
                add_driver(kb, 'value', None, name, rig, [name])
    pb = rig.pose.bones
    for side, lid in lids.items():
        if f'lid_{side}' not in pb:
            continue
        # The shell is saved OPEN (rest = 0). It turns by the same angles as the procedural
        # lids: open angle `lid_open` (rad), closed at blink = 1, expressions tilt it.
        lo = float(lid.get('lid_open', 2.6))
        used = [k for k in LID_COEFFS if k in props]
        body = ''.join(f' {"+" if (LID_COEFFS[k] or -lo) >= 0 else "-"} {abs(LID_COEFFS[k] or -lo)}*{k}'
                       for k in used)
        add_driver(pb[f'lid_{side}'], 'rotation_euler', 0,
                   f'{lo} - max(0.0, min(3.05, {lo}{body}))', rig, used)
    for side, sx in (('L', 1), ('R', -1)):
        if f'eye_{side}' in pb:
            add_driver(pb[f'eye_{side}'], 'rotation_euler', 0, '-0.45*look_z', rig, ['look_z'])
            add_driver(pb[f'eye_{side}'], 'rotation_euler', 2, '-0.55*look_x', rig, ['look_x'])
        if f'ear_{side}' in pb:     # same ear acting as the procedural animals
            used = [e for e in ('scared', 'sad', 'surprised', 'happy') if e in props]
            if {'scared', 'sad', 'surprised'} <= set(used):
                add_driver(pb[f'ear_{side}'], 'rotation_euler', 0,
                           '-0.45*scared - 0.15*sad + 0.12*surprised', rig, ['scared', 'sad', 'surprised'])
            if {'sad', 'scared', 'happy'} <= set(used):
                add_driver(pb[f'ear_{side}'], 'rotation_euler', 2,
                           f'{-sx}*(0.55*sad + 0.25*scared - 0.10*happy)', rig, ['sad', 'scared', 'happy'])

    for o in [o for o in objs if o.type == 'EMPTY' and base_name(o.name).startswith('J_')]:
        bpy.data.objects.remove(o, do_unlink=True)
    h = meta['height']
    sh = C.add_contact_shadow(radius=0.30 * h if kind == 'biped' else 0.45 * h, opacity=0.36,
                              scale=(1.0, 0.8) if kind == 'biped' else (0.75, 1.15),
                              name=label + '_contact')
    K.parent_to_bone(sh, rig, 'root')
    rig.location = location
    bpy.context.view_layer.update()
    return rig


def _auto_weights(meshes, rig):
    """Blender's automatic (bone heat) weights; envelope weights if heat fails."""
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in meshes:
        o.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    failed = [o for o in meshes if not any(vg.name in rig.data.bones for vg in o.vertex_groups)]
    if failed:
        print('[imported] bone heat failed for ' + ', '.join(o.name for o in failed)
              + ': using envelope weights (fix the mesh: closed, no overlaps)')
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        for o in failed:
            o.select_set(True)
        rig.select_set(True)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.parent_set(type='ARMATURE_ENVELOPE')


def tidy_weights(obj, rig, J, kind, max_bones=4):
    """Clean automatic weights on a one-piece body (AI meshes): at most `max_bones`
    bones per vertex, tiny weights dropped, weights summing to 1, and for people the
    head moves as one piece (no cheek pulled by an arm) with a short blend at the neck.
    Animals skip the head rule (a raised tail can be higher than the neck)."""
    deform = [b.name for b in rig.data.bones if b.use_deform]
    groups = {vg.name: vg for vg in obj.vertex_groups if vg.name in deform}
    if 'head' not in groups:
        groups['head'] = obj.vertex_groups.new(name='head')
    gi = {vg.index: name for name, vg in groups.items()}
    neck = J['neck'].z
    height = max(1e-6, J['head_top'].z)
    if kind == 'biped':
        sh = max(J['shoulder_L'].z, J['shoulder_R'].z)
    else:
        sh = J['body'].z
    z1 = neck + 0.01 * height                       # above: head only
    z0 = max(neck - 0.04 * height, sh + 0.01 * height)   # below: untouched
    z0 = min(z0, z1 - 1e-4)
    mw = obj.matrix_world
    changed = 0
    for v in obj.data.vertices:
        w = {gi[g.group]: g.weight for g in v.groups if g.group in gi and g.weight > 0.0}
        z = (mw @ v.co).z
        t = 1.0 if z >= z1 else (0.0 if z <= z0 else (z - z0) / (z1 - z0))
        if kind != 'biped':
            t = 0.0
        if t > 0.0:
            total = sum(w.values()) or 1.0
            w = {k: (1.0 - t) * x / total for k, x in w.items()}
            w['head'] = w.get('head', 0.0) + t
        w = dict(sorted(w.items(), key=lambda kv: -kv[1])[:max_bones])
        w = {k: x for k, x in w.items() if x >= 0.01}
        total = sum(w.values())
        if total <= 0.0:
            continue                                # left for zero_weight_vertices to report
        for name, vg in groups.items():
            x = w.get(name, 0.0) / total
            if x > 0.0:
                vg.add([v.index], x, 'REPLACE')
            elif any(g.group == vg.index for g in v.groups):
                vg.remove([v.index])
        changed += 1
    return changed


def zero_weight_vertices(obj):
    """Vertices of a skinned mesh that no deforming bone moves (they'd stay behind)."""
    if not any(m.type == 'ARMATURE' for m in obj.modifiers):
        return 0
    rig = obj.parent
    deform = {b.name for b in rig.data.bones if b.use_deform} if rig and rig.type == 'ARMATURE' else set()
    idx = {vg.index for vg in obj.vertex_groups if vg.name in deform}
    return sum(1 for v in obj.data.vertices
               if not any(g.group in idx and g.weight > 0.001 for g in v.groups))
