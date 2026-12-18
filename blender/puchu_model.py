"""puchu_model.py — procedural 3D পুচু (Puchu), the orange tabby.

Identity reference (LOCKED, do not redesign): cartoon/characters/profile/puchu/
(PROFILE.md colours, front.svg / left.svg / right.svg). Orange tabby, white
chest/belly/paws/tail tip, big green eyes, pink nose + inner ears, forehead and
back stripes, white whiskers, dark ink outline.

Model: rigid toon parts parented to an armature + a skinned tail.
  Bones : root, body, head, ear_L/R, eyeS_L/R (depth scale), eye_L/R, lid_L/R, lidlo_L/R, tail_1..4,
          leg_FL/FR/BL/BR (upper) + shin_FL/FR/BL/BR (lower + paw).
          Every bone's local X = world X, so rotation_euler.x is a side-view
          pitch (+ = tip swings backwards/down for legs, see animate code).
  Rig custom properties (keyframe these, 0..1):
          happy, sad, scared, surprised   expressions (face shape keys + lids + ears)
          blink                           both eyelids closed at 1
          mouth_A .. mouth_H              Rhubarb lip-sync shapes (X = all zero)
          look_x, look_z                  eye direction, -1..1
  Face mesh 'Puchu_face' (brows, mouth, tongue) carries shape keys with the same
  names, driven by the rig properties (simple-expression drivers: no Python
  auto-run needed).

Puchu faces -Y, stands on z=0, ~1.3 units to the ear tips.

Two builds (UPGRADE-SOFT P7). Chosen by `-- --puchu anatomy` or CARTOON_PUCHU=anatomy:
  chibi    (default) big round head on a short body: the version Tanvir has seen.
  anatomy  stylized cat anatomy: longer body with back curve, chest and belly tuck,
           longer striped legs with visible joints and toes, a neck, a slightly
           smaller head (same face, eyes and expressions), bigger ears, a longer
           curved tail with stripe rings. Same bones and rig properties, so walk,
           lip-sync and expressions work unchanged. Draft until Tanvir approves the
           sheet; chibi stays the fallback.

Run standalone to render approval stills + expression sheets:
    blender -b --factory-startup --offline-mode --python-exit-code 1 \
        -P blender/puchu_model.py -- --out renders/puchu
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import common as C  # noqa: E402
import sheets  # noqa: E402

PAL = {
    'fur': '#f7a94b', 'stripe': '#d96f16', 'white': '#fffaf0', 'cream': '#ffeedd',
    'eye': '#ffffff', 'iris_in': '#5fc97c', 'iris_out': '#14532d', 'pupil': '#141414',
    'shine': '#ffffff', 'nose': '#e75480', 'ear_in': '#f59bb6', 'blush': '#ffb09a',
    'mouth': '#5c1a28', 'tongue': '#ff7f9b', 'brow': '#b4561c', 'pad': '#f49ab4',
    'whisker': '#ffffff',
}
SOFT = C.STYLE == 'soft'
if SOFT:   # UPGRADE-SOFT P2: deeper, saturated orange (the first soft render was pale)
    PAL.update({'fur': '#f28a22', 'stripe': '#c2530a', 'nose': '#f06c93', 'whisker': '#fff6ea'})
MUZZLE_R = (0.088, 0.062, 0.067) if SOFT else (0.078, 0.055, 0.060)
WHISKER_R = 0.0034 if SOFT else 0.0055

def _pick_build():
    a = C.script_args()
    v = a[a.index('--puchu') + 1] if '--puchu' in a and a.index('--puchu') + 1 < len(a) else None
    v = (v or os.environ.get('CARTOON_PUCHU') or 'chibi').strip().lower()
    if v not in ('chibi', 'anatomy'):
        print(f'[puchu] unknown build {v!r}, using chibi')
        v = 'chibi'
    return v


BUILD = _pick_build()
ANAT = BUILD == 'anatomy'

HEAD_C = Vector((0.0, -0.30, 0.86))
HEAD_R = Vector((0.38, 0.335, 0.345))
BODY_C = Vector((0.0, 0.22, 0.47))
BODY_R = Vector((0.27, 0.43, 0.26))
EYE_R = 0.105
EYE_X, EYE_Z = 0.145, 0.905
EYE_DEPTH = 0.70        # eyes are flattened front-to-back (side view: no bulge past the muzzle)
LID_CLOSED_UP = 1.20    # upper-lid angle (rad) when blink = 1: edge meets the lower lid
LID_OPEN_LO, LID_CLOSED_LO = 3.00, 1.89   # lower lid: hidden below the eye -> up to meet
MOUTH_Z = 0.700

EXPRESSIONS = ('happy', 'sad', 'scared', 'surprised')
VISEMES = tuple('mouth_' + c for c in 'ABCDEFGH')
RIG_PROPS = EXPRESSIONS + ('blink',) + VISEMES + ('look_x', 'look_z')

LEGS = {  # name: (x, y, shoulder_z, upper radius(t), lower radius)
    'FL': (0.135, -0.07, 0.42, lambda t: 0.068, 0.060),
    'FR': (-0.135, -0.07, 0.42, lambda t: 0.068, 0.060),
    'BL': (0.150, 0.50, 0.44, lambda t: 0.092 - 0.026 * t, 0.062),
    'BR': (-0.150, 0.50, 0.44, lambda t: 0.092 - 0.026 * t, 0.062),
}
KNEE_Z, ANKLE_Z = 0.215, 0.06
KNEE = {leg: (0.0, KNEE_Z) for leg in LEGS}     # per leg: (knee y offset, knee z)
TAIL_CTRL = [(0, 0.56, 0.52), (0, 0.72, 0.57), (0, 0.85, 0.68), (0, 0.91, 0.84),
             (0, 0.89, 1.00), (0, 0.80, 1.10)]
TAIL_R = lambda t: 0.048 + 0.020 * math.sin(math.pi * min(1.0, t * 1.15))  # noqa: E731
TAIL_RINGS, TAIL_TIP = (0.34, 0.50, 0.65), 0.80
BODY_STRIPES = (-0.05, 0.24, 0.52)
EAR_SCALE = 1.0
HIP_Z, GAIT_T, GAIT_A, HEIGHT = 0.42, 0.70, 22.0, 1.31
SHADOW = dict(radius=0.62, scale=(0.75, 1.15), y=0.18)
VIEW_TGT = Vector((0.0, 0.10, 0.62))   # approval camera target (full body)

# head group (head, face, eyes, lids, ears, muzzle, whiskers) as one rigid block:
# anatomy moves it up/forward onto a neck and scales it a little; chibi = identity
HEAD_PIVOT = Vector((0.0, -0.12, 0.64))     # head bone root
HEAD_SCALE, HEAD_TO = 1.0, HEAD_PIVOT.copy()

if ANAT:
    BODY_C = Vector((0.0, 0.26, 0.60))
    BODY_R = Vector((0.24, 0.50, 0.23))
    LEGS = {
        'FL': (0.120, -0.14, 0.58, lambda t: 0.060 - 0.006 * t, 0.050),
        'FR': (-0.120, -0.14, 0.58, lambda t: 0.060 - 0.006 * t, 0.050),
        'BL': (0.140, 0.60, 0.60, lambda t: 0.090 - 0.034 * t, 0.050),
        'BR': (-0.140, 0.60, 0.60, lambda t: 0.090 - 0.034 * t, 0.050),
    }
    ANKLE_Z = 0.07
    # front: elbow slightly back; hind: knee forward (the paw lands under the hip)
    KNEE = {'FL': (0.03, 0.32), 'FR': (0.03, 0.32), 'BL': (-0.07, 0.36), 'BR': (-0.07, 0.36)}
    TAIL_CTRL = [(0, 0.70, 0.66), (0, 0.92, 0.70), (0, 1.10, 0.80), (0, 1.20, 0.98),
                 (0, 1.18, 1.16), (0, 1.06, 1.28), (0, 0.95, 1.30)]
    TAIL_R = lambda t: 0.040 + 0.012 * math.sin(math.pi * min(1.0, t * 1.1))  # noqa: E731
    TAIL_RINGS, TAIL_TIP = (0.20, 0.32, 0.44, 0.56, 0.68), 0.86
    BODY_STRIPES = (-0.32, -0.08, 0.16, 0.40, 0.64)
    EAR_SCALE = 1.25
    HEAD_SCALE, HEAD_TO = 0.84, Vector((0.0, -0.24, 0.80))
    HIP_Z, GAIT_T = 0.58, 0.76
    SHADOW = dict(radius=0.70, scale=(0.62, 1.35), y=0.24)
    VIEW_TGT = Vector((0.0, 0.22, 0.72))

HT = Matrix.Translation(HEAD_TO) @ Matrix.Scale(HEAD_SCALE, 4) @ Matrix.Translation(-HEAD_PIVOT)
HEAD_BONES = ('head', 'ear_', 'eyeS_', 'eye_', 'lid_', 'lidlo_')


def ht(v):
    """Rest position of a head-group point in the chosen build (chibi: unchanged)."""
    return (HT @ Vector(v)) if ANAT else Vector(v)


def _ear_tip_z():
    return ht((0.27 + 0.08 * (EAR_SCALE - 1), -0.27, 1.07 + 0.24 * EAR_SCALE)).z


if ANAT:
    HEIGHT = round(max(_ear_tip_z(), max(p[2] for p in TAIL_CTRL)), 3)


# --------------------------------------------------------------------------
# geometry helpers
# --------------------------------------------------------------------------
def head_surface(x, z):
    """Point + outward normal on the front of the head ellipsoid at (x, z)."""
    nx = (x - HEAD_C.x) / HEAD_R.x
    nz = (z - HEAD_C.z) / HEAD_R.z
    ny = -math.sqrt(max(0.0, 1.0 - nx * nx - nz * nz))
    p = Vector((x, HEAD_C.y + ny * HEAD_R.y, z))
    n = Vector((nx / HEAD_R.x, ny / HEAD_R.y, nz / HEAD_R.z)).normalized()
    return p, n


def surface_frame(x, z, out=0.0):
    """4x4 frame on the face: local x ~ world X, z ~ up, -y = outward normal."""
    p, n = head_surface(x, z)
    ly = -n
    lz = (Vector((0, 0, 1)) - ly * ly.z).normalized()
    lx = ly.cross(lz)
    m = Matrix((lx, ly, lz)).transposed().to_4x4()
    return Matrix.Translation(p + n * out) @ m


def merge(dst, src, mat_index=0, matrix=None):
    vmap = {}
    for v in src.verts:
        vmap[v] = dst.verts.new(matrix @ v.co if matrix else v.co)
    for f in src.faces:
        nf = dst.faces.new([vmap[v] for v in f.verts])
        nf.material_index = mat_index
        nf.smooth = True
    src.free()
    return dst


def cap_bm(radius, theta, rings=10, segs=40, axis=Vector((0, -1, 0))):
    """Spherical cap of half-angle theta around `axis` (default -Y)."""
    bm = bmesh.new()
    rot = Vector((0, -1, 0)).rotation_difference(axis).to_matrix()
    pole = bm.verts.new(rot @ Vector((0, -radius, 0)))
    prev = None
    for i in range(1, rings + 1):
        a = theta * i / rings
        ring = [bm.verts.new(rot @ Vector((radius * math.sin(a) * math.cos(2 * math.pi * j / segs),
                                           -radius * math.cos(a),
                                           radius * math.sin(a) * math.sin(2 * math.pi * j / segs))))
                for j in range(segs)]
        for j in range(segs):
            j2 = (j + 1) % segs
            if prev is None:
                bm.faces.new((pole, ring[j2], ring[j]))
            else:
                bm.faces.new((prev[j], prev[j2], ring[j2], ring[j]))
        prev = ring
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:   # outward normals (away from sphere centre)
        if f.normal.dot(f.calc_center_median()) < 0:
            f.normal_flip()
    return bm


def mats(obj, *materials):
    return C.assign(obj, *materials)


# --------------------------------------------------------------------------
# materials (shared)
# --------------------------------------------------------------------------
def build_materials():
    M = {}
    M['fur'] = C.toon_material('Puchu_fur', PAL['fur'], layers=[
        ('white', PAL['white'], 0.5), ('stripe', PAL['stripe'], 0.5), ('blush', PAL['blush'], 0.5)])
    M['fur_plain'] = C.toon_material('Puchu_fur_plain', PAL['fur'])
    M['white'] = C.toon_material('Puchu_white', PAL['white'], shade_tint=(0.86, 0.80, 0.80))
    M['cream'] = C.toon_material('Puchu_cream', PAL['cream'], shade_tint=(0.88, 0.80, 0.78))
    M['eye'] = C.toon_material('Puchu_eye', PAL['eye'], shade_tint=(0.86, 0.88, 0.92), highlight=0.0)
    # lids: no shine and a softer shade band, so a closed eye reads as skin, not a ball
    M['lid'] = C.toon_material('Puchu_lid', PAL['fur'], band=0.30, highlight=0.0)
    M['lash'] = C.toon_material('Puchu_lash', '#2a1a1f', flat=True)
    M['iris'] = C.gradient_material('Puchu_iris', PAL['iris_in'], PAL['iris_out'], 'rad')
    M['pupil'] = C.toon_material('Puchu_pupil', PAL['pupil'], flat=True)
    M['shine'] = C.toon_material('Puchu_shine', PAL['shine'], flat=True)
    M['nose'] = C.toon_material('Puchu_nose', PAL['nose'], highlight=0.35)
    M['ear_in'] = C.toon_material('Puchu_ear_in', PAL['ear_in'])
    M['mouth'] = C.toon_material('Puchu_mouth', PAL['mouth'], flat=True)
    M['tongue'] = C.toon_material('Puchu_tongue', PAL['tongue'])
    M['brow'] = C.toon_material('Puchu_brow', PAL['brow'], flat=True)
    M['pad'] = C.toon_material('Puchu_pad', PAL['pad'])
    M['whisker'] = C.toon_material('Puchu_whisker', PAL['whisker'], flat=True)
    M['tail'] = C.toon_material('Puchu_tail', PAL['fur'], layers=[
        ('white', PAL['white'], 0.5), ('stripe', PAL['stripe'], 0.5)])
    return M


# --------------------------------------------------------------------------
# armature
# --------------------------------------------------------------------------
def _tail_points(n=5):
    pts = C.smooth_path(TAIL_CTRL, samples=97)
    return [pts[round(i * 96 / (n - 1))] for i in range(n)]


def bone_specs():
    eye_p, eye_n = head_surface(EYE_X, EYE_Z)
    eye_c = eye_p - eye_n * 0.030
    specs = [
        ('root', (0, 0, 0), (0, 0, 0.3), None),
        ('body', tuple(BODY_C), (BODY_C.x, BODY_C.y, BODY_C.z + 0.25), 'root'),
        ('head', (0, -0.12, 0.64), (0, -0.30, 1.12), 'body'),
    ]
    for side, sx in (('L', 1), ('R', -1)):
        specs += [
            (f'ear_{side}', (sx * 0.19, -0.27, 1.09), (sx * 0.27, -0.27, 1.31), 'head'),
            # eyeS = static depth scale (EYE_DEPTH, set by a constant driver): children
            # rotate on a sphere and are flattened afterwards, so iris + lids stay on the eye
            (f'eyeS_{side}', (sx * eye_c.x, eye_c.y, eye_c.z), (sx * eye_c.x, eye_c.y - 0.12, eye_c.z), 'head'),
            (f'eye_{side}', (sx * eye_c.x, eye_c.y, eye_c.z), (sx * eye_c.x, eye_c.y - 0.12, eye_c.z), f'eyeS_{side}'),
            (f'lid_{side}', (sx * eye_c.x, eye_c.y, eye_c.z), (sx * eye_c.x, eye_c.y - 0.10, eye_c.z), f'eyeS_{side}'),
            (f'lidlo_{side}', (sx * eye_c.x, eye_c.y, eye_c.z), (sx * eye_c.x, eye_c.y - 0.10, eye_c.z), f'eyeS_{side}'),
        ]
    tp = _tail_points()
    parent = 'body'
    for i in range(4):
        specs.append((f'tail_{i + 1}', tuple(tp[i]), tuple(tp[i + 1]), parent))
        parent = f'tail_{i + 1}'
    for leg, (x, y, sz, _, _) in LEGS.items():
        kdy, kz = KNEE[leg]
        specs.append((f'leg_{leg}', (x, y, sz), (x, y + kdy, kz), 'body'))
        specs.append((f'shin_{leg}', (x, y + kdy, kz), (x, y, ANKLE_Z), f'leg_{leg}'))
    if ANAT:   # head group moved/scaled as one block (see HT)
        specs = [(n, tuple(ht(h)), tuple(ht(t)), par) if n.startswith(HEAD_BONES) else (n, h, t, par)
                 for n, h, t, par in specs]
    return specs, eye_c


def build_armature(name='Puchu'):
    data = bpy.data.armatures.new(name + '_rig')
    rig = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    specs, eye_c = bone_specs()
    for bname, head, tail, parent in specs:
        eb = data.edit_bones.new(bname)
        eb.head, eb.tail = Vector(head), Vector(tail)
        ydir = (eb.tail - eb.head).normalized()
        eb.align_roll(Vector((1, 0, 0)).cross(ydir))   # local X = world X
        if parent:
            eb.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in rig.pose.bones:
        pb.rotation_mode = 'XYZ'
    data.display_type = 'STICK'
    rig.show_in_front = True
    for p in RIG_PROPS:
        rig[p] = 0.0
        lo = -1.0 if p.startswith('look') else 0.0
        rig.id_properties_ui(p).update(min=lo, max=1.0, soft_min=lo, soft_max=1.0)
    return rig, eye_c


def parent_to_bone(obj, rig, bone_name):
    """Rigid parent keeping the object's current world placement (rest pose)."""
    bone = rig.data.bones[bone_name]
    obj.parent = rig
    obj.parent_type = 'BONE'
    obj.parent_bone = bone_name
    tail_mat = rig.matrix_world @ bone.matrix_local @ Matrix.Translation((0, bone.length, 0))
    obj.matrix_parent_inverse = tail_mat.inverted()


