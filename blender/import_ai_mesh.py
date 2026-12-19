"""import_ai_mesh.py: AI image-to-3D mesh (TripoSG .glb) -> a model file the pipeline uses.

    blender -b --factory-startup --offline-mode --python-exit-code 1 \
        -P blender/import_ai_mesh.py -- --who arif --mesh raw/arif_triposg.glb
        [--image front_rgba.png] [--out assets3d/arif/arif.blend] [--faces 60000] [--retopo decimate|quadriflow|none]
        [--yaw auto|0|90|180|270] [--eye-scale 1.0] [--eye-dz 0] [--eye-inset 0.4] [--mouth-dz 0]
        [--no-socket] [--no-smooth]

The AI mesh gives the smooth SHAPE only (TripoSG makes no colours, and its eyes and
mouth are not usable for acting). This script:
  1. imports the mesh, stands it up facing -Y with feet on z=0, scales it to the
     character's height (same as the procedural model), cleans it (voxel remesh) and
     reduces it to --faces triangles;
  2. builds the procedural model of the same character as a guide and lines the two up
     part by part (legs / body / head, so a bigger AI head still matches);
  3. colours: with --image (the picture TripoSG was given, strongly advised) each part
     takes the picture's colour snapped to the locked palette (shirt, stripe, shorts, skin,
     hair, shoes, soles), with tidy borders; without it, each face copies the nearest guide
     part. Colour layers (blush, hair highlight) come from the nearest guide point;
  4. moves the guide's acting parts onto the AI face: eyeballs (with iris and pupil),
     eyelid shells, and the brows+mouth mesh with all expression and lip-sync shape keys.
     With --image the eyes and mouth go where the picture has them. The AI eye and mouth
     area is smoothed and eye sockets are cut so nothing pokes through;
  5. places the J_* joint markers and saves assets3d/<id>/<id>.blend with an
     import_report.md next to it.

Then run validate_model.py and cast_sheet.py. Every model is a DRAFT until Tanvir
approves it. People (bipeds) only for now. Light: no rendering.
"""
import math
import os
import sys

os.environ.setdefault('CARTOON_STYLE', 'soft')       # model files carry no ink lines
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bmesh  # noqa: E402
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from mathutils.kdtree import KDTree  # noqa: E402

import cast  # noqa: E402
import common as C  # noqa: E402
from ai_mesh_image import FrontImage, detect_face, label_vertices, palette_of, smooth_labels  # noqa: E402
from cast import imported as I  # noqa: E402
from make_model_template import joints_from_rig  # noqa: E402

LID_OPEN = 2.6          # same lid angle as rigkit.wire_drivers


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------
def arg(a, name, default=None, cast_to=str):
    if name in a:
        return cast_to(a[a.index(name) + 1])
    return default


def mesh_arrays(obj, world=True):
    me = obj.data
    v = np.empty(len(me.vertices) * 3, dtype=np.float64)
    me.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3)
    if world:
        m = np.array(obj.matrix_world)
        v = v @ m[:3, :3].T + m[:3, 3]
    polys = [tuple(p.vertices) for p in me.polygons]
    return v, polys


def apply_modifiers(obj):
    """Bake the object's modifiers into its mesh (no operator context needed)."""
    dg = bpy.context.evaluated_depsgraph_get()
    new = bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
    old = obj.data
    obj.modifiers.clear()
    obj.data = new
    bpy.data.meshes.remove(old)


def tri_count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def surface_y(bvh, x, z):
    """First surface hit looking from the front (-Y) at (x, z), or None."""
    hit = bvh.ray_cast(Vector((x, -50.0, z)), Vector((0, 1, 0)))
    return hit[0].y if hit[0] is not None else None


def ring_surface_y(bvh, x, z, d):
    """Mean front surface around (x, z): ignores a local bump or dent (AI eyes)."""
    ys = [surface_y(bvh, x + dx, z + dz) for dx, dz in ((d, 0), (-d, 0), (0, d), (0, -d))]
    ys = [y for y in ys if y is not None]
    return sum(ys) / len(ys) if ys else None


def inside(bvh, p):
    """Point inside a closed mesh: odd number of hits along +X."""
    o, n = Vector(p), 0
    for _ in range(64):
        hit = bvh.ray_cast(o, Vector((1, 0, 0)))
        if hit[0] is None:
            break
        n += 1
        o = hit[0] + Vector((1e-4, 0, 0))
    return n % 2 == 1


