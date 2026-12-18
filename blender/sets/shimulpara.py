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
       'stone': '#cfc6b4', 'hill': '#a7d08f', 'flower': '#ff6f61', 'bamboo': '#c9b26a',
       'flower2': '#ffd23f', 'flower3': '#fff7f0', 'stem': '#4f8f3a', 'grass_tuft': '#7dbd5a',
       'grass_tuft2': '#5f9e45', 'dry_leaf': '#b9803f', 'pebble': '#b9ae9c', 'clay': '#c4683c',
       'leaf_far': '#6a9f74', 'shaft': '#fff1c8'}

# Time of day for a scene (episode script key "mood"; default day). World sky colours,
# key/rim light tint + strength factor, and whether the evening fireflies show.
MOODS = {
    'day':     dict(bg='#cfe9f4', sky_top='#5fa9e0', key='#ffe7c7', rim='#ffe2b8', k=1.00,
                    fireflies=False),
    'golden':  dict(bg='#ffd9a6', sky_top='#7da7d6', key='#ffc98a', rim='#ffb877', k=0.90,
                    fireflies=False),
    'evening': dict(bg='#f0a978', sky_top='#4b4f8f', key='#ffb070', rim='#ff9f6a', k=0.55,
                    fireflies=True),
}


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


def _lumpy(seed, amt=0.10):
    return lambda n: n * (1.0 + amt * math.sin(7 * n.x + seed) * math.sin(7 * n.y + 2 * seed)
                          * math.sin(7 * n.z + 1.0))


def round_tree(name, base, h=3.2, r=1.1, seed=0, clumps=18):
    """Trunk with two branches + a canopy of many lumpy leaf clumps (UPGRADE-SOFT P3)."""
    base = Vector(base)
    bm = bmesh.new()
    tb, _ = C.tube_bm([base, base + Vector((0.05, 0, h * 0.5)), base + Vector((0, 0, h * 0.78))],
                      lambda t: 0.17 * (1 - 0.45 * t), segments=10, cap_rings=2)
    merge(bm, tb, 0)
    for k, sx in enumerate((1, -1)):
        b0 = base + Vector((0.03, 0, h * (0.52 + 0.08 * k)))
        tb, _ = C.tube_bm([b0, b0 + Vector((sx * r * 0.45, 0.1 * sx, h * 0.22))],
                          lambda t: 0.08 * (1 - 0.5 * t), segments=8, cap_rings=2)
        merge(bm, tb, 0)
    top = base + Vector((0, 0, h * 0.95))
    for k in range(clumps):
        u, v, w = hash01(k, seed + 11), hash01(k, seed + 12), hash01(k, seed + 13)
        a = 2 * math.pi * u
        rad = math.sqrt(v)
        c = top + Vector((math.cos(a) * r * 0.85 * rad, math.sin(a) * r * 0.70 * rad,
                          (w - 0.35) * r * 0.75 * (1.1 - 0.5 * rad)))
        rr = r * (0.30 + 0.18 * hash01(k, seed + 14))
        merge(bm, C.ellipsoid_bm((rr, rr, rr * 0.85), subdiv=2, center=c,
                                 deform=_lumpy(seed + k)), 1 + (k % 2))
    merge(bm, C.ellipsoid_bm((r * 0.75, r * 0.70, r * 0.60), subdiv=3, center=top,
                             deform=_lumpy(seed, 0.08)), 1)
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


def bush(name, c, r=0.5, seed=0, flowers=True):
    """Lumpy leaf clumps; most bushes carry a few flowers (UPGRADE-SOFT P3)."""
    bm = bmesh.new()
    c = Vector(c)
    for k in range(7):
        off = Vector(((hash01(k, seed) - 0.5) * r * 1.6, (hash01(k, seed + 3) - 0.5) * r * 1.1,
                      r * (0.35 + 0.25 * hash01(k, seed + 5))))
        rr = r * (0.36 + 0.22 * hash01(k, seed + 7))
        merge(bm, C.ellipsoid_bm((rr, rr, rr * 0.8), subdiv=2, center=c + off,
                                 deform=_lumpy(seed + k, 0.12)), k % 2)
    if flowers and hash01(seed, 99) > 0.3:
        fk = 2 + (seed % 3)
        for k in range(6):
            a = 2 * math.pi * hash01(k, seed + 40)
            p = c + Vector((math.cos(a) * r * 0.75, -abs(math.sin(a)) * r * 0.55 - 0.05,
                            r * (0.45 + 0.35 * hash01(k, seed + 41))))
            merge(bm, C.ellipsoid_bm((0.045, 0.045, 0.02), subdiv=1, center=p), fk)
    return obj_from(bm, name, mat('leaf'), mat('leaf2'), mat('flower'), mat('flower2'),
                    mat('flower3'), outline=0.018)