def add_driver(owner, path, index, expr, rig, props):
    fc = owner.driver_add(path, index) if index is not None else owner.driver_add(path)
    for m in list(fc.modifiers):
        fc.modifiers.remove(m)
    drv = fc.driver
    drv.type = 'SCRIPTED'
    for p in props:
        var = drv.variables.new()
        var.name = p
        var.type = 'SINGLE_PROP'
        var.targets[0].id_type = 'OBJECT'
        var.targets[0].id = rig
        var.targets[0].data_path = f'["{p}"]'
    drv.expression = expr
    return drv


# --------------------------------------------------------------------------
# body parts
# --------------------------------------------------------------------------
def build_head(M):
    head = C.ellipsoid('Puchu_head', HEAD_R, center=HEAD_C, subdiv=6)
    mats(head, M['fur'])

    def n_of(co):
        return Vector(((co.x - HEAD_C.x) / HEAD_R.x, (co.y - HEAD_C.y) / HEAD_R.y,
                       (co.z - HEAD_C.z) / HEAD_R.z))

    def stripe(co):
        n = n_of(co)
        front = C.smoothstep(0.80, 0.40, n.y)
        best = 0.0
        for cx, zmin, w in ((0.0, 0.40, 0.085), (0.26, 0.55, 0.075), (-0.26, 0.55, 0.075)):
            c = cx + 0.25 * cx * (0.75 - n.z)          # side stripes fan out downwards
            taper = C.smoothstep(zmin, zmin + 0.22, n.z)
            best = max(best, (1 - abs(n.x - c) / w) * taper)
        return best * front

    def white(co):
        n = n_of(co)
        return C.smoothstep(-0.80, -0.93, n.z) * C.smoothstep(0.1, -0.4, n.y)

    def blush(co):
        n = n_of(co)
        if n.y > -0.2:
            return 0.0
        d = math.hypot((abs(n.x) - 0.58) / 0.16, (n.z + 0.20) / 0.10)
        return max(0.0, 1.0 - d * 0.5)

    C.point_attr_from(head, 'stripe', stripe)
    C.point_attr_from(head, 'white', white)
    C.point_attr_from(head, 'blush', blush)
    C.add_outline(head, 0.012)

    # cheek fur tufts (two spikes a side, like the 2D sheet). Flat front-to-back and
    # rooted inside the head, so the side profile shows no round bump (UPGRADE-SOFT P2)
    bm = bmesh.new()
    for sx in (1, -1):
        for z0, dz, ln in ((0.80, -0.10, 0.13), (0.71, -0.20, 0.11)):
            base = Vector((sx * 0.31, HEAD_C.y - 0.05, z0))
            d = Vector((sx * 1.0, -0.15, dz)).normalized()
            pts = [base, base + d * ln * 0.5, base + d * ln]
            tb, _ = C.tube_bm(pts, lambda t: 0.048 * (1 - t) + 0.005, segments=16, cap_rings=3)
            C.transform_bm(tb, lambda co, b=base: Vector((co.x, b.y + (co.y - b.y) * 0.45, co.z)))
            merge(bm, tb)
    tufts = C.bm_object(bm, 'Puchu_cheeks')
    mats(tufts, M['fur_plain'])
    C.add_outline(tufts, 0.010)
    return head, tufts