# --------------------------------------------------------------------------
# 1. load and clean the AI mesh
# --------------------------------------------------------------------------
def import_mesh(path):
    before = set(bpy.data.objects)
    ext = os.path.splitext(path)[1].lower()
    if ext in ('.glb', '.gltf'):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == '.obj':
        bpy.ops.wm.obj_import(filepath=path)
    elif ext == '.ply':
        bpy.ops.wm.ply_import(filepath=path)
    elif ext == '.stl':
        bpy.ops.wm.stl_import(filepath=path)
    else:
        raise SystemExit(f'unsupported mesh type {ext!r} (use .glb, .obj, .ply or .stl)')
    meshes = [o for o in set(bpy.data.objects) - before if o.type == 'MESH']
    if not meshes:
        raise SystemExit(f'{path}: no mesh inside')
    bm = bmesh.new()
    for o in meshes:                       # one mesh, world space, no hierarchy
        tmp = bmesh.new()
        tmp.from_mesh(o.data)
        tmp.transform(o.matrix_world)
        me = bpy.data.meshes.new('tmp')
        tmp.to_mesh(me)
        tmp.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    for o in set(bpy.data.objects) - before:
        bpy.data.objects.remove(o, do_unlink=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    me = bpy.data.meshes.new('ai_body')
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new('ai_body', me)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def stand_up(obj, height, yaw='auto'):
    """Z up, face -Y, feet on z=0, centred, scaled to `height`. Returns notes."""
    notes = []
    me = obj.data
    v, _ = mesh_arrays(obj, world=False)
    ext = v.max(0) - v.min(0)
    if ext[1] > 1.2 * ext[2] and ext[1] >= ext[0]:      # still Y-up: tip it over
        me.transform(_rot('X', 90))
        notes.append('turned Y-up to Z-up')
        v, _ = mesh_arrays(obj, world=False)
    mid = (v[:, 2].min() + v[:, 2].max()) / 2           # the big head is the heavy end
    if (v[:, 2] > mid).sum() < (v[:, 2] < mid).sum():
        me.transform(_rot('Y', 180))
        notes.append('turned upside up')
        v, _ = mesh_arrays(obj, world=False)
    if yaw == 'auto':
        z0, z1 = v[:, 2].min(), v[:, 2].max()
        feet = v[v[:, 2] < z0 + 0.06 * (z1 - z0)]
        body = v[(v[:, 2] > z0 + 0.3 * (z1 - z0)) & (v[:, 2] < z0 + 0.6 * (z1 - z0))]
        d = feet[:, :2].mean(0) - body[:, :2].mean(0)   # toes stick out at the front
        ang = math.degrees(math.atan2(d[1], d[0]))      # direction of the toes
        yaw_deg = (round((-90.0 - ang) / 90.0) * 90) % 360
        notes.append(f'yaw auto: toes point {ang:.0f} deg, turned {yaw_deg} deg (check! override with --yaw)')
    else:
        yaw_deg = int(yaw) % 360
        notes.append(f'yaw {yaw_deg} deg (given)')
    if yaw_deg:
        me.transform(_rot('Z', yaw_deg))
    v, _ = mesh_arrays(obj, world=False)
    s = height / (v[:, 2].max() - v[:, 2].min())
    low = v[v[:, 2] < v[:, 2].min() + 0.3 * (v[:, 2].max() - v[:, 2].min())]
    shift = Vector((-(v[:, 0].min() + v[:, 0].max()) / 2, -low[:, 1].mean(), -v[:, 2].min()))
    me.transform(Matrix.Scale(s, 4) @ Matrix.Translation(shift))
    notes.append(f'scaled x{s:.3f} to {height:.3f} m')
    return notes


def _rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def clean(obj, height, faces, retopo, voxel=None):
    notes = []
    mod = obj.modifiers.new('Remesh', 'REMESH')         # closed, even, no overlaps (skins best)
    mod.mode = 'VOXEL'
    size = voxel or height / 300.0
    mod.voxel_size = size
    mod.adaptivity = 0.0
    apply_modifiers(obj)
    notes.append(f'voxel remesh {size * 1000:.1f} mm -> {tri_count(obj)} triangles')
    if retopo == 'quadriflow':
        try:
            with bpy.context.temp_override(object=obj, active_object=obj, selected_objects=[obj]):
                bpy.ops.object.quadriflow_remesh(target_faces=max(1000, faces // 2))
            notes.append(f'quadriflow -> {tri_count(obj)} triangles')
        except Exception as e:  # noqa: BLE001 — fall back, never stop here
            notes.append(f'quadriflow failed ({e}); using decimate')
            retopo = 'decimate'
    if retopo == 'decimate' and tri_count(obj) > faces:
        mod = obj.modifiers.new('Decimate', 'DECIMATE')
        mod.ratio = faces / tri_count(obj)
        mod.use_collapse_triangulate = True
        apply_modifiers(obj)
        notes.append(f'decimate -> {tri_count(obj)} triangles')
    for p in obj.data.polygons:
        p.use_smooth = True
    return notes


# --------------------------------------------------------------------------
# 2. line the guide (procedural model) and the AI mesh up, part by part
# --------------------------------------------------------------------------
class Profile:
    """Legs / body / head split of one model: knots z = feet, crotch, neck, top."""

    def __init__(self, v, bvh):
        z0, z1 = 0.0, float(v[:, 2].max())
        H = z1 - z0
        low = v[v[:, 2] < 0.3 * H]
        yc = float(low[:, 1].mean()) if len(low) else 0.0
        hit = bvh.ray_cast(Vector((0.0, yc, -0.05)), Vector((0, 0, 1)))
        crotch = hit[0].z if hit[0] is not None and 0.12 * H < hit[0].z < 0.6 * H else 0.33 * H
        best, neck = None, 0.62 * H
        for zb in np.linspace(max(crotch + 0.1 * H, 0.45 * H), 0.88 * H, 60):
            sl = v[np.abs(v[:, 2] - zb) < H / 150]
            if len(sl) < 8:
                continue
            w = np.percentile(sl[:, 0], 98) - np.percentile(sl[:, 0], 2)
            if best is None or w < best:
                best, neck = w, float(zb)
        self.H, self.knots = H, [z0, crotch, neck, z1]
        self.kx, self.ky, self.yc = [], [], []
        for a, b in zip(self.knots, self.knots[1:]):
            seg = v[(v[:, 2] >= a) & (v[:, 2] <= b)]
            if len(seg) < 10:                  # odd split: fall back to the whole model
                seg = v
            self.kx.append(np.percentile(seg[:, 0], 99) - np.percentile(seg[:, 0], 1))
            self.ky.append(np.percentile(seg[:, 1], 99) - np.percentile(seg[:, 1], 1))
            self.yc.append(float(np.median(seg[:, 1])))

    def u(self, z):
        """z -> part coordinate 0..3 (0-1 legs, 1-2 body, 2-3 head)."""
        k = self.knots
        for i in range(3):
            if z <= k[i + 1] or i == 2:
                return i + (z - k[i]) / max(1e-6, k[i + 1] - k[i])
        return 3.0

    def z(self, u):
        i = int(min(2, max(0, math.floor(u))))
        k = self.knots
        return k[i] + (u - i) * (k[i + 1] - k[i])

    def at(self, name, u):
        return float(np.interp(u, [0.5, 1.5, 2.5], getattr(self, name)))


class Match:
    """Maps points between guide space (P) and AI space (A)."""

    def __init__(self, P, A):
        self.P, self.A = P, A

    def scale(self, u):                      # AI size / guide size at this height
        return self.A.at('kx', u) / self.P.at('kx', u)

    def to_ai(self, p):
        u = self.P.u(p[2])
        sx = self.A.at('kx', u) / self.P.at('kx', u)
        sy = self.A.at('ky', u) / self.P.at('ky', u)
        return Vector((p[0] * sx, (p[1] - self.P.at('yc', u)) * sy + self.A.at('yc', u), self.A.z(u)))

    def to_guide(self, p):
        u = self.A.u(p[2])
        sx = self.P.at('kx', u) / self.A.at('kx', u)
        sy = self.P.at('ky', u) / self.A.at('ky', u)
        return Vector((p[0] * sx, (p[1] - self.A.at('yc', u)) * sy + self.P.at('yc', u), self.P.z(u)))


# --------------------------------------------------------------------------
# 3. colours from the guide
# --------------------------------------------------------------------------
def transfer_colours(target, sources, match):
    sv, sp, smat = [], [], []
    for o in sources:
        v, polys = mesh_arrays(o)
        off = len(sv)
        sv += [Vector(x) for x in v]
        mats = o.data.materials
        for p, poly in zip(o.data.polygons, polys):
            sp.append(tuple(i + off for i in poly))
            smat.append(mats[p.material_index] if len(mats) else None)
    bvh = BVHTree.FromPolygons(sv, sp)
    slots, idx = [], []
    me = target.data
    for p in me.polygons:
        q = match.to_guide(target.matrix_world @ p.center)
        hit = bvh.find_nearest(q)
        m = smat[hit[2]] if hit[2] is not None else None
        if m not in slots:
            slots.append(m)
        idx.append(slots.index(m))
    me.materials.clear()
    for m in slots:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', idx)

    names = sorted({a.name for o in sources for a in o.data.attributes
                    if a.domain == 'POINT' and a.data_type == 'FLOAT' and not a.name.startswith('.')})
    if not names:
        return [m.name if m else 'none' for m in slots], []
    kd = KDTree(len(sv))
    for i, co in enumerate(sv):
        kd.insert(co, i)
    kd.balance()
    vals = {n: [] for n in names}
    for o in sources:
        cnt = len(o.data.vertices)
        for n in names:
            a = o.data.attributes.get(n)
            if a is not None and a.domain == 'POINT' and a.data_type == 'FLOAT':
                buf = [0.0] * cnt
                a.data.foreach_get('value', buf)
                vals[n] += buf
            else:
                vals[n] += [0.0] * cnt
    near = [kd.find(match.to_guide(target.matrix_world @ v.co))[1] for v in me.vertices]
    for n in names:
        C.set_point_attr(target, n, [vals[n][i] for i in near])
    return [m.name if m else 'none' for m in slots], names


# --------------------------------------------------------------------------
# 4. acting parts from the guide
# --------------------------------------------------------------------------
def baked_copy(obj, name, keep=None):
    """World-space copy of a (posed) guide object, shape keys included."""
    dg = bpy.context.evaluated_depsgraph_get()
    mw = obj.evaluated_get(dg).matrix_world.copy()
    me = obj.data.copy()
    me.transform(mw, shape_keys=True)
    if keep is not None:                      # keep only vertices where keep(co) is True
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep(v.co)], context='VERTS')
        bm.to_mesh(me)
        bm.free()
    new = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(new)
    return new


def join(objs, name):
    keep = objs[0]
    with bpy.context.temp_override(active_object=keep, selected_editable_objects=objs,
                                   selected_objects=objs, object=keep):
        bpy.ops.object.join()
    keep.name = keep.data.name = name
    return keep


def move_rigid(obj, anchor, new_anchor, s):
    m = Matrix.Translation(new_anchor) @ Matrix.Scale(s, 4) @ Matrix.Translation(-anchor)
    obj.data.transform(m, shape_keys=True)


def move_on_surface(obj, to_ai, scale_of, bvh_guide, bvh_ai):
    """Per vertex (and per shape key): mapped by to_ai(p) in x/z, and the same height
    above the skin as on the guide (times scale_of(p))."""
    me = obj.data
    blocks = me.shape_keys.key_blocks if me.shape_keys else [None]
    for kb in blocks:
        data = kb.data if kb is not None else me.vertices
        cos = [Vector(d.co) for d in data]
        out = []
        for p in cos:
            q = to_ai(p)
            s = scale_of(p)
            yg, ya = surface_y(bvh_guide, p.x, p.z), surface_y(bvh_ai, q.x, q.z)
            if yg is not None and ya is not None:
                q.y = ya + (p.y - yg) * s
            out.append(q)
        for d, q in zip(data, out):
            d.co = q
    if me.shape_keys:                          # the basis key is the mesh shape
        for v, kb in zip(me.vertices, me.shape_keys.key_blocks[0].data):
            v.co = kb.co


def smooth_area(obj, centres_radii, passes=10):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    sel = [v for v in bm.verts if any((v.co - c).length < r for c, r in centres_radii)]
    for _ in range(passes):
        bmesh.ops.smooth_vert(bm, verts=sel, factor=0.5, use_axis_x=True, use_axis_y=True,
                              use_axis_z=True)
    bm.to_mesh(obj.data)
    bm.free()
    return len(sel)


def cut_sockets(obj, centres, r):
    bm = bmesh.new()
    for c in centres:
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r,
                                   matrix=Matrix.Translation(c))
    me = bpy.data.meshes.new('sockets')
    bm.to_mesh(me)
    bm.free()
    cutter = bpy.data.objects.new('sockets', me)
    bpy.context.scene.collection.objects.link(cutter)
    mod = obj.modifiers.new('Socket', 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.solver = 'EXACT'
    mod.object = cutter
    apply_modifiers(obj)
    bpy.data.objects.remove(cutter, do_unlink=True)
    bpy.data.meshes.remove(me)


def colour_from_picture(body, img, pal, knots, pre):
    """Materials per face from the picture's colours (see ai_mesh_image.label_vertices)."""
    me = body.data
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get('co', co)
    nr = np.empty(n * 3)
    me.vertices.foreach_get('normal', nr)
    e = np.empty(len(me.edges) * 2, dtype=np.int64)
    me.edges.foreach_get('vertices', e)
    names, lab = label_vertices(img, co.reshape(-1, 3), nr.reshape(-1, 3), knots, pal)
    unseen = float((lab < 0).mean())
    lab = smooth_labels(lab, e.reshape(-1, 2))
    lab[lab < 0] = names.index('skin')
    mat_of = {'skin': 'skin', 'hair': 'hair', 'top': 'top', 'stripe': 'top', 'bottom': 'bottom',
              'shoes': 'shoe', 'sole': 'sole'}
    slots, idx = [], []
    for p in me.polygons:
        vl = np.bincount(lab[list(p.vertices)], minlength=len(names))
        m = bpy.data.materials.get(f'{pre}_{mat_of[names[int(vl.argmax())]]}')
        if m not in slots:
            slots.append(m)
        idx.append(slots.index(m))
    me.materials.clear()
    for m in slots:
        me.materials.append(m)
    me.polygons.foreach_set('material_index', idx)
    if 'stripe' in names:
        C.set_point_attr(body, 'stripe', (lab == names.index('stripe')).astype(float).tolist())
    for layer in ('sole', 'sleeve', 'cloth'):     # belong to guide materials not used here
        if layer in me.attributes:
            me.attributes.remove(me.attributes[layer])
    share = {nm: float((lab == i).mean()) for i, nm in enumerate(names)}
    return share, unseen


def limb_centre(bvh, p):
    """Middle of the limb under p: nearest skin point, then halfway through."""
    hit = bvh.find_nearest(p)
    if hit[0] is None:
        return p
    q, nrm = hit[0], hit[1]
    back = bvh.ray_cast(q - nrm * 1e-4, -nrm)
    return (q + back[0]) / 2 if back[0] is not None else q - nrm * 0.02


def place_markers(JA, av, H, knots, bvh):
    """Joint markers on the AI body: arm and leg centres found in the mesh itself."""
    _, crotch, neck, top = knots
    band = H / 120

    def slice_at(z):
        return av[np.abs(av[:, 2] - z) < band]
    for side, sx in (('L', 1.0), ('R', -1.0)):
        for j in ('elbow', 'wrist'):                    # arm = outermost part of the slice
            k = f'{j}_{side}'
            sl = slice_at(JA[k].z)
            sl = sl[sl[:, 0] * sx > 0]
            if len(sl) > 8:
                xo = (sl[:, 0] * sx).max()
                arm = sl[sl[:, 0] * sx > xo - 0.07 * H]
                JA[k] = Vector((arm[:, 0].mean(), arm[:, 1].mean(), JA[k].z))
        k = f'shoulder_{side}'                          # above the arm, inside the body
        sl = slice_at(JA[k].z - 0.04 * H)
        sl = sl[sl[:, 0] * sx > 0]
        if len(sl) > 8:
            xo = (sl[:, 0] * sx).max()
            arm = sl[sl[:, 0] * sx > xo - 0.07 * H]
            JA[k] = Vector((arm[:, 0].mean() - sx * 0.01 * H, float(np.median(sl[:, 1])), JA[k].z))
        for j in ('knee', 'ankle'):                     # leg = this side's half below the crotch
            k = f'{j}_{side}'
            sl = slice_at(JA[k].z)
            sl = sl[sl[:, 0] * sx > 0.005]
            if len(sl) > 8:
                JA[k] = Vector((sl[:, 0].mean(), sl[:, 1].mean(), JA[k].z))
        k = f'hip_{side}'
        sl = slice_at(crotch - 0.03 * H)
        sl = sl[sl[:, 0] * sx > 0.005]
        if len(sl) > 8:
            JA[k] = Vector((sl[:, 0].mean(), sl[:, 1].mean(), JA[k].z))
        fw = JA[f'wrist_{side}'] - JA[f'elbow_{side}']      # hand bone continues the forearm
        if fw.length > 1e-6:
            JA[f'hand_tip_{side}'] = JA[f'wrist_{side}'] + fw.normalized() * 0.05 * H
        foot = av[(np.abs(av[:, 0] - JA[f'ankle_{side}'].x) < 0.05 * H) & (av[:, 2] < 0.08 * H)]
        if len(foot):
            JA[f'toe_{side}'] = Vector((JA[f'ankle_{side}'].x, float(foot[:, 1].min()) + 0.01, 0.01))
    for k in ('hips', 'neck'):
        sl = slice_at(JA[k].z)
        if len(sl):
            JA[k] = Vector((0.0, float(np.median(sl[:, 1])), JA[k].z))
    zt = neck + 0.85 * (top - neck)                    # skull top, under the hair
    sl = slice_at(zt)
    JA['head_top'] = Vector((0.0, float(np.median(sl[:, 1])) if len(sl) else JA['head_top'].y, zt))
    skip = ('mouth', 'eye_L', 'eye_R', 'hand_tip_L', 'hand_tip_R', 'toe_L', 'toe_R')
    for k, p in list(JA.items()):
        if k not in skip and not inside(bvh, p):
            JA[k] = limb_centre(bvh, p)
    return [k for k, p in JA.items() if k not in skip and not inside(bvh, p)]


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def run(cid, mesh_path, out, a):
    entry = cast.CAST[cid]
    kind = cast.KIND[entry['builder']]
    if kind != 'biped':
        raise SystemExit(f'{cid}: only people (bipeds) for now; animals still use the hand-made route')
    spec = entry['spec']
    pre = spec['name']
    report = [f'# AI mesh import: {cid}', '', f'- source mesh: {mesh_path}']
    C.reset_scene()
    scene = bpy.context.scene

    # guide: the procedural model, posed at rest (lids open)
    rig = cast.build(cid, procedural=True)
    bpy.context.view_layer.update()
    J = joints_from_rig(rig, kind)
    guide = [o for o in rig.children_recursive if o.type == 'MESH']
    acting = {o.name: o for o in guide if o.name in (
        f'{pre}_eyes', f'{pre}_iris_L', f'{pre}_iris_R', f'{pre}_lid_L', f'{pre}_lid_R', f'{pre}_face')}
    if len(acting) != 6:
        raise SystemExit(f'{cid}: guide face parts not found (got {sorted(acting)})')
    sources = [o for o in guide if o.name not in acting and not o.name.endswith('_contact')]
    sources_baked = [baked_copy(o, 'src_' + o.name) for o in sources]
    gz = [z for o in sources_baked for z in mesh_arrays(o)[0][:, 2]]
    height = max(gz) - min(0.0, min(gz))
    gv = np.vstack([mesh_arrays(o)[0] for o in sources_baked])
    gpolys, off = [], 0
    for o in sources_baked:
        v, p = mesh_arrays(o)
        gpolys += [tuple(i + off for i in f) for f in p]
        off += len(v)
    bvh_g = BVHTree.FromPolygons([Vector(x) for x in gv], gpolys)
    P = Profile(gv, bvh_g)

    # acting parts, baked in guide space before the guide goes away
    eye_r0 = float(np.mean([(Vector(x) - J['eye_L']).length for x in mesh_arrays(acting[f'{pre}_eyes'])[0]
                            if x[0] > 0]))
    eyes = {}
    for side, sx in (('L', 1), ('R', -1)):
        half = baked_copy(acting[f'{pre}_eyes'], f'{cid}_eye_{side}', keep=lambda co, sx=sx: co.x * sx > 0)
        iris = baked_copy(acting[f'{pre}_iris_{side}'], f'tmp_iris_{side}')
        eyes[side] = join([half, iris], f'{cid}_eye_{side}')
    lids = {s: baked_copy(acting[f'{pre}_lid_{s}'], f'{cid}_lid_{s}') for s in 'LR'}
    face = baked_copy(acting[f'{pre}_face'], f'{cid}_face')
    mouth_g = Vector(J['mouth'])
    mv = [Vector(x) for x in mesh_arrays(face)[0]]
    near_mouth = [p for p in mv if abs(p.z - mouth_g.z) < 0.04 * P.H and abs(p.x) < 0.15 * P.H]
    mouth_hw = max(0.02, max(abs(p.x) for p in near_mouth)) if near_mouth else 0.05

    for o in [rig] + guide:                     # guide model gone, materials stay
        bpy.data.objects.remove(o, do_unlink=True)

    # AI mesh
    body = import_mesh(mesh_path)
    report += [f'- {n}' for n in stand_up(body, height, arg(a, '--yaw', 'auto'))]
    report += [f'- {n}' for n in clean(body, height, arg(a, '--faces', 60000, int),
                                       arg(a, '--retopo', 'decimate'), arg(a, '--voxel', None, float))]
    av, apolys = mesh_arrays(body)
    bvh_a = BVHTree.FromPolygons([Vector(x) for x in av], apolys)
    A = Profile(av, bvh_a)
    match = Match(P, A)
    report.append(f'- guide knots (feet, crotch, neck, top): {[round(k, 3) for k in P.knots]}')
    report.append(f'- AI knots    (feet, crotch, neck, top): {[round(k, 3) for k in A.knots]}')
    img, det = None, None
    if arg(a, '--image'):
        img = FrontImage(arg(a, '--image'))
        img.frame(float(av[:, 0].min()), float(av[:, 0].max()), 0.0, A.H)
        det = detect_face(img, A.knots[2], A.knots[3])
        if det:
            report.append(f"- picture: eyes found at z={det['eye_L'][1]:.3f} m, eye gap "
                          f"{(det['eye_L'][0] - det['eye_R'][0]) * 1000:.0f} mm; mouth "
                          + (f"at z={det['mouth'][1]:.3f} m" if det['mouth'] else 'not found (guide used)'))
        else:
            report.append('- picture: **eyes not found**, eyes and mouth placed from the guide (check!)')
    else:
        report.append('- no --image: colours from the guide, eyes/mouth from the guide (give --image!)')

    # eyes: same depth below the skin as on the guide, ring-averaged so AI eye bumps don't count
    es = arg(a, '--eye-scale', 1.0, float)
    edz = arg(a, '--eye-dz', 0.0, float)
    # depth of the eyeball centre below the skin, in eye radii. Our own (not the guide's):
    # the sockets are cut, so 0.4 shows a big round eye without poking out in side view.
    inset = arg(a, '--eye-inset', 0.4, float)
    centres = {}
    gap_g = J['eye_L'].x - J['eye_R'].x
    s_face = (det['eye_L'][0] - det['eye_R'][0]) / gap_g if det else None
    for side in 'LR':
        c0 = Vector(J[f'eye_{side}'])
        if det:
            s = s_face * es
            c1 = Vector((det[f'eye_{side}'][0], c0.y, det[f'eye_{side}'][1]))
        else:
            s = match.scale(P.u(c0.z)) * es
            c1 = match.to_ai(c0)
        c1.z += edz
        ya = ring_surface_y(bvh_a, c1.x, c1.z, 1.3 * eye_r0 * s)
        if ya is not None:                   # else keep the part-by-part estimate
            c1.y = ya + inset * eye_r0 * s
        centres[side] = c1
        move_rigid(eyes[side], c0, c1, s)
        move_rigid(lids[side], c0, c1, s)
        lids[side]['lid_open'] = LID_OPEN
    eye_r = eye_r0 * (s_face if det else match.scale(P.u(J['eye_L'].z))) * es
    mdz = arg(a, '--mouth-dz', 0.0, float)
    if det and det['mouth']:
        mouth_a = Vector((det['mouth'][0], 0.0, det['mouth'][1]))
    else:
        mouth_a = match.to_ai(mouth_g)
    mouth_a.z += mdz
    y = surface_y(bvh_a, 0.0, mouth_a.z)
    if y is not None:
        mouth_a.y = y
    mouth_r = 1.5 * mouth_hw * (s_face if det else match.scale(P.u(mouth_g.z)))

    if '--no-smooth' not in a:
        n = smooth_area(body, [(c, 1.6 * eye_r) for c in centres.values()] + [(mouth_a, mouth_r)])
        report.append(f'- smoothed {n} vertices round the AI eyes and mouth')
    av, apolys = mesh_arrays(body)
    bvh_a = BVHTree.FromPolygons([Vector(x) for x in av], apolys)
    if det:     # brows+mouth: x by the eye gap, z so eyes and mouth land on the picture's
        zg = (J['eye_L'].z + J['eye_R'].z) / 2
        za = (centres['L'].z + centres['R'].z) / 2
        sz = (za - mouth_a.z) / max(1e-6, zg - mouth_g.z)
        sz = min(1.6 * s_face, max(0.6 * s_face, sz))
        move_on_surface(face, lambda p: Vector((p.x * s_face, p.y, za + (p.z - zg) * sz)),
                        lambda p: s_face, bvh_g, bvh_a)
    else:
        move_on_surface(face, lambda p: match.to_ai(p) + Vector((0, 0, mdz)),
                        lambda p: match.scale(match.P.u(p.z)), bvh_g, bvh_a)
    face['bone'] = 'head'
    if '--no-socket' not in a:
        cut_sockets(body, list(centres.values()), 1.01 * eye_r)
        report.append(f'- eye sockets cut (radius {eye_r * 1000:.0f} mm)')

    slots, attrs = transfer_colours(body, sources_baked, match)
    if img:
        share, unseen = colour_from_picture(body, img, palette_of(spec), A.knots, pre)
        report.append('- colours from the picture: ' + ', '.join(
            f'{k} {v:.0%}' for k, v in share.items() if v > 0.001)
            + f' ({unseen:.0%} of points not in the picture, filled from neighbours)')
    else:
        report.append(f'- materials from the guide: {", ".join(slots)}')
    if attrs:
        report.append(f'- colour layers from the guide: {", ".join(attrs)}')
    for o in sources_baked:
        bpy.data.objects.remove(o, do_unlink=True)
    body.name = body.data.name = f'{cid}_body'

    # joint markers
    av, apolys = mesh_arrays(body)
    bvh_a = BVHTree.FromPolygons([Vector(x) for x in av], apolys)
    JA = {k: match.to_ai(p) for k, p in J.items()}
    JA['eye_L'], JA['eye_R'], JA['mouth'] = centres['L'], centres['R'], mouth_a
    outside = place_markers(JA, av, A.H, A.knots, bvh_a)

    coll = bpy.data.collections.new(cid)
    scene.collection.children.link(coll)
    for o in [body, face] + list(eyes.values()) + list(lids.values()):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
    for k, p in sorted(JA.items()):
        e = bpy.data.objects.new('J_' + k, None)
        e.empty_display_type = 'SPHERE'
        e.empty_display_size = 0.025
        e.show_in_front = True
        e.location = p
        coll.objects.link(e)

    report.append(f'- body: {tri_count(body)} triangles; eyes, lids and brows+mouth from the guide '
                  f'({len(face.data.shape_keys.key_blocks) - 1} shape keys)')
    if outside:
        report.append('- **CHECK** markers outside the mesh (move them inside by hand): '
                      + ', '.join('J_' + k for k in outside))
    report += ['', 'Next: validate_model.py, then cast_sheet.py, then show Tanvir. DRAFT until approved.']
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    try:
        bpy.ops.file.pack_all()
    except RuntimeError:
        pass
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out))
    with open(os.path.join(os.path.dirname(os.path.abspath(out)), 'import_report.md'), 'w',
              encoding='utf-8') as fh:
        fh.write('\n'.join(report) + '\n')
    print('\n'.join(report))
    print(f'[import_ai_mesh] saved {out}')


def main():
    a = C.script_args()
    who = cast.canonical(arg(a, '--who', 'arif'))
    mesh_path = arg(a, '--mesh')
    if not mesh_path or not os.path.isfile(mesh_path):
        raise SystemExit('give --mesh <file.glb> (the AI image-to-3D result)')
    out = arg(a, '--out', I.asset_path(who))
    if os.path.abspath(out) == os.path.abspath(I.asset_path(who)) and os.path.exists(out):
        keep = out[:-6] + '_prev.blend'      # one rolling backup; approved models are
        os.replace(out, keep)                 # kept as <id>_v1_approved.blend (MODEL-SPEC)
        print(f'[import_ai_mesh] previous model kept as {keep}')
    run(who, mesh_path, out, a)


if __name__ == '__main__':
    main()