# --------------------------------------------------------------------------
# ground cover + props (UPGRADE-SOFT P3)
# --------------------------------------------------------------------------
def scatter_points(o, n, seed, keep, xr=(-10.0, 10.0), yr=(-3.5, 10.0)):
    pts = []
    for i in range(n):
        x = o.x + xr[0] + (xr[1] - xr[0]) * hash01(i, seed)
        y = o.y + yr[0] + (yr[1] - yr[0]) * hash01(i, seed + 1)
        if keep(x, y):
            pts.append((x, y))
    return pts


def grass_tufts(name, pts, seed=0, h=0.17):
    """Clusters of thin blades (one flat-shaded mesh, no outline)."""
    bm = bmesh.new()
    for i, (x, y) in enumerate(pts):
        for b in range(5):
            j = i * 7 + b
            a = 2 * math.pi * hash01(j, seed)
            lean = 0.45 * hash01(j, seed + 1)
            hh = h * (0.55 + 0.7 * hash01(j, seed + 2))
            dx, dy = math.cos(a), math.sin(a)
            w = 0.013
            ox, oy = 0.04 * (hash01(j, seed + 3) - 0.5), 0.04 * (hash01(j, seed + 4) - 0.5)
            vs = [bm.verts.new((x + ox - dy * w, y + oy + dx * w, 0.0)),
                  bm.verts.new((x + ox + dy * w, y + oy - dx * w, 0.0)),
                  bm.verts.new((x + ox + dx * lean * hh, y + oy + dy * lean * hh, hh))]
            f = bm.faces.new(vs)
            f.material_index = b % 2
    return obj_from(bm, name, mat('grass_tuft'), mat('grass_tuft2'), outline=0, smooth=False)


def flowers(name, pts, seed=0):
    bm = bmesh.new()
    for i, (x, y) in enumerate(pts):
        hh = 0.10 + 0.12 * hash01(i, seed)
        tb, _ = C.tube_bm([(x, y, 0.0), (x + 0.01, y, hh)], lambda t: 0.004, segments=5, cap_rings=1)
        merge(bm, tb, 0)
        merge(bm, C.ellipsoid_bm((0.032, 0.032, 0.012), subdiv=1, center=(x + 0.01, y, hh)),
              1 + i % 3)
        merge(bm, C.ellipsoid_bm((0.011, 0.011, 0.009), subdiv=1, center=(x + 0.01, y - 0.002, hh + 0.008)), 2)
    return obj_from(bm, name, mat('stem'), mat('flower'), mat('flower2'), mat('flower3'), outline=0)


def pebbles_leaves(name, pts, seed=0):
    """Small stones and dry leaves lying on bare earth."""
    bm = bmesh.new()
    for i, (x, y) in enumerate(pts):
        if i % 2:
            r = 0.03 + 0.05 * hash01(i, seed)
            merge(bm, C.ellipsoid_bm((r, r * 0.8, r * 0.45), subdiv=1, center=(x, y, r * 0.15),
                                     deform=_lumpy(i, 0.15)), 0)
        else:
            a = 2 * math.pi * hash01(i, seed + 2)
            leaf = C.ellipsoid_bm((0.05, 0.022, 0.004), subdiv=1)
            C.transform_bm(leaf, lambda co, a=a: Matrix.Rotation(a, 3, 'Z') @ co + Vector((x, y, 0.006)))
            merge(bm, leaf, 1)
    return obj_from(bm, name, mat('pebble'), mat('dry_leaf'), outline=0, smooth=True)


def clay_pot(name, base, size=1.0):
    """Kolshi: round belly, narrow neck, flared lip."""
    base = Vector(base)

    def r(t):
        if t < 0.78:
            return size * (0.07 + 0.15 * math.sin(math.pi * (0.12 + t / 0.78 * 0.88)) ** 0.9)
        if t < 0.92:
            return size * (0.075 - 0.01 * math.sin(math.pi * (t - 0.78) / 0.14))
        return size * (0.075 + 0.025 * (t - 0.92) / 0.08)
    tb, _ = C.tube_bm([base, base + Vector((0, 0, 0.22 * size)), base + Vector((0, 0, 0.44 * size))],
                      r, segments=20, cap_rings=2)
    return obj_from(tb, name, mat('clay', highlight=0.2), outline=0.012)