def build_muzzle(M):
    bm = bmesh.new()
    for sx in (1, -1):
        frame = surface_frame(sx * 0.060, 0.748, out=0.030)
        merge(bm, C.ellipsoid_bm(MUZZLE_R, subdiv=4), 0, frame)
    nose_frame = surface_frame(0.0, 0.800, out=0.069 if SOFT else 0.062)   # sits on the bigger muzzle

    def nose_shape(n):
        return Vector((n.x * (0.55 + 0.45 * (n.z + 1) / 2), n.y, n.z))
    merge(bm, C.ellipsoid_bm((0.050, 0.030, 0.033), subdiv=4, deform=nose_shape), 1, nose_frame)
    muzzle = C.bm_object(bm, 'Puchu_muzzle')
    mats(muzzle, M['cream'], M['nose'])
    C.add_outline(muzzle, 0.008)
    return muzzle


def build_whiskers(M):
    bm = bmesh.new()
    for sx in (1, -1):
        for dz, curve in ((0.035, 0.03), (0.0, 0.0), (-0.035, -0.03)):
            start = surface_frame(sx * 0.10, 0.75 + dz * 0.5, out=0.02) @ Vector((0, 0, 0))
            end = start + Vector((sx * 0.26, -0.02, dz * 1.5))
            mid = (start + end) / 2 + Vector((0, 0, curve))
            pts = C.smooth_path([start, mid, end], samples=12)
            tb, _ = C.tube_bm(pts, lambda t: WHISKER_R * (1 - 0.6 * t), segments=8, cap_rings=2)
            merge(bm, tb)
    wh = C.bm_object(bm, 'Puchu_whiskers')
    mats(wh, M['whisker'])
    C.add_outline(wh, 0.0035)
    return wh


