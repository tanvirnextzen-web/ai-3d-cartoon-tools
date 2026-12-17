"""rigkit.py — shared character kit for every cast member (Blender / bpy).

Every character rig exposes the same control surface so animate.py can drive
anyone the same way:
  custom props on the armature object (keyframe these):
      happy sad scared surprised [angry]   expressions 0..1 (Puchu has no angry)
      blink                                 0..1
      mouth_A .. mouth_H                    Rhubarb lip-sync shapes (X = all 0)
      look_x look_z                         -1..1 eye direction
  metadata props (read-only, set by the builders):
      cast_name, cast_kind ('quadruped'|'biped'), gait ('walk'|'hop'),
      height (top of head/ears), hip_z, gait_T, gait_A (deg), mouth_rest [x,y,z],
      head_top [x,y,z]
Bones: every bone's local X = world X at rest (see align_x_roll).
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import common as C
from puchu_model import _brow_local, add_driver, cap_bm, merge, parent_to_bone  # noqa: F401

VISEMES = tuple('mouth_' + c for c in 'ABCDEFGH')
HUMAN_EXPR = ('happy', 'sad', 'scared', 'surprised', 'angry')
ANIMAL_EXPR = ('happy', 'sad', 'scared', 'surprised', 'angry')

# mouth shapes, in units of a unit-size mouth (scaled per character):
#   name: (width, height, smile, tongue_up)
MOUTH_UNIT = {
    'basis': (0.040, 0.006, 0.0, 0.0),
    'mouth_A': (0.036, 0.004, 0.0, 0.0), 'mouth_B': (0.052, 0.072, 0.1, 0.0),
    'mouth_C': (0.062, 0.104, 0.1, 0.0), 'mouth_D': (0.070, 0.140, 0.1, 0.0),
    'mouth_E': (0.046, 0.112, 0.0, 0.0), 'mouth_F': (0.032, 0.078, 0.0, 0.0),
    'mouth_G': (0.058, 0.064, 0.0, 0.0), 'mouth_H': (0.058, 0.100, 0.0, 1.0),
    'happy': (0.078, 0.110, 1.1, 0.0), 'sad': (0.046, 0.068, -1.4, 0.0),
    'scared': (0.072, 0.105, -0.9, 0.0), 'surprised': (0.048, 0.125, 0.0, 0.0),
    'angry': (0.060, 0.050, -1.0, 0.0),
}
# visible closed mouth for humans (a small smile line instead of a hidden hinge)
HUMAN_BASIS = (0.050, 0.014, 1.2, 0.0)

BROW_UNIT = {   # name: (raise, inner tilt deg, extra arch) — raise in units of brow half-width
    'basis': (0.0, 0.0, 0.0),
    'happy': (0.55, -6.0, 0.22), 'sad': (0.27, 22.0, -0.09),
    'scared': (0.70, 18.0, 0.06), 'surprised': (0.95, 0.0, 0.22),
    'angry': (-0.20, -24.0, -0.05),
}


class Ellip:
    """Axis-aligned ellipsoid with surface frames (local -y = outward normal)."""

    def __init__(self, center, radii):
        self.c, self.r = Vector(center), Vector(radii)

    def norm(self, co):
        return Vector(((co.x - self.c.x) / self.r.x, (co.y - self.c.y) / self.r.y,
                       (co.z - self.c.z) / self.r.z))

    def front(self, x, z):
        nx, nz = (x - self.c.x) / self.r.x, (z - self.c.z) / self.r.z
        ny = -math.sqrt(max(0.0, 1.0 - nx * nx - nz * nz))
        p = Vector((x, self.c.y + ny * self.r.y, z))
        return p, self._normal(p)

    def along(self, direction):
        d = Vector(direction).normalized()
        s = 1.0 / math.sqrt((d.x / self.r.x) ** 2 + (d.y / self.r.y) ** 2 + (d.z / self.r.z) ** 2)
        p = self.c + d * s
        return p, self._normal(p)

    def _normal(self, p):
        q = p - self.c
        return Vector((q.x / self.r.x ** 2, q.y / self.r.y ** 2, q.z / self.r.z ** 2)).normalized()

    @staticmethod
    def _frame(p, n, out):
        ly = -n
        up = Vector((0, 0, 1)) if abs(ly.z) < 0.95 else Vector((0, 1, 0))
        lz = (up - ly * ly.dot(up)).normalized()
        lx = ly.cross(lz)
        return Matrix.Translation(p + n * out) @ Matrix((lx, ly, lz)).transposed().to_4x4()

    def frame(self, x, z, out=0.0):
        p, n = self.front(x, z)
        return self._frame(p, n, out)

    def frame_dir(self, direction, out=0.0):
        p, n = self.along(direction)
        return self._frame(p, n, out)


def fib_dirs(n):
    """n roughly uniform unit directions (Fibonacci sphere), deterministic."""
    out, ga = [], math.pi * (3 - math.sqrt(5))
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(1 - z * z)
        out.append(Vector((r * math.cos(ga * i), r * math.sin(ga * i), z)))
    return out


def hash01(i, salt=0):
    x = math.sin(i * 12.9898 + salt * 78.233) * 43758.5453
    return x - math.floor(x)


def clip_bm(bm, keep):
    """Delete vertices where keep(co) is False (open shells: caps, hair, bands)."""
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co)], context='VERTS')
    return bm


# --------------------------------------------------------------------------
# armature
# --------------------------------------------------------------------------
def build_armature(name, specs, props, meta):
    """specs: [(bone, head, tail, parent)], props: rig control names, meta: dict."""
    data = bpy.data.armatures.new(name + '_rig')
    rig = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(rig)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for bname, head, tail, parent in specs:
        eb = data.edit_bones.new(bname)
        eb.head, eb.tail = Vector(head), Vector(tail)
        ydir = (eb.tail - eb.head).normalized()
        ref = Vector((1, 0, 0))
        if abs(ydir.dot(ref)) > 0.95:      # bone along X (rare): fall back to world Z
            eb.align_roll(Vector((0, 0, 1)))
        else:
            eb.align_roll(ref.cross(ydir))  # local X = world X
        if parent:
            eb.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in rig.pose.bones:
        pb.rotation_mode = 'XYZ'
    data.display_type = 'STICK'
    rig.show_in_front = True
    for p in props:
        rig[p] = 0.0
        lo = -1.0 if p.startswith('look') else 0.0
        rig.id_properties_ui(p).update(min=lo, max=1.0, soft_min=lo, soft_max=1.0)
    for k, v in meta.items():
        rig[k] = v
    return rig


# --------------------------------------------------------------------------
# eyes
# --------------------------------------------------------------------------
def build_eyes(prefix, head, eye_x, eye_z, eye_r, M, inset=0.3, iris_frac=0.62,
               pupil_frac=0.32, lid_mat=None, outline=0.008):
    """Sclera pair + per-eye iris/pupil/shine + per-eye lid shells.

    inset: how deep (fraction of eye_r) the eye centre sits below the head surface.
    Returns (sclera, irises{L,R}, lids{L,R}, centres{L,R}).
    """
    p, n = head.front(eye_x, eye_z)
    c0 = p - n * (eye_r * inset)
    centres = {'L': Vector((abs(c0.x), c0.y, c0.z)), 'R': Vector((-abs(c0.x), c0.y, c0.z))}
    bm = bmesh.new()
    for side in 'LR':
        merge(bm, C.ellipsoid_bm((eye_r,) * 3, subdiv=4, center=centres[side]))
    sclera = C.bm_object(bm, prefix + '_eyes')
    C.assign(sclera, M['eye'])
    C.add_outline(sclera, outline)
    irises, lids = {}, {}
    iris_theta = math.asin(iris_frac)
    for side in 'LR':
        c = centres[side]
        to_c = Matrix.Translation(c)
        bm = bmesh.new()
        merge(bm, cap_bm(eye_r * 1.004, iris_theta, rings=10), 0, to_c)
        merge(bm, cap_bm(eye_r * 1.008, math.asin(pupil_frac), rings=5), 1, to_c)
        for ax, az, size in ((0.30, 0.32, 0.17), (-0.25, -0.22, 0.08)):
            axis = Vector((ax, -1.0, az)).normalized()
            merge(bm, cap_bm(eye_r * 1.012, size, rings=4, segs=20, axis=axis), 2, to_c)
        iris = C.bm_object(bm, f'{prefix}_iris_{side}')
        vals = []
        for v in iris.data.vertices:
            d = (v.co - c).normalized()
            vals.append(min(1.0, (math.acos(max(-1.0, min(1.0, -d.y))) / iris_theta) ** 1.6))
        C.set_point_attr(iris, 'rad', vals)
        C.assign(iris, M['iris'], M['pupil'], M['shine'])
        irises[side] = iris
        lid = C.bm_object(merge(bmesh.new(), cap_bm(eye_r * 1.05, math.radians(92), rings=12),
                                0, to_c), f'{prefix}_lid_{side}')
        C.assign(lid, lid_mat or M['skin'])
        C.add_outline(lid, outline * 0.8)
        lids[side] = lid
    return sclera, irises, lids, centres


def eye_bone_specs(centres, length):
    specs = []
    for side in 'LR':
        c = centres[side]
        for kind in ('eye', 'lid'):
            specs.append((f'{kind}_{side}', tuple(c), (c.x, c.y - length, c.z), 'head'))
    return specs


# --------------------------------------------------------------------------
# face mesh (brows + mouth + tongue) with shape keys
# --------------------------------------------------------------------------
def mouth_local(n, part, w, h, smile=0.0, tongue_up=0.0, curv=1.5):
    if part == 'mouth':
        x = n.x * w
        z = -h * (1 - n.z) / 2 + smile * h * 0.45 * (n.x ** 2)
        if smile and h < 0.03:                         # closed smile line: curve whole line
            z += smile * 0.012 * ((n.x * w) / max(w, 1e-6)) ** 2
        y = n.y * 0.008
    else:
        x = n.x * w * 0.58
        z = -h * (0.74 - 0.30 * tongue_up) + n.z * h * 0.20
        y = n.y * 0.005 - 0.005
    y += curv * (z * z + 0.8 * x * x)
    return Vector((x, y, z))


def build_face(prefix, brow_frames, brow_half_w, brow_thick, mouth_frame, M, exprs,
               mouth_scale=1.0, mouth_basis=None, curv=1.5, outline=0.005):
    """brow_frames: [(4x4 frame, sx)] ; materials M['brow'], M['mouth'], M['tongue']."""
    shapes = {k: (v[0] * mouth_scale, v[1] * mouth_scale, v[2], v[3]) for k, v in MOUTH_UNIT.items()}
    if mouth_basis:
        b = mouth_basis
        shapes['basis'] = (b[0] * mouth_scale, b[1] * mouth_scale, b[2], b[3])
    parts = []

    def take(bm):
        bm.verts.index_update()
        vs = [v.co.copy() for v in bm.verts]
        fs = [[v.index for v in f.verts] for f in bm.faces]
        bm.free()
        return vs, fs

    for frame, sx in brow_frames:
        pts = [Vector((x, 0, 0.15 * brow_half_w * (1 - (x / brow_half_w) ** 2)))
               for x in [-brow_half_w + 2 * brow_half_w * i / 10 for i in range(11)]]
        bm, _ = C.tube_bm(pts, lambda t: brow_thick * (0.55 + 0.45 * math.sin(math.pi * t)),
                          segments=12, cap_rings=3)
        C.transform_bm(bm, lambda co: Vector((co.x, co.y * 0.55, co.z)))
        vs, fs = take(bm)
        parts.append((vs, fs, frame, 0, 'brow', sx))
    for kind, mat in (('mouth', 1), ('tongue', 2)):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        vs, fs = take(bm)
        parts.append((vs, fs, mouth_frame, mat, kind, 0))

    def positions(shape, brows=True):
        out = []
        for vs, fs, frame, mat, kind, sx in parts:
            for co in vs:
                if kind == 'brow':
                    r, tilt, arch = BROW_UNIT.get(shape if brows else 'basis', BROW_UNIT['basis'])
                    loc = _brow_local(co, sx, r * brow_half_w, tilt, arch * brow_half_w, brow_half_w)
                else:
                    loc = mouth_local(co, kind, *shapes.get(shape, shapes['basis']), curv=curv)
                out.append(frame @ loc)
        return out

    verts = positions('basis')
    faces, mats, off = [], [], 0
    for vs, fs, frame, mat, kind, sx in parts:
        faces += [[i + off for i in f] for f in fs]
        mats += [mat] * len(fs)
        off += len(vs)
    mesh = bpy.data.meshes.new(prefix + '_face')
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    mesh.polygons.foreach_set('material_index', mats)
    mesh.polygons.foreach_set('use_smooth', [True] * len(faces))
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    face = bpy.data.objects.new(prefix + '_face', mesh)
    bpy.context.scene.collection.objects.link(face)
    C.assign(face, M['brow'], M['mouth'], M['tongue'])
    face.shape_key_add(name='Basis', from_mix=False)
    for name in tuple(exprs) + VISEMES:
        kb = face.shape_key_add(name=name, from_mix=False)
        pos = positions(name, brows=name not in VISEMES)
        kb.data.foreach_set('co', [c for v in pos for c in v])
    C.add_outline(face, outline)
    return face


def wire_drivers(rig, face, exprs, lid_open=2.6):
    """Shape keys + lids + eyes follow the rig props (simple expressions only)."""
    for name in tuple(exprs) + VISEMES:
        add_driver(face.data.shape_keys.key_blocks[name], 'value', None, name, rig, [name])
    coeffs = {'blink': -lid_open, 'sad': -0.55, 'happy': -0.12, 'scared': 0.45,
              'surprised': 0.45, 'angry': -0.70}
    used = [k for k in coeffs if k == 'blink' or k in exprs]
    expr = f'-max(0.0, min(3.05, {lid_open}' + ''.join(
        f' {"+" if coeffs[k] >= 0 else "-"} {abs(coeffs[k])}*{k}' for k in used) + '))'
    pb = rig.pose.bones
    for side in 'LR':
        add_driver(pb[f'lid_{side}'], 'rotation_euler', 0, expr, rig, used)
        add_driver(pb[f'eye_{side}'], 'rotation_euler', 0, '-0.45*look_z', rig, ['look_z'])
        add_driver(pb[f'eye_{side}'], 'rotation_euler', 2, '-0.55*look_x', rig, ['look_x'])


def mouth_world_rest(mouth_frame):
    return list(mouth_frame @ Vector((0, 0, -0.02)))