def tree_line(y0=17.0, x0=-34.0, x1=54.0, seed=50):
    """Distant row of simple trees: depth behind every spot (the fog fades it)."""
    bm = bmesh.new()
    x, k = x0, 0
    while x < x1:
        h = 3.0 + 2.2 * hash01(k, seed)
        r = 1.2 + 0.9 * hash01(k, seed + 1)
        c = Vector((x, y0 + 3.0 * hash01(k, seed + 2), h))
        for j in range(3):
            off = Vector(((hash01(j, k) - 0.5) * r, 0.0, (hash01(j, k + 9) - 0.4) * r * 0.6))
            merge(bm, C.ellipsoid_bm((r * 0.7, r * 0.6, r * 0.65), subdiv=2, center=c + off,
                                     deform=_lumpy(k + j, 0.08)))
        tb, _ = C.tube_bm([Vector((x, c.y, 0)), Vector((x, c.y, h))], lambda t: 0.15, segments=6,
                          cap_rings=1)
        merge(bm, tb)
        x += 2.0 + 2.4 * hash01(k, seed + 3)
        k += 1
    return obj_from(bm, 'set_treeline', C.toon_material('set_leaf_far', PAL['leaf_far'], highlight=0.0),
                    outline=0)


def light_shafts(o, ground_pts, length=7.0):
    """Soft style only: faint sun shafts (fake god rays) slanting along the key light."""
    if C.STYLE != 'soft':
        return None
    d = Vector((0.55, 0.75, -0.75)).normalized()          # key-light travel direction
    bm = bmesh.new()
    for i, (x, y) in enumerate(ground_pts):
        g = o + Vector((x, y, 0.0))
        tb, _ = C.tube_bm([g - d * length, g], lambda t: 0.30 + 0.35 * t + 0.1 * hash01(i, 3),
                          segments=16, cap_rings=1)
        merge(bm, tb)
    obj = C.bm_object(bm, 'set_shafts_%d' % int(o.x))
    m = bpy.data.materials.new('set_shaft_mat')
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, Lk = nt.nodes, nt.links
    out = N.new('ShaderNodeOutputMaterial')
    lw = N.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.5
    inv = N.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    Lk.new(lw.outputs['Facing'], inv.inputs[1])
    sq = N.new('ShaderNodeMath')
    sq.operation = 'POWER'
    Lk.new(inv.outputs[0], sq.inputs[0])
    sq.inputs[1].default_value = 2.5
    amt = N.new('ShaderNodeMath')
    amt.operation = 'MULTIPLY'
    Lk.new(sq.outputs[0], amt.inputs[0])
    amt.inputs[1].default_value = 0.10
    em = N.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = C.rgba(PAL['shaft'])
    em.inputs['Strength'].default_value = 1.6
    tr = N.new('ShaderNodeBsdfTransparent')
    mix = N.new('ShaderNodeMixShader')
    Lk.new(amt.outputs[0], mix.inputs['Fac'])
    Lk.new(tr.outputs[0], mix.inputs[1])
    Lk.new(em.outputs[0], mix.inputs[2])
    Lk.new(mix.outputs[0], out.inputs['Surface'])
    if hasattr(m, 'surface_render_method'):
        m.surface_render_method = 'BLENDED'
    obj.visible_shadow = False
    C.assign(obj, m)
    return obj


def fireflies(o, seed=0, n=140):
    """Emissive firefly points over the spot (soft style). Built hidden: only the
    'evening' mood shows them (apply_mood), so day scenes get no glowing specks."""
    if C.STYLE != 'soft':
        return None
    n = max(1, int(n * min(1.0, C.DENSITY)))
    bm = bmesh.new()
    for i in range(n):
        x = o.x + 14.0 * (hash01(i, seed + 21) - 0.5)
        y = o.y + 10.0 * hash01(i, seed + 22) - 2.0
        z = 0.25 + 1.6 * hash01(i, seed + 23)
        r = 0.008 + 0.012 * hash01(i, seed + 24)
        merge(bm, C.ellipsoid_bm((r, r, r), subdiv=1, center=(x, y, z)))
    obj = C.bm_object(bm, 'set_fireflies_%d' % seed)
    m = bpy.data.materials.get('set_firefly_mat')   # one shared material for every spot
    if m is None:
        m = bpy.data.materials.new('set_firefly_mat')
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = C.rgba('#ffe9a8')
        em.inputs['Strength'].default_value = 2.2
        nt.links.new(em.outputs[0], out.inputs['Surface'])
    obj.visible_shadow = False
    obj['firefly'] = True
    obj.hide_render = obj.hide_viewport = True
    C.assign(obj, m)
    return obj