def build_eyes(M, eye_c):
    """Returns ({side: sclera}, {side: iris}, {side: (upper lid, lower lid, lash)}).

    Everything is modelled as spheres around the eye centre; the eyeS bone flattens
    it front-to-back in the pose (EYE_DEPTH).
    """
    scleras, irises, lids = {}, {}, {}
    for side, sx in (('L', 1), ('R', -1)):
        c = Vector((sx * eye_c.x, eye_c.y, eye_c.z))
        to_c = Matrix.Translation(c)
        sclera = C.bm_object(C.ellipsoid_bm((EYE_R,) * 3, subdiv=4, center=tuple(c)), f'Puchu_eye_{side}')
        mats(sclera, M['eye'])
        C.add_outline(sclera, 0.010)
        scleras[side] = sclera
        bm = bmesh.new()
        iris_theta = math.asin(0.64)
        merge(bm, cap_bm(EYE_R * 1.004, iris_theta, rings=12), 0, to_c)
        merge(bm, cap_bm(EYE_R * 1.008, math.asin(0.33), rings=6), 1, to_c)
        # highlights: big upper-right, small lower-left (as in the 2D sheet)
        for (ax, az, size) in ((0.30, 0.32, 0.17), (-0.25, -0.22, 0.08)):
            axis = Vector((ax, -1.0, az)).normalized()
            merge(bm, cap_bm(EYE_R * 1.012, size, rings=4, segs=20, axis=axis), 2, to_c)
        obj = C.bm_object(bm, f'Puchu_iris_{side}')
        # radial gradient attribute for the iris (0 centre -> 1 rim)
        vals = []
        for v in obj.data.vertices:
            d = (v.co - c).normalized()
            ang = math.acos(max(-1.0, min(1.0, -d.y)))
            vals.append(min(1.0, (ang / iris_theta) ** 1.6))
        C.set_point_attr(obj, 'rad', vals)
        mats(obj, M['iris'], M['pupil'], M['shine'])
        irises[side] = obj

        # upper lid: hemispherical shell, modelled closed (covering the front); its
        # lower rim is the moving lid edge. Lower lid: same, slightly smaller, rises
        # from below on a blink. They meet a bit below the eye centre.
        lid = C.bm_object(merge(bmesh.new(), cap_bm(EYE_R * 1.05, math.radians(92), rings=14),
                                0, to_c), f'Puchu_lid_{side}')
        mats(lid, M['lid'])
        C.add_outline(lid, 0.008)
        lid_lo = C.bm_object(merge(bmesh.new(), cap_bm(EYE_R * 1.035, math.radians(92), rings=14),
                                   0, to_c), f'Puchu_lidlo_{side}')
        mats(lid_lo, M['lid'])
        C.add_outline(lid_lo, 0.008)

        # lash line on the upper lid's edge (a soft "‿" when closed). Hidden inside the
        # eyeball (centre r 0.86, tube max 0.0085 < EYE_R) until the 'show' shape key
        # pushes it out onto the lid surface (r 1.065) on a blink.
        arc = [c + Vector((math.cos(a), 0.0, math.sin(a))) * EYE_R * 0.86
               for a in (math.radians(200 + 140 * i / 24) for i in range(25))]
        tb, _ = C.tube_bm(arc, lambda t: 0.0025 + 0.0060 * math.sin(math.pi * t) ** 0.6,
                          segments=8, cap_rings=2)
        lash = C.bm_object(tb, f'Puchu_lash_{side}')
        mats(lash, M['lash'])
        lash.shape_key_add(name='Basis')
        show = lash.shape_key_add(name='show', from_mix=False)
        k = 1.065 / 0.86
        for i, v in enumerate(lash.data.vertices):
            show.data[i].co = c + (v.co - c) * k
        lids[side] = (lid, lid_lo, lash)
    return scleras, irises, lids


