"""shimulpara.py — শিমুলপাড়া village set (plan 2.2), low-poly + reusable.

Four spots laid out side by side along X, each framed by a camera looking
along +Y (actors stand around the spot origin at y≈0, scenery behind, y>1.5):
    uthan     উঠান    courtyard in front of the tin-roof house  (x =   0)
    pukur     পুকুর   village pond with ghat steps               (x =  16)
    chadokan  চা-দোকান Karim Chacha's tea stall + bench          (x = -16)
    rasta     রাস্তা   dirt village path between trees           (x =  32)
2D background names map onto spots via BG_TO_SPOT (bg-uthan-new -> uthan ...).

Stills for approval (3 angles of the courtyard + each other spot):
    blender -b --factory-startup --offline-mode --python-exit-code 1 \
        -P blender/sets/shimulpara.py -- --out renders/set
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import common as C  # noqa: E402
from rigkit import hash01, merge  # noqa: E402

from sets.spotmap import BG_TO_SPOT, SPOTS, spot_for_bg  # noqa: E402,F401

PAL = {'grass': '#8cc66b', 'grass_dark': '#6fae52', 'earth': '#e2c79a', 'path': '#d9b47c',
       'mud_wall': '#d39a63', 'wall_trim': '#f3e2c0', 'tin': '#9fb0bb', 'door': '#6b3f22',
       'window': '#3b5a6b', 'water': '#5fb3d9', 'water_hi': '#9fd8f0', 'bank': '#b98a55',
       'trunk': '#8a5a34', 'leaf': '#4fa84a', 'leaf2': '#6cc25a', 'palm': '#3f9a46',
       'wood': '#a86a38', 'awning1': '#d9433b', 'awning2': '#fff4e0', 'kettle': '#c9ccd0',
       'stone': '#cfc6b4', 'hill': '#a7d08f', 'flower': '#ff6f61', 'bamboo': '#c9b26a'}


def spot_origin(spot):
    x, y = SPOTS[spot]['origin']
    return Vector((x, y, 0.0))


# --------------------------------------------------------------------------
_MATS = {}


def mat(key, **kw):
    if key not in _MATS or _MATS[key].name not in bpy.data.materials:
        _MATS[key] = C.toon_material('set_' + key, PAL[key], highlight=kw.pop('highlight', 0.12), **kw)
    return _MATS[key]


def obj_from(bm, name, *mats, outline=0.02, smooth=True):
    o = C.bm_object(bm, name, smooth=smooth)
    C.assign(o, *mats)
    if outline:
        C.add_outline(o, outline)
    return o


def box_bm(size, center=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    s, c = Vector(size), Vector(center)
    for v in bm.verts:
        v.co = Vector((v.co.x * s.x, v.co.y * s.y, v.co.z * s.z)) + c
    return bm


def prism_roof_bm(w, d, h, center):
    """Gable roof: ridge along X."""
    bm = bmesh.new()
    cx, cy, cz = center
    hw, hd = w / 2, d / 2
    v = [bm.verts.new(p) for p in ((cx - hw, cy - hd, cz), (cx + hw, cy - hd, cz),
                                   (cx + hw, cy + hd, cz), (cx - hw, cy + hd, cz),
                                   (cx - hw, cy, cz + h), (cx + hw, cy, cz + h))]
    for f in ((0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)):
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# --------------------------------------------------------------------------
def ground(size=140):
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=size / 2)
    g = obj_from(bm, 'set_ground', C.toon_material('set_grass', PAL['grass'], band=0.40,
                                                   highlight=0.0, shade_tint=(0.78, 0.84, 0.78)),
                 outline=0, smooth=False)
    g.location = (8.0, 10.0, 0.0)
    return g


def flat_patch(name, points, color_key, z=0.004):
    bm = bmesh.new()
    vs = [bm.verts.new((x, y, z)) for x, y in points]
    bm.faces.new(vs)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    return obj_from(bm, name, C.toon_material('set_' + color_key, PAL[color_key], band=0.40,
                                              highlight=0.0), outline=0, smooth=False)


def disc_points(cx, cy, rx, ry, n=40, wobble=0.0, seed=0):
    return [(cx + rx * (1 + wobble * (hash01(i, seed) - 0.5)) * math.cos(2 * math.pi * i / n),
             cy + ry * (1 + wobble * (hash01(i, seed) - 0.5)) * math.sin(2 * math.pi * i / n))
            for i in range(n)]


def round_tree(name, base, h=3.2, r=1.1, seed=0):
    bm = bmesh.new()
    tb, _ = C.tube_bm([base, base + Vector((0.05, 0, h * 0.5)), base + Vector((0, 0, h * 0.75))],
                      lambda t: 0.16 * (1 - 0.4 * t), segments=10, cap_rings=2)
    merge(bm, tb, 0)
    for k in range(6):
        a = 2 * math.pi * k / 6 + seed
        c = base + Vector((math.cos(a) * r * 0.55, math.sin(a) * r * 0.45, h * (0.80 + 0.15 * hash01(k, seed))))
        rr = r * (0.55 + 0.2 * hash01(k, seed + 1))
        merge(bm, C.ellipsoid_bm((rr, rr, rr * 0.85), subdiv=2, center=c), 1 + (k % 2))
    merge(bm, C.ellipsoid_bm((r * 0.8, r * 0.8, r * 0.7), subdiv=2, center=base + Vector((0, 0, h * 1.05))), 1)
    return obj_from(bm, name, mat('trunk'), mat('leaf'), mat('leaf2'), outline=0.025)


def palm_tree(name, base, h=4.5, lean=0.4, seed=0):
    bm = bmesh.new()
    top = base + Vector((lean, 0.1, h))
    tb, _ = C.tube_bm(C.smooth_path([base, base + Vector((lean * 0.2, 0, h * 0.5)), top], 12),
                      lambda t: 0.14 * (1 - 0.35 * t), segments=10, cap_rings=2)
    merge(bm, tb, 0)
    for k in range(7):
        a = 2 * math.pi * k / 7 + seed
        d = Vector((math.cos(a), math.sin(a), 0))
        pts = [top, top + d * 0.8 + Vector((0, 0, 0.25)), top + d * 1.6 + Vector((0, 0, -0.35))]
        lb, _ = C.tube_bm(C.smooth_path(pts, 10), lambda t: 0.16 * math.sin(math.pi * min(0.97, 0.1 + t)),
                          segments=8, cap_rings=1)
        C.transform_bm(lb, lambda co: co)
        merge(bm, lb, 1)
    return obj_from(bm, name, mat('trunk'), mat('palm'), outline=0.02)


def bush(name, c, r=0.5, seed=0):
    bm = bmesh.new()
    for k in range(4):
        off = Vector(((hash01(k, seed) - 0.5) * r * 1.4, (hash01(k, seed + 3) - 0.5) * r, r * 0.45))
        rr = r * (0.45 + 0.25 * hash01(k, seed + 7))
        merge(bm, C.ellipsoid_bm((rr, rr, rr * 0.8), subdiv=2, center=Vector(c) + off), k % 2)
    return obj_from(bm, name, mat('leaf'), mat('leaf2'), outline=0.018)


def bamboo_fence(name, a, b, n=14, h=0.8):
    a, b = Vector(a), Vector(b)
    bm = bmesh.new()
    for i in range(n):
        p = a.lerp(b, i / (n - 1))
        tb, _ = C.tube_bm([p, p + Vector((0, 0, h * (0.9 + 0.2 * hash01(i, 5))))], lambda t: 0.035,
                          segments=8, cap_rings=1)
        merge(bm, tb)
    for z in (h * 0.35, h * 0.75):
        tb, _ = C.tube_bm([a + Vector((0, 0, z)), b + Vector((0, 0, z))], lambda t: 0.025,
                          segments=8, cap_rings=1)
        merge(bm, tb)
    return obj_from(bm, name, mat('bamboo'), outline=0.012)


# --------------------------------------------------------------------------
def build_uthan(o):
    flat_patch('uthan_earth', disc_points(o.x, o.y + 0.6, 4.2, 2.6, wobble=0.15, seed=1), 'earth')
    # tin-roof mud house behind the courtyard
    hx, hy = o.x, o.y + 4.6
    walls = obj_from(box_bm((5.2, 3.0, 2.4), (hx, hy, 1.2)), 'house_walls', mat('mud_wall'),
                     outline=0.025, smooth=False)
    trim = obj_from(box_bm((5.3, 3.1, 0.25), (hx, hy, 0.12)), 'house_plinth', mat('wall_trim'),
                    outline=0.02, smooth=False)
    roof = obj_from(prism_roof_bm(6.0, 3.9, 1.3, (hx, hy, 2.4)), 'house_roof', mat('tin'),
                    outline=0.03, smooth=False)
    door = obj_from(box_bm((0.95, 0.08, 1.75), (hx - 0.6, hy - 1.52, 0.9)), 'house_door', mat('door'),
                    outline=0.015, smooth=False)
    win = obj_from(box_bm((0.85, 0.08, 0.7), (hx + 1.4, hy - 1.52, 1.45)), 'house_window',
                   mat('window'), outline=0.015, smooth=False)
    for i, x in enumerate((-4.6, 4.8, 6.4)):
        round_tree(f'uthan_tree{i}', o + Vector((x, 3.2 + i, 0)), h=3.0 + 0.5 * i, r=1.1, seed=i)
    palm_tree('uthan_palm', o + Vector((-6.5, 5.5, 0)), h=5.0, lean=0.5)
    for i, (x, y) in enumerate(((-3.2, 2.4), (3.4, 2.6), (-2.2, 3.0))):
        bush(f'uthan_bush{i}', o + Vector((x, y, 0)), r=0.55, seed=i)
    bamboo_fence('uthan_fence', o + Vector((-5.5, 2.0, 0)), o + Vector((-3.6, 2.2, 0)))
    return [walls, trim, roof, door, win]


def build_pukur(o):
    flat_patch('pukur_bank', disc_points(o.x, o.y + 4.2, 5.6, 3.0, wobble=0.12, seed=2), 'bank', z=0.003)
    water = flat_patch('pukur_water', disc_points(o.x, o.y + 4.4, 4.8, 2.5, wobble=0.10, seed=3),
                       'water', z=0.012)
    for i, r in enumerate((1.0, 1.8)):
        ring = [(o.x + 0.8 + r * math.cos(a), o.y + 4.0 + 0.5 * r * math.sin(a))
                for a in [2 * math.pi * k / 30 for k in range(30)]]
        bm = bmesh.new()
        tb, _ = C.tube_bm([Vector((x, y, 0.02)) for x, y in ring + ring[:1]], lambda t: 0.02,
                          segments=6, cap_rings=1)
        merge(bm, tb)
        obj_from(bm, f'pukur_ripple{i}', C.toon_material('set_water_hi', PAL['water_hi'], flat=True),
                 outline=0)
    for k in range(3):   # ghat steps
        obj_from(box_bm((1.8, 0.45, 0.12), (o.x - 1.2, o.y + 1.65 + 0.42 * k, 0.06 + 0.0 * k)),
                 f'pukur_step{k}', mat('stone'), outline=0.015, smooth=False)
    palm_tree('pukur_palm1', o + Vector((-4.8, 5.2, 0)), h=5.2, lean=0.7)
    palm_tree('pukur_palm2', o + Vector((5.2, 6.0, 0)), h=4.6, lean=-0.6, seed=1)
    round_tree('pukur_tree', o + Vector((2.5, 8.0, 0)), h=3.4, r=1.3, seed=4)
    for i, x in enumerate((-3.0, 3.6)):
        bush(f'pukur_bush{i}', o + Vector((x, 1.9, 0)), r=0.45, seed=10 + i)
    return [water]


def build_chadokan(o):
    flat_patch('chadokan_earth', disc_points(o.x, o.y + 0.8, 3.8, 2.4, wobble=0.15, seed=4), 'earth')
    sx, sy = o.x + 0.3, o.y + 2.8
    counter = obj_from(box_bm((2.6, 0.9, 1.0), (sx, sy, 0.5)), 'stall_counter', mat('wood'),
                       outline=0.02, smooth=False)
    back = obj_from(box_bm((2.8, 0.15, 2.4), (sx, sy + 0.9, 1.2)), 'stall_back', mat('wood'),
                    outline=0.02, smooth=False)
    for px in (-1.35, 1.35):
        obj_from(box_bm((0.1, 0.1, 2.5), (sx + px, sy - 0.45, 1.25)), f'stall_post{px}', mat('wood'),
                 outline=0.012, smooth=False)
    # striped awning
    bm = bmesh.new()
    for k in range(8):
        sub = box_bm((2.9 / 8, 1.5, 0.05), (sx - 1.45 + 2.9 / 16 + k * 2.9 / 8, sy - 0.3, 2.55))
        merge(bm, sub, k % 2)
    awn = obj_from(bm, 'stall_awning', mat('awning1'), mat('awning2'), outline=0.02, smooth=False)
    awn.rotation_euler.x = math.radians(-12)
    kettle = bmesh.new()
    merge(kettle, C.ellipsoid_bm((0.16, 0.16, 0.14), subdiv=3, center=(sx - 0.6, sy, 1.15)))
    tb, _ = C.tube_bm([(sx - 0.6, sy - 0.14, 1.15), (sx - 0.6, sy - 0.32, 1.28)], lambda t: 0.025,
                      segments=8, cap_rings=1)
    merge(kettle, tb)
    obj_from(kettle, 'stall_kettle', mat('kettle', highlight=0.4), outline=0.012)
    for i in range(4):   # cups on the counter
        cb, _ = C.tube_bm([(sx + 0.2 + 0.22 * i, sy - 0.2, 1.0), (sx + 0.2 + 0.22 * i, sy - 0.2, 1.09)],
                          lambda t: 0.04, segments=10, cap_rings=1)
        obj_from(cb, f'stall_cup{i}', C.toon_material('set_cup', '#fbfbf7'), outline=0.006)
    obj_from(box_bm((2.2, 0.45, 0.08), (o.x - 1.8, o.y + 1.4, 0.45)), 'bench_top', mat('wood'),
             outline=0.015, smooth=False)
    for px in (-0.9, 0.9):
        obj_from(box_bm((0.08, 0.35, 0.45), (o.x - 1.8 + px, o.y + 1.4, 0.22)), f'bench_leg{px}',
                 mat('wood'), outline=0.01, smooth=False)
    round_tree('chadokan_tree', o + Vector((-4.6, 4.0, 0)), h=3.6, r=1.4, seed=7)
    palm_tree('chadokan_palm', o + Vector((4.4, 5.0, 0)), h=4.8, lean=-0.4, seed=2)
    bush('chadokan_bush', o + Vector((3.0, 2.0, 0)), r=0.5, seed=21)
    return [counter, back, awn]


def build_rasta(o):
    pts = [(o.x - 9 + i, o.y + 0.4 * math.sin(i * 0.5)) for i in range(19)]
    left = [(x, y - 1.0) for x, y in pts]
    right = [(x, y + 1.0) for x, y in reversed(pts)]
    flat_patch('rasta_path', left + right, 'path')
    for i in range(7):
        x = -7.5 + i * 2.5
        if i % 2:
            round_tree(f'rasta_tree{i}', o + Vector((x, 3.2 + hash01(i, 1), 0)), h=3.2, r=1.2, seed=i)
        else:
            palm_tree(f'rasta_palm{i}', o + Vector((x, 3.8, 0)), h=4.6, lean=0.3 * (1 if i % 4 else -1), seed=i)
        bush(f'rasta_bush{i}', o + Vector((x + 1.0, 1.9, 0)), r=0.4, seed=30 + i)
    bamboo_fence('rasta_fence', o + Vector((-6, 1.6, 0)), o + Vector((-2, 1.7, 0)))
    return []


def hills():
    bm = bmesh.new()
    for i in range(9):
        c = Vector((-30 + i * 9, 24 + 3 * hash01(i, 9), -1.0))
        r = 7 + 3 * hash01(i, 4)
        merge(bm, C.ellipsoid_bm((r, 3.0, 3.2 + 1.5 * hash01(i, 2)), subdiv=2, center=c))
    return obj_from(bm, 'set_hills', C.toon_material('set_hill', PAL['hill'], band=0.30, highlight=0.0),
                    outline=0)


def build_set(spots=None):
    """Build the whole village (or only some spots). Returns {spot: origin}."""
    ground()
    hills()
    builders = {'uthan': build_uthan, 'pukur': build_pukur, 'chadokan': build_chadokan,
                'rasta': build_rasta}
    for s in (spots or SPOTS):
        builders[s](spot_origin(s))
    return {s: spot_origin(s) for s in (spots or SPOTS)}


def render_stills(out_dir):
    out_dir = os.path.abspath(out_dir)
    C.reset_scene()
    C.setup_render(1280, 720, samples=24)
    C.setup_world(bg='#bfe3f6')
    C.add_lights()
    build_set()
    cam = C.add_camera(lens=28)
    shots = [('uthan_front', 'uthan', (0, -7.5, 2.2), (0, 2.0, 1.0)),
             ('uthan_left', 'uthan', (-6.5, -5.5, 2.6), (0, 2.2, 1.0)),
             ('uthan_right', 'uthan', (6.5, -5.5, 2.6), (0, 2.2, 1.0)),
             ('pukur', 'pukur', (0, -7.0, 2.4), (0, 3.0, 0.6)),
             ('chadokan', 'chadokan', (0, -6.5, 2.0), (0, 2.0, 1.1)),
             ('rasta', 'rasta', (0, -7.5, 2.2), (0, 2.0, 1.0))]
    items = []
    import sheets
    for name, spot, loc, tgt in shots:
        o = spot_origin(spot)
        cam.location = o + Vector(loc)
        C.aim(cam, o + Vector(tgt))
        path = os.path.join(out_dir, f'set_{name}.png')
        secs = C.render_still(path)
        print(f'[set] {name}: {secs:.1f}s')
        items.append((path, SPOTS[spot]['label_bn'], name))
    sheets.make_sheet(items, os.path.join(out_dir, 'set_sheet.png'), cols=3, cell=640, cell_h=360,
                      title='শিমুলপাড়া — 3D সেট (খসড়া)')


if __name__ == '__main__':
    a = C.script_args()
    render_stills(a[a.index('--out') + 1] if '--out' in a else 'renders/set')