def dress_spot(o, keep_grass, keep_bare, seed):
    """Grass tufts + flowers where it is green, pebbles/leaves where it is bare."""
    actors = lambda x, y: (x - o.x) ** 2 / 2.6 ** 2 + (y - o.y) ** 2 / 1.6 ** 2 > 1.0  # noqa: E731
    d = C.DENSITY          # quality preset: draft 0.35, normal/final 1.0 (CARTOON_DENSITY overrides)
    g = scatter_points(o, int(9000 * d), seed, lambda x, y: keep_grass(x, y) and actors(x, y))
    grass_tufts('set_grass_%d' % seed, g, seed)
    f = scatter_points(o, int(900 * d), seed + 5, lambda x, y: keep_grass(x, y) and actors(x, y))
    flowers('set_flowers_%d' % seed, f, seed)
    b = scatter_points(o, int(700 * d), seed + 9, keep_bare, xr=(-5.0, 5.0), yr=(-2.5, 4.0))
    pebbles_leaves('set_pebbles_%d' % seed, b, seed)
    fireflies(o, seed)


def _in_ellipse(x, y, cx, cy, rx, ry):
    return (x - cx) ** 2 / rx ** 2 + (y - cy) ** 2 / ry ** 2 < 1.0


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
    for i, (x, y, sz) in enumerate(((-1.7, 2.75, 1.0), (-1.3, 2.85, 0.8), (2.4, 2.8, 0.9))):
        clay_pot(f'uthan_pot{i}', o + Vector((x, y, 0)), sz)
    earth = lambda x, y: _in_ellipse(x, y, o.x, o.y + 0.6, 4.2, 2.6)  # noqa: E731
    house = lambda x, y: abs(x - hx) < 3.0 and abs(y - hy) < 2.0     # noqa: E731
    dress_spot(o, lambda x, y: not earth(x, y) and not house(x, y), earth, 1)
    light_shafts(o, [(-2.6, 3.6), (1.6, 6.0), (4.0, 3.2)])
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
    clay_pot('pukur_pot', o + Vector((-2.3, 1.55, 0.12)), 0.9)
    bank = lambda x, y: _in_ellipse(x, y, o.x, o.y + 4.2, 5.7, 3.1)  # noqa: E731
    near = lambda x, y: _in_ellipse(x, y, o.x, o.y + 0.4, 3.2, 1.3)  # noqa: E731
    dress_spot(o, lambda x, y: not bank(x, y), lambda x, y: near(x, y) and not bank(x, y), 2)
    light_shafts(o, [(-3.5, 6.5), (3.0, 7.5)])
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
    clay_pot('chadokan_pot', o + Vector((1.9, 2.4, 0)), 0.85)
    earth = lambda x, y: _in_ellipse(x, y, o.x, o.y + 0.8, 3.8, 2.4)  # noqa: E731
    stall = lambda x, y: abs(x - sx) < 1.7 and abs(y - sy - 0.2) < 1.1  # noqa: E731
    dress_spot(o, lambda x, y: not earth(x, y) and not stall(x, y), earth, 3)
    light_shafts(o, [(-3.8, 4.5), (2.5, 6.0)])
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
    path = lambda x, y: abs(y - (o.y + 0.4 * math.sin((x - o.x + 9) * 0.5))) < 1.05  # noqa: E731
    dress_spot(o, lambda x, y: not path(x, y), path, 4)
    light_shafts(o, [(-4.0, 3.8), (0.5, 4.5), (5.0, 3.6)])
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
    tree_line()
    builders = {'uthan': build_uthan, 'pukur': build_pukur, 'chadokan': build_chadokan,
                'rasta': build_rasta}
    for s in (spots or SPOTS):
        builders[s](spot_origin(s))
    return {s: spot_origin(s) for s in (spots or SPOTS)}