def build_ears(M):
    ears = {}
    for side, sx in (('L', 1), ('R', -1)):
        bm = bmesh.new()
        outer, _ = C.tube_bm([(0, 0, 0), (0, 0, 0.12), (0, 0, 0.24)],
                             lambda t: 0.115 * (1 - t) ** 0.85 + 0.010, segments=24, cap_rings=4)
        C.transform_bm(outer, lambda co: Vector((co.x, co.y * 0.42, co.z)))
        merge(bm, outer, 0)
        inner, _ = C.tube_bm([(0, 0, 0.02), (0, 0, 0.11), (0, 0, 0.20)],
                             lambda t: 0.075 * (1 - t) ** 0.85 + 0.008, segments=20, cap_rings=3)
        C.transform_bm(inner, lambda co: Vector((co.x, co.y * 0.30 - 0.026, co.z)))
        merge(bm, inner, 1)
        if EAR_SCALE != 1.0:   # anatomy: bigger ears, scaled about their base
            C.transform_bm(bm, lambda co: co * EAR_SCALE)
        m = (Matrix.Translation((sx * 0.19, -0.27, 1.07))
             @ Matrix.Rotation(math.radians(sx * 18), 4, 'Y')
             @ Matrix.Rotation(math.radians(-8), 4, 'X'))
        C.transform_bm(bm, lambda co: m @ co)
        ear = C.bm_object(bm, f'Puchu_ear_{side}')
        mats(ear, M['fur_plain'], M['ear_in'])
        C.add_outline(ear, 0.010)
        ears[side] = ear
    return ears


def _anatomy_body(n):
    """Unit-sphere deform: deeper chest, belly tucked up towards the hips, gentle
    back curve, slightly wider haunches (front = -y)."""
    x, y, z = n.x, n.y, n.z
    if z < 0:
        z -= 0.16 * C.smoothstep(-0.1, -0.7, y) * (-z)           # deep chest
        z += 0.34 * C.smoothstep(0.0, 0.75, y) * (-z)            # belly tuck
    if z > 0:
        z += 0.06 * math.cos(math.pi * y * 0.5) * z              # back curve
    x *= 1.0 + 0.10 * C.smoothstep(0.25, 0.85, y)                # haunches
    return Vector((x, y, z))


def build_body(M):
    body = C.ellipsoid('Puchu_body', BODY_R, center=BODY_C, subdiv=6,
                       deform=_anatomy_body if ANAT else None)
    mats(body, M['fur'])

    def n_of(co):
        return Vector(((co.x - BODY_C.x) / BODY_R.x, (co.y - BODY_C.y) / BODY_R.y,
                       (co.z - BODY_C.z) / BODY_R.z))

    def white(co):
        n = n_of(co)
        belly = C.smoothstep(-0.30, -0.55, n.z)
        chest = C.smoothstep(-0.55, -0.85, n.y) * C.smoothstep(0.45, 0.15, n.z)
        return max(belly, chest)

    def stripe(co):
        n = n_of(co)
        vertical = C.smoothstep(-0.05, 0.25, n.z)
        best = 0.0
        for c in BODY_STRIPES:
            cc = c + 0.10 * (n.z - 0.6)
            best = max(best, (1 - abs(n.y - cc) / 0.085) * vertical)
        return best

    C.point_attr_from(body, 'white', white)
    C.point_attr_from(body, 'stripe', stripe)
    C.point_attr_from(body, 'blush', lambda co: 0.0)
    C.add_outline(body, 0.012)
    return body


def _leg_stripes(obj, z0, z1, rings):
    """Anatomy: tabby rings across a leg segment (fractions of z0 -> z1)."""
    def stripe(co):
        if z1 == z0:
            return 0.0
        t = (co.z - z0) / (z1 - z0)
        return max(max(0.0, 1 - abs(t - c) / 0.07) for c in rings)
    C.point_attr_from(obj, 'stripe', stripe)
    C.point_attr_from(obj, 'white', lambda co: 0.0)
    C.point_attr_from(obj, 'blush', lambda co: 0.0)