def apply_mood(mood='day'):
    """Set the time of day: sky, key/rim light tint and strength, fireflies.
    Call after C.add_lights() and build_set(). Unknown names fall back to 'day'.
    Can be called again to switch (the stills render day, golden and evening)."""
    mood = (mood or 'day').strip().lower()
    if mood not in MOODS:
        print(f'[set] unknown mood {mood!r}, using day (known: {", ".join(MOODS)})')
        mood = 'day'
    m = MOODS[mood]
    C.setup_world(bg=m['bg'], sky_top=m['sky_top'])
    for name, tint in (('Key', m['key']), ('Rim', m['rim'])):
        ob = bpy.context.scene.objects.get(name)
        if ob is None or ob.type != 'LIGHT':
            continue
        if 'base_energy' not in ob:          # strength as add_lights made it
            ob['base_energy'] = ob.data.energy
        if C.STYLE == 'soft':
            ob.data.color = C.rgba(tint)[:3]
        ob.data.energy = float(ob['base_energy']) * m['k']
    for ob in bpy.data.objects:
        if ob.get('firefly'):
            ob.hide_render = ob.hide_viewport = not m['fireflies']
    bpy.context.scene['mood'] = mood
    return mood


def render_stills(out_dir):
    out_dir = os.path.abspath(out_dir)
    C.reset_scene()
    C.setup_render(1280, 720, samples=24)
    C.add_lights()
    build_set()
    apply_mood('day')
    st = C.scene_stats()
    print(f'[set] mesh_objects={st["mesh_objects"]} polygons={st["polygons"]} density={st["density"]}')
    cam = C.add_camera(lens=28)
    shots = [('uthan_front', 'uthan', (0, -7.5, 2.2), (0, 2.0, 1.0)),
             ('uthan_left', 'uthan', (-6.5, -5.5, 2.6), (0, 2.2, 1.0)),
             ('uthan_right', 'uthan', (6.5, -5.5, 2.6), (0, 2.2, 1.0)),
             ('pukur', 'pukur', (0, -7.0, 2.4), (0, 3.0, 0.6)),
             ('chadokan', 'chadokan', (0, -6.5, 2.0), (0, 2.0, 1.1)),
             ('rasta', 'rasta', (0, -7.5, 2.2), (0, 2.0, 1.0))]
    items, timing = [], []
    import sheets
    for name, spot, loc, tgt in shots:
        o = spot_origin(spot)
        cam.location = o + Vector(loc)
        C.aim(cam, o + Vector(tgt))
        path = os.path.join(out_dir, f'set_{name}.png')
        secs = C.render_still(path)
        print(f'[set] {name}: {secs:.1f}s')
        items.append((path, SPOTS[spot]['label_bn'], name))
        timing.append(f'{name}: {secs:.1f}s')
    sheets.make_sheet(items, os.path.join(out_dir, 'set_sheet.png'), cols=3, cell=640, cell_h=360,
                      title='শিমুলপাড়া — 3D সেট (খসড়া)')
    # P6 hero stills: the courtyard at golden hour and in the evening (fireflies)
    o = spot_origin('uthan')
    cam.location = o + Vector((-3.2, -7.8, 1.6))
    C.aim(cam, o + Vector((0.6, 2.4, 1.2)))
    hero = []
    for mood, bn in (('golden', 'বিকেলের আলো'), ('evening', 'সন্ধ্যা')):
        apply_mood(mood)
        path = os.path.join(out_dir, f'set_uthan_{mood}.png')
        secs = C.render_still(path)
        print(f'[set] uthan_{mood}: {secs:.1f}s')
        hero.append((path, bn, f'uthan {mood}'))
        timing.append(f'uthan_{mood}: {secs:.1f}s')
    sheets.make_sheet(hero, os.path.join(out_dir, 'set_hero_sheet.png'), cols=2, cell=640, cell_h=360,
                      title='শিমুলপাড়া — উঠান, বিকেল ও সন্ধ্যা (খসড়া)')
    with open(os.path.join(out_dir, 'set_stats.txt'), 'w', encoding='utf-8') as fh:
        fh.write(f'quality: {C.QUALITY}\nstyle: {C.STYLE}\ngpu: {C.gpu_name()}\n'
                 f'mesh_objects: {st["mesh_objects"]}\npolygons: {st["polygons"]}\n'
                 f'density: {st["density"]}\n' + '\n'.join(timing) + '\n')


if __name__ == '__main__':
    a = C.script_args()
    render_stills(a[a.index('--out') + 1] if '--out' in a else 'renders/set')