def build_legs(M):
    legs = {}
    for leg, (x, y, sz, r_up, r_lo) in LEGS.items():
        kdy, kz = KNEE[leg]
        knee = (x, y + kdy, kz)
        up_bm, _ = C.tube_bm([(x, y, sz), (x, y + kdy / 2, (sz + kz) / 2), knee], r_up,
                             segments=20, cap_rings=4)
        upper = C.bm_object(up_bm, f'Puchu_leg_{leg}')
        if ANAT:   # painted stripes on the legs (layered fur material)
            mats(upper, M['fur'])
            _leg_stripes(upper, sz, kz, (0.45, 0.78))
        else:
            mats(upper, M['fur_plain'])
        C.add_outline(upper, 0.011)

        bm = bmesh.new()
        # anatomy: the shin tapers to a slimmer wrist above the paw (visible joint)
        lo_r = (lambda t: r_lo * (1.0 - 0.22 * t)) if ANAT else (lambda t: r_lo)
        lo_bm, _ = C.tube_bm([knee, (x, y + kdy / 2, (kz + ANKLE_Z) / 2), (x, y, ANKLE_Z + 0.02)],
                             lo_r, segments=20, cap_rings=4)
        merge(bm, lo_bm, 0)
        if ANAT:   # smaller paw + four toe beans along the front
            merge(bm, C.ellipsoid_bm((0.066, 0.080, 0.042), subdiv=3, center=(x, y - 0.022, 0.042)), 1)
            for tx in (-0.042, -0.014, 0.014, 0.042):
                merge(bm, C.ellipsoid_bm((0.022, 0.024, 0.021), subdiv=2,
                                         center=(x + tx, y - 0.086, 0.030)), 1)
        else:
            merge(bm, C.ellipsoid_bm((0.078, 0.092, 0.050), subdiv=3, center=(x, y - 0.025, 0.048)), 1)
        for px in (-0.026, 0.026):
            merge(bm, C.ellipsoid_bm((0.020, 0.012, 0.012), subdiv=2,
                                     center=(x + px, y - (0.104 if ANAT else 0.112), 0.026)), 2)
        lower = C.bm_object(bm, f'Puchu_shin_{leg}')
        if ANAT:
            mats(lower, M['fur'], M['white'], M['pad'])
            _leg_stripes(lower, kz, ANKLE_Z, (0.35, 0.65))
        else:
            mats(lower, M['fur_plain'], M['white'], M['pad'])
        C.add_outline(lower, 0.010)
        legs[leg] = (upper, lower)
    return legs


def build_neck(M):
    """Anatomy only: furry neck from inside the chest up into the head, white in
    front (continues the white chest). Rides on the head bone."""
    a, b, c = Vector((0.0, -0.12, 0.66)), Vector((0.0, -0.26, 0.84)), Vector((0.0, -0.33, 0.92))
    bm, _ = C.tube_bm([a, b, c], lambda t: 0.118 + 0.010 * t, segments=24, cap_rings=4)
    neck = C.bm_object(bm, 'Puchu_neck')
    mats(neck, M['fur'])

    def front(co):   # how far in front of the neck axis (axis y at this height)
        t = max(0.0, min(1.0, (co.z - a.z) / (c.z - a.z)))
        ay = a.y + (c.y - a.y) * t
        return C.smoothstep(0.02, 0.08, ay - co.y)
    C.point_attr_from(neck, 'white', front)
    C.point_attr_from(neck, 'stripe', lambda co: 0.0)
    C.point_attr_from(neck, 'blush', lambda co: 0.0)
    C.add_outline(neck, 0.011)
    return neck


def build_tail(M, rig):
    pts = C.smooth_path(TAIL_CTRL, samples=40)
    bm, param = C.tube_bm(pts, TAIL_R, segments=20, cap_rings=6)
    tail = C.bm_object(bm, 'Puchu_tail')
    mats(tail, M['tail'])
    C.set_point_attr(tail, 'white', [C.smoothstep(TAIL_TIP, TAIL_TIP + 0.04, t) for t in param])
    C.set_point_attr(tail, 'stripe', [
        max(max(0.0, 1 - abs(t - c) / 0.04) for c in TAIL_RINGS) for t in param])
    groups = [tail.vertex_groups.new(name=f'tail_{i + 1}') for i in range(4)]
    for vi, t in enumerate(param):
        s = t * 4
        ws = [max(0.0, 1 - abs(s - (i + 0.5))) for i in range(4)]
        if s < 0.5:
            ws[0] = 1.0
        if s > 3.5:
            ws[3] = 1.0
        tot = sum(ws) or 1.0
        for g, w in zip(groups, ws):
            if w > 0:
                g.add([vi], w / tot, 'REPLACE')
    tail.parent = rig
    mod = tail.modifiers.new('Armature', 'ARMATURE')
    mod.object = rig
    C.add_outline(tail, 0.011)
    return tail


# --------------------------------------------------------------------------
# face mesh with shape keys (brows, mouth, tongue)
# --------------------------------------------------------------------------
def _mouth_local(n, part, w, h, smile=0.0, tongue_up=0.0):
    """Unit-sphere vertex n -> mouth-local position for an opening (w wide, h tall)."""
    if part == 'mouth':
        x = n.x * w
        z = -h * (1 - n.z) / 2
        z += smile * h * 0.45 * (n.x ** 2)                 # corners up (+) / down (-)
        y = n.y * 0.010
    else:  # tongue
        x = n.x * w * 0.58
        zc = -h * (0.74 - 0.30 * tongue_up)
        z = zc + n.z * h * 0.20
        y = n.y * 0.006 - 0.006
    y += 1.5 * z * z + 1.2 * x * x                         # follow the face curvature
    return Vector((x, y, z))


MOUTH_SHAPES = {   # name: (width, height, smile, tongue_up)
    'basis': (0.040, 0.006, 0.0, 0.0),
    'mouth_A': (0.036, 0.004, 0.0, 0.0),   # M B P — closed
    'mouth_B': (0.052, 0.072, 0.1, 0.0),   # slightly open
    'mouth_C': (0.062, 0.104, 0.1, 0.0),   # open (EH)
    'mouth_D': (0.070, 0.140, 0.1, 0.0),   # wide open (AA)
    'mouth_E': (0.046, 0.112, 0.0, 0.0),   # rounded (AO / ER)
    'mouth_F': (0.032, 0.078, 0.0, 0.0),   # puckered (UW / OO)
    'mouth_G': (0.058, 0.064, 0.0, 0.0),   # F / V
    'mouth_H': (0.058, 0.100, 0.0, 1.0),   # L — tongue up
    'happy': (0.078, 0.110, 1.1, 0.0),
    'sad': (0.046, 0.068, -1.4, 0.0),
    'scared': (0.072, 0.105, -0.9, 0.0),
    'surprised': (0.048, 0.125, 0.0, 0.0),
}

BROW_SHAPES = {   # name: (raise, inner tilt deg, extra arch)
    'basis': (0.0, 0.0, 0.0),
    'happy': (0.040, -6.0, 0.016),
    'sad': (0.018, 22.0, -0.006),
    'scared': (0.050, 18.0, 0.004),
    'surprised': (0.070, 0.0, 0.016),
}


def _brow_local(co, sx, raise_, tilt_deg, arch, half_w=0.068):
    x, y, z = co
    z += arch * (1 - (x / half_w) ** 2)
    t = math.radians(tilt_deg) * sx            # + raises the inner (nose-side) end
    x, z = x * math.cos(t) + z * math.sin(t), -x * math.sin(t) + z * math.cos(t)
    return Vector((x, y, z + raise_))


def build_face(M):
    """One mesh: 2 brows (mat 0), mouth (mat 1), tongue (mat 2) + shape keys."""
    parts = []   # (local verts, faces, frame, mat, kind, side)

    def bm_data(bm):
        bm.verts.index_update()
        vs = [v.co.copy() for v in bm.verts]
        fs = [[v.index for v in f.verts] for f in bm.faces]
        bm.free()
        return vs, fs

    for side, sx in (('L', 1), ('R', -1)):
        pts = [Vector((x, 0, 0.010 * (1 - (x / 0.068) ** 2))) for x in
               [-0.068 + 0.136 * i / 10 for i in range(11)]]
        bm, _ = C.tube_bm(pts, lambda t: 0.009 + 0.008 * math.sin(math.pi * t), segments=12,
                          cap_rings=3)
        C.transform_bm(bm, lambda co: Vector((co.x, co.y * 0.55, co.z)))
        vs, fs = bm_data(bm)
        parts.append((vs, fs, surface_frame(sx * (EYE_X + 0.006), EYE_Z + 0.142, out=0.004),
                      0, 'brow', sx))

    mouth_frame = surface_frame(0.0, MOUTH_Z, out=0.003)
    for kind, mat in (('mouth', 1), ('tongue', 2)):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        vs, fs = bm_data(bm)
        parts.append((vs, fs, mouth_frame, mat, kind, 0))

    def positions(shape):
        out = []
        for vs, fs, frame, mat, kind, sx in parts:
            for co in vs:
                if kind == 'brow':
                    b = BROW_SHAPES.get(shape, BROW_SHAPES['basis'])
                    loc = _brow_local(co, sx, *b)
                else:
                    w, h, smile, tup = MOUTH_SHAPES.get(shape, MOUTH_SHAPES['basis'])
                    loc = _mouth_local(co, kind, w, h, smile, tup)
                out.append(frame @ loc)
        return out

    verts = positions('basis')
    faces, mat_idx, off = [], [], 0
    for vs, fs, frame, mat, kind, sx in parts:
        faces += [[i + off for i in f] for f in fs]
        mat_idx += [mat] * len(fs)
        off += len(vs)
    mesh = bpy.data.meshes.new('Puchu_face')
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    mesh.polygons.foreach_set('material_index', mat_idx)
    mesh.polygons.foreach_set('use_smooth', [True] * len(faces))
    mesh.update()
    face = bpy.data.objects.new('Puchu_face', mesh)
    bpy.context.scene.collection.objects.link(face)
    mats(face, M['brow'], M['mouth'], M['tongue'])
    # consistent outward normals
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    face.shape_key_add(name='Basis', from_mix=False)
    for name in EXPRESSIONS + VISEMES:
        kb = face.shape_key_add(name=name, from_mix=False)
        if name in VISEMES:
            # visemes move only the mouth; brows stay at basis
            pos = positions(name)
            nb = sum(len(p[0]) for p in parts if p[4] == 'brow')
            pos[:nb] = verts[:nb]
        else:
            pos = positions(name)
        kb.data.foreach_set('co', [c for v in pos for c in v])
    C.add_outline(face, 0.006)
    return face


# --------------------------------------------------------------------------
# assembly
# --------------------------------------------------------------------------
def build_puchu(name='Puchu', location=(0, 0, 0)):
    M = build_materials()
    rig, eye_c = build_armature(name)
    head, tufts = build_head(M)
    muzzle = build_muzzle(M)
    whiskers = build_whiskers(M)
    scleras, irises, lids = build_eyes(M, eye_c)
    ears = build_ears(M)
    body = build_body(M)
    legs = build_legs(M)
    face = build_face(M)
    build_tail(M, rig)          # skinned to tail_1..4, parented to the rig

    if ANAT:   # move + scale the whole head group onto the neck (bones did the same)
        group = [head, tufts, muzzle, whiskers, face]
        for side in 'LR':
            group += [scleras[side], irises[side], ears[side], *lids[side]]
        for obj in group:
            obj.matrix_world = HT @ obj.matrix_world
        parent_to_bone(build_neck(M), rig, 'head')
    for obj in (head, tufts, muzzle, whiskers, face):
        parent_to_bone(obj, rig, 'head')
    parent_to_bone(body, rig, 'body')
    for side in 'LR':
        lid, lid_lo, lash = lids[side]
        parent_to_bone(scleras[side], rig, f'eyeS_{side}')
        parent_to_bone(irises[side], rig, f'eye_{side}')
        parent_to_bone(lid, rig, f'lid_{side}')
        parent_to_bone(lash, rig, f'lid_{side}')
        parent_to_bone(lid_lo, rig, f'lidlo_{side}')
        add_driver(lash.data.shape_keys.key_blocks['show'], 'value', None,
                   'min(1.0, 3.0*blink)', rig, ['blink'])
        parent_to_bone(ears[side], rig, f'ear_{side}')
    for leg, (upper, lower) in legs.items():
        parent_to_bone(upper, rig, f'leg_{leg}')
        parent_to_bone(lower, rig, f'shin_{leg}')

    # drivers: face shape keys follow the rig properties of the same name
    for name_ in EXPRESSIONS + VISEMES:
        add_driver(face.data.shape_keys.key_blocks[name_], 'value', None, name_, rig, [name_])
    pb = rig.pose.bones
    # upper lid: open 2.6 rad (tucked up and back); blink brings its edge down to
    # LID_CLOSED_UP where it meets the lower lid. sad/happy/scared/surprised unchanged.
    lid_expr = (f'-max({LID_CLOSED_UP}, min(3.05, 2.6 - {2.6 - LID_CLOSED_UP:.2f}*blink - 0.55*sad'
                ' - 0.12*happy + 0.45*scared + 0.45*surprised))')
    lid_vars = ['blink', 'sad', 'happy', 'scared', 'surprised']
    lo_expr = f'{LID_OPEN_LO} - {LID_OPEN_LO - LID_CLOSED_LO:.2f}*blink'
    for side, sx in (('L', 1), ('R', -1)):
        add_driver(pb[f'eyeS_{side}'], 'scale', 1, f'{EYE_DEPTH}', rig, [])
        add_driver(pb[f'lid_{side}'], 'rotation_euler', 0, lid_expr, rig, lid_vars)
        add_driver(pb[f'lidlo_{side}'], 'rotation_euler', 0, lo_expr, rig, ['blink'])
        add_driver(pb[f'eye_{side}'], 'rotation_euler', 0, '-0.45*look_z', rig, ['look_z'])
        add_driver(pb[f'eye_{side}'], 'rotation_euler', 2, '-0.55*look_x', rig, ['look_x'])
        add_driver(pb[f'ear_{side}'], 'rotation_euler', 0,
                   '-0.45*scared - 0.15*sad + 0.12*surprised', rig, ['scared', 'sad', 'surprised'])
        add_driver(pb[f'ear_{side}'], 'rotation_euler', 2,
                   f'{-sx}*(0.55*sad + 0.25*scared - 0.10*happy)', rig, ['sad', 'scared', 'happy'])

    shadow = C.add_contact_shadow(radius=SHADOW['radius'], opacity=0.38, scale=SHADOW['scale'],
                                  name=name + '_contact')
    shadow.location = (0, SHADOW['y'], 0.002)
    parent_to_bone(shadow, rig, 'root')

    rig['puchu_build'] = BUILD
    rig.location = location
    bpy.context.view_layer.update()
    return rig


def rig_meta():
    """Shared cast metadata (animate.py, cast_sheet.py) for the chosen build."""
    p, n = head_surface(0.0, MOUTH_Z)
    mouth = p + n * 0.01 + Vector((0, 0, -0.02))
    return {'height': HEIGHT, 'hip_z': HIP_Z, 'gait_T': GAIT_T, 'gait_A': GAIT_A,
            'mouth_rest': list(ht(mouth)),
            'head_top': list(ht((0.0, HEAD_C.y, HEAD_C.z + HEAD_R.z)))}


def set_pose(rig, **props):
    for k, v in props.items():
        rig[k] = float(v)
    rig.update_tag()
    bpy.context.view_layer.update()


def clear_pose(rig):
    set_pose(rig, **{p: 0.0 for p in RIG_PROPS})


# --------------------------------------------------------------------------
# approval stills
# --------------------------------------------------------------------------
def render_approval(out_dir):
    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    C.reset_scene()
    C.setup_render(1080, 1080, samples=24)
    C.setup_world()
    C.add_lights()
    C.add_ground()
    rig = build_puchu()
    cam = C.add_camera()

    report = []
    T = VIEW_TGT
    views = {
        'front': ((0, -3.7, 0.80 + T.z - 0.62), tuple(T)),
        'side': ((3.7, T.y, 0.80 + T.z - 0.62), tuple(T)),
        'back': ((0, 3.9 + T.y - 0.10, 0.85 + T.z - 0.62), tuple(T)),
        'three_quarter': ((2.5, -2.8, 1.05 + T.z - 0.62), (0, T.y - 0.05, T.z - 0.02)),
    }
    for view, (loc, tgt) in views.items():
        cam.location = loc
        C.aim(cam, tgt)
        secs = C.render_still(os.path.join(out_dir, f'puchu_{view}.png'))
        report.append(f'{view}: {secs:.1f}s')

    # expression + mouth close-ups
    bpy.context.scene.render.resolution_x = bpy.context.scene.render.resolution_y = 560
    cam.data.lens = 62
    face_c = ht((0.0, -0.30, 0.84))
    cam.location = face_c + Vector((0.0, -1.9, 0.08)) * HEAD_SCALE
    C.aim(cam, face_c)
    shots = [('neutral', {}), ('happy', {'happy': 1}), ('sad', {'sad': 1}),
             ('scared', {'scared': 1}), ('surprised', {'surprised': 1}),
             ('blink', {'blink': 1}), ('look_left', {'look_x': -1}), ('look_up', {'look_z': 1})]
    shots += [(v, {v: 1}) for v in VISEMES]
    for name_, props in shots:
        clear_pose(rig)
        set_pose(rig, **props)
        secs = C.render_still(os.path.join(out_dir, f'face_{name_}.png'))
        report.append(f'face {name_}: {secs:.1f}s')
    clear_pose(rig)

    # labelled review sheets (Bangla + English)
    P = lambda n: os.path.join(out_dir, n)  # noqa: E731
    tag = ' (anatomy খসড়া)' if ANAT else ''
    sheets.make_sheet([(P(f'puchu_{v}.png'), bn, en) for v, bn, en in (
        ('front', 'সামনে', 'front'), ('side', 'পাশ', 'side'), ('back', 'পেছন', 'back'),
        ('three_quarter', 'তিন-চতুর্থাংশ', '3/4'))],
        P('puchu_turnaround.png'), cols=4, cell=640, title=f'পুচু{tag} — 3D মডেল টেস্ট (turnaround)')
    sheets.make_sheet([(P(f'face_{n}.png'), bn, en) for n, bn, en in (
        ('neutral', 'স্বাভাবিক', 'neutral'), ('happy', 'খুশি', 'happy'), ('sad', 'দুঃখ', 'sad'),
        ('scared', 'ভয়', 'scared'), ('surprised', 'অবাক', 'surprised'),
        ('blink', 'চোখ বন্ধ', 'blink'), ('look_left', 'বামে তাকানো', 'look left'),
        ('look_up', 'উপরে তাকানো', 'look up'))],
        P('puchu_expressions.png'), cols=4, cell=420, title=f'পুচু{tag} — এক্সপ্রেশন (expressions)')
    sheets.make_sheet([(P(f'face_{v}.png'), f'মুখ {v[-1]}', d) for v, d in zip(VISEMES, (
        'M B P', 'slight', 'EH', 'AA', 'O', 'OO', 'F V', 'L'))],
        P('puchu_mouths.png'), cols=4, cell=420, title=f'পুচু{tag} — লিপ-সিঙ্ক মুখ (mouth shapes)')
    with open(os.path.join(out_dir, 'render_times.txt'), 'w', encoding='utf-8') as fh:
        fh.write(f'build: {BUILD}\nstyle: {C.STYLE}\nquality: {C.QUALITY}\ngpu: {C.gpu_name()}\n'
                 + '\n'.join(report) + '\n')
    print('[puchu] ' + '; '.join(report))
    print('[puchu] drivers simple-expression: ' + str(all(
        d.driver.is_simple_expression for d in rig.animation_data.drivers)))


if __name__ == '__main__':
    a = C.script_args()
    render_approval(a[a.index('--out') + 1] if '--out' in a else 'renders/puchu')
