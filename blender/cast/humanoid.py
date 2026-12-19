"""humanoid.py — spec-driven procedural cartoon human (Blender / bpy).

Used by arif / mitu / rasel / ma / rahim_dadu / karim_chacha. Rigid toon parts
parented to bones (big-head cartoon proportions), shared face/eye kit from
rigkit. Faces -Y, stands on z=0.

Bones: root, hips, spine, head, eye_L/R, lid_L/R, arm_L/R, forearm_L/R, hand_L/R,
       leg_L/R, shin_L/R, foot_L/R.   L = +X (the character's left).
Conventions (all bones local X = world X at rest):
  arm/leg/shin rotation.x  + = swing backwards ; - = forwards/up
  arm rotation.z           raise sideways: + for R, - for L (use animate.side_out)
  hips/spine location[1]   vertical ; spine rotation.x + = lean forward
  head rotation.x + = nod down, .y = yaw (+ = turn to own left), .z = tilt
"""
import math

import bmesh
import bpy
from mathutils import Vector

import common as C
import rigkit as K
from rigkit import merge

DEFAULT = {
    'skin': '#f2b98a', 'eye_in': '#9a6a3e', 'eye_out': '#2e170a', 'hair': '#2b1a12',
    'brow': None, 'blush': '#f49b86', 'lips': '#6b2a2a',
}


def _shade(hex_color, k):
    h = hex_color.lstrip('#')
    return '#' + ''.join('%02x' % max(0, min(255, int(int(h[i:i + 2], 16) * k))) for i in (0, 2, 4))


def _mat_skin(spec, name):
    return C.toon_material(name, spec['skin'], shade_tint=(0.86, 0.70, 0.64),
                           layers=[('blush', spec.get('blush', DEFAULT['blush']), 0.5)])


def build_materials(spec):
    p = spec['name']
    top, bottom = spec['top'], spec['bottom']
    M = {}
    M['skin'] = _mat_skin(spec, p + '_skin')
    M['skin_plain'] = C.toon_material(p + '_skin_plain', spec['skin'], shade_tint=(0.86, 0.70, 0.64))
    M['eye'] = C.toon_material(p + '_eye', '#ffffff', shade_tint=(0.86, 0.88, 0.92), highlight=0.0)
    M['iris'] = C.gradient_material(p + '_iris', spec.get('eye_in', DEFAULT['eye_in']),
                                    spec.get('eye_out', DEFAULT['eye_out']), 'rad')
    M['pupil'] = C.toon_material(p + '_pupil', '#111111', flat=True)
    M['shine'] = C.toon_material(p + '_shine', '#ffffff', flat=True)
    M['brow'] = C.toon_material(p + '_brow', spec.get('brow') or spec.get('hair', DEFAULT['hair']),
                                flat=True)
    M['mouth'] = C.toon_material(p + '_mouth', spec.get('lips', DEFAULT['lips']), flat=True)
    M['tongue'] = C.toon_material(p + '_tongue', '#ff7f8f')
    hair_c = spec.get('hair', DEFAULT['hair'])
    M['hair'] = C.toon_material(p + '_hair', hair_c, shade_tint=(0.70, 0.66, 0.70), highlight=0.08,
                                layers=[('hi', spec.get('hair_hi') or _shade(hair_c, 2.2), 0.5)])
    M['ear_in'] = C.toon_material(p + '_skin_ear', _shade(spec['skin'], 0.86),
                                  shade_tint=(0.86, 0.70, 0.64))
    layers = []
    if top.get('stripe'):
        layers.append(('stripe', top['stripe'], 0.5))
    if top.get('check'):
        layers.append(('check', top['check'], 0.5))
    if top.get('placket'):
        layers.append(('placket', top['placket'], 0.5))
    M['top'] = C.toon_material(p + '_top', top['color'], layers=layers)
    # sleeves: skin with top colour where the 'sleeve' attribute is set
    M['arm'] = C.toon_material(p + '_arm', spec['skin'], shade_tint=(0.86, 0.70, 0.64),
                               layers=[('sleeve', top['color'], 0.5)]
                               + ([('check', top['check'], 0.5)] if top.get('check') else []))
    blayers = []
    if bottom.get('border'):
        blayers.append(('border', bottom['border'], 0.5))
    if bottom.get('check'):
        blayers.append(('check', bottom['check'], 0.5))
    M['bottom'] = C.toon_material(p + '_bottom', bottom['color'], layers=blayers)
    M['leg'] = C.toon_material(p + '_leg', spec['skin'], shade_tint=(0.86, 0.70, 0.64),
                               layers=[('cloth', bottom.get('leg_color', bottom['color']), 0.5)])
    shoes = spec.get('shoes') or {'color': '#8a5a3a', 'sole': '#5a3a22'}
    M['shoe'] = C.toon_material(p + '_shoe', shoes['color'],
                                layers=[('sole', shoes.get('sole', '#ffffff'), 0.5)])
    M['sole'] = C.toon_material(p + '_sole', shoes.get('sole', '#ffffff'), highlight=0.1)
    M['seam'] = C.toon_material(p + '_seam', _shade(bottom['color'], 0.62), flat=True)
    M['collar'] = C.toon_material(p + '_collar', top.get('collar_color', top['color']))
    for key, col in spec.get('colors', {}).items():
        M[key] = C.toon_material(f'{p}_{key}', col)
    return M


# --------------------------------------------------------------------------
# layout
# --------------------------------------------------------------------------
def layout(spec):
    L = {}
    L['ankle'] = spec.get('ankle', 0.08)
    L['knee'] = L['ankle'] + spec['shin']
    L['hip'] = L['knee'] + spec['thigh']
    L['shoulder'] = L['hip'] + spec['torso']
    L['neck_top'] = L['shoulder'] + spec.get('neck', 0.06)
    hr = Vector(spec['head_r'])
    L['head_c'] = Vector((0.0, -0.02, L['neck_top'] + hr.z * 0.80))
    L['head_r'] = hr
    L['head_top'] = L['head_c'].z + hr.z
    L['hip_w'] = spec.get('hip_w', 0.09)
    L['sh_w'] = spec.get('shoulder_w', 0.20)
    L['elbow'] = L['shoulder'] - 0.03 - spec['arm_upper']
    L['wrist'] = L['elbow'] - spec['arm_lower']
    return L


def bone_specs(spec, L, eye_centres, eye_r):
    s = [('root', (0, 0, 0), (0, 0, 0.2), None),
         ('hips', (0, 0, L['hip']), (0, 0, L['hip'] + 0.12), 'root'),
         ('spine', (0, 0, L['hip'] + 0.02), (0, 0, L['shoulder']), 'hips'),
         ('head', (0, 0, L['shoulder'] + 0.01), (0, 0, L['head_top']), 'spine')]
    s += K.eye_bone_specs(eye_centres, eye_r * 1.2)
    for side, sx in (('L', 1), ('R', -1)):
        sh = (sx * L['sh_w'], 0, L['shoulder'] - 0.03)
        el = (sx * (L['sh_w'] + 0.03), 0, L['elbow'])
        wr = (sx * (L['sh_w'] + 0.045), -0.01, L['wrist'])
        s += [(f'arm_{side}', sh, el, 'spine'),
              (f'forearm_{side}', el, wr, f'arm_{side}'),
              (f'hand_{side}', wr, (wr[0], wr[1], wr[2] - 0.08), f'forearm_{side}')]
        hx = sx * L['hip_w']
        s += [(f'leg_{side}', (hx, 0, L['hip']), (hx, 0, L['knee']), 'hips'),
              (f'shin_{side}', (hx, 0, L['knee']), (hx, 0, L['ankle']), f'leg_{side}'),
              (f'foot_{side}', (hx, 0, L['ankle']), (hx, -0.12, 0.03), f'shin_{side}')]
    return s


# --------------------------------------------------------------------------
# hair
# --------------------------------------------------------------------------
def _scalp(head, scale=1.05, front_line=0.45, back_low=-0.35):
    hr = head.r * scale
    bm = C.ellipsoid_bm(hr, subdiv=4, center=head.c)

    def keep(co):
        n = head.norm(co) / scale
        if n.y < -0.25 and n.z < front_line:     # face stays clear
            return False
        if n.y >= -0.25 and n.z < back_low:      # nape cut
            return False
        if abs(n.x) > 0.80 and n.z < 0.15 and n.y < 0.2:   # ears stay clear
            return False
        return True
    return K.clip_bm(bm, keep)


def _curly_clumps(bm, head):
    """Curly hair as ~150 tapered, curling clumps over a scalp shell (no gaps):
    they flow from the crown; the fringe sweeps sideways so the brows stay visible."""
    s = head.r.x / 0.25
    merge(bm, _scalp(head, 1.03, front_line=0.62, back_low=-0.72))
    crown = head.c + Vector((0.0, head.r.y * 0.15, head.r.z))
    for i, d in enumerate(K.fib_dirs(150)):
        n = d
        if n.z < -0.55 or (n.y < -0.30 and n.z < 0.66) or (abs(n.x) > 0.75 and n.z < 0.25 and n.y < 0.3):
            continue
        p, nn = head.along(d)
        p = head.c + (p - head.c) * 1.02
        if n.y < -0.30:                                  # fringe: side sweep (to own left)
            flow = Vector((0.85, 0.0, -0.35))
        else:
            flow = p - crown
        flow = flow - nn * flow.dot(nn)
        if flow.length < 1e-3:
            flow = Vector((K.hash01(i, 5) - 0.5, K.hash01(i, 6) - 0.5, 0.0)) - nn * 0.0
            flow = flow - nn * flow.dot(nn)
        flow.normalize()
        side = nn.cross(flow) * (1.0 if K.hash01(i, 7) > 0.5 else -1.0)
        L = (0.075 + 0.035 * K.hash01(i, 8)) * s
        rad = (0.030 + 0.012 * K.hash01(i, 9)) * s
        pts = [p - nn * rad * 0.4,
               p + flow * L * 0.35 + nn * L * 0.22,
               p + flow * L * 0.70 + nn * L * 0.20 + side * L * 0.18,
               p + flow * L * 0.82 + nn * L * 0.04 + side * L * 0.33,
               p + flow * L * 0.64 - nn * L * 0.02 + side * L * 0.30]
        tb, _ = C.tube_bm(C.smooth_path(pts, 14),
                          lambda t, r=rad: r * (0.6 + 0.4 * math.sin(math.pi * min(1.0, 0.25 + 0.9 * t)))
                          * (1.0 - 0.42 * t), segments=9, cap_rings=2)
        merge(bm, tb)


def build_hair(spec, head, M):
    style = spec.get('hair_style', 'short')
    bm = bmesh.new()
    mat_extra = []
    if style in ('short', 'braids', 'bun', 'cap'):
        merge(bm, _scalp(head))
        for i, fx in enumerate((-0.5, -0.2, 0.15, 0.45)):    # fringe clumps
            p, n = head.front(head.c.x + fx * head.r.x, head.c.z + 0.55 * head.r.z)
            merge(bm, C.ellipsoid_bm((0.07 * head.r.x / 0.25, 0.04, 0.05), subdiv=2,
                                     center=p + n * 0.02))
    if style == 'curly' and spec.get('detail'):
        _curly_clumps(bm, head)
    elif style == 'curly':
        merge(bm, _scalp(head, 1.02, front_line=0.55))
        for i, d in enumerate(K.fib_dirs(140)):
            n = d
            if n.z < -0.10 or (n.y < -0.45 and n.z < 0.50) or (abs(n.x) > 0.75 and n.z < 0.25 and n.y < 0.3):
                continue
            p, nn = head.along(d)
            rad = (0.060 + 0.025 * K.hash01(i, 3)) * head.r.x / 0.25
            merge(bm, C.ellipsoid_bm((rad, rad, rad * 0.9), subdiv=2, center=p + nn * rad * 0.35))
    if style == 'braids':
        for sx in (1, -1):
            top = head.c + Vector((sx * head.r.x * 0.80, head.r.y * 0.25, -head.r.z * 0.15))
            for k in range(5):
                r = 0.050 - 0.004 * k
                merge(bm, C.ellipsoid_bm((r, r, r * 1.15), subdiv=2,
                                         center=top + Vector((sx * 0.02 * k, 0.01 * k, -0.075 * k))))
            bow = top + Vector((sx * 0.02, 0.0, 0.05))
            for bx in (-1, 1):
                merge(bm, C.ellipsoid_bm((0.045, 0.02, 0.03), subdiv=2,
                                         center=bow + Vector((bx * 0.04, 0, 0)),
                                         deform=None), 1)
            end = top + Vector((sx * 0.09, 0.05, -0.38))
            merge(bm, C.ellipsoid_bm((0.035, 0.02, 0.025), subdiv=2, center=end), 1)
        mat_extra.append(M.get('ribbon') or M['top'])
    if style == 'bun':
        merge(bm, C.ellipsoid_bm((0.11, 0.10, 0.10), subdiv=3,
                                 center=head.c + Vector((0, head.r.y * 0.95, head.r.z * 0.30))))
    if style == 'bald_white':
        ring = C.ellipsoid_bm(head.r * 1.04, subdiv=4, center=head.c)

        def keep(co):
            n = head.norm(co) / 1.04
            return -0.45 < n.z < 0.30 and n.y > -0.35 and not (abs(n.x) > 0.82 and n.z < 0.1 and n.y < 0.1)
        merge(bm, K.clip_bm(ring, keep))
    if style == 'cap':
        cap_col = len(mat_extra) + 1
        dome = C.ellipsoid_bm(head.r * 1.09, subdiv=4, center=head.c)
        merge(bm, K.clip_bm(dome, lambda co: head.norm(co).z / 1.09 > 0.28), cap_col)
        brim_c = head.c + Vector((0, head.r.y * 0.95, head.r.z * 0.42))   # backwards cap
        merge(bm, C.ellipsoid_bm((0.17, 0.16, 0.025), subdiv=3, center=brim_c), cap_col)
        merge(bm, C.ellipsoid_bm((0.025, 0.025, 0.02), subdiv=2,
                                 center=head.c + Vector((0, 0, head.r.z * 1.10))), cap_col)
        mat_extra.append(M['cap'])
    hair = C.bm_object(bm, spec['name'] + '_hair')
    if style == 'curly' and spec.get('detail'):
        # warm highlight band across the upper curls (broken up by the clumps)
        C.point_attr_from(hair, 'hi', lambda co: (1.0 - abs(head.norm(co).z - 0.62) / 0.16)
                          * (1.0 if head.norm(co).y < 0.35 else 0.4))
    C.assign(hair, M['hair'], *mat_extra)
    C.add_outline(hair, 0.009)
    return hair


# --------------------------------------------------------------------------
# body parts
# --------------------------------------------------------------------------
def build_head_parts(spec, L, M):
    p = spec['name']
    head = K.Ellip(L['head_c'], L['head_r'])
    cheeks = spec.get('cheeks', 0.0)

    def chubby(n):   # Round 2: not a ball - full low cheeks, small round chin,
        # flatter face front, slight brow ridge, narrower temples
        if cheeks <= 0:
            return n
        k = cheeks * math.exp(-(((abs(n.x) - 0.55) / 0.26) ** 2 + ((n.z + 0.30) / 0.24) ** 2)) \
            * max(0.0, -n.y) ** 0.5
        v = n * (1.0 + k)
        low = max(0.0, -n.z)                       # widen low cheeks/jaw
        v.x *= 1.0 + 0.10 * low * max(0.0, abs(n.x) - 0.3)
        if n.z < -0.55:                            # small round chin
            v.x *= 1.0 - 0.22 * ((-n.z - 0.55) / 0.45)
        if n.y < -0.55 and abs(n.z) < 0.45:        # flatter face front
            v.y *= 0.94
        ridge = math.exp(-((n.z - 0.42) / 0.14) ** 2) * max(0.0, -n.y)
        v.y -= 0.035 * ridge                       # brow ridge
        if n.z > 0.25 and abs(n.x) > 0.55:         # narrower temples
            v.x *= 0.96
        return v
    hobj = C.ellipsoid(p + '_head', head.r, center=head.c, subdiv=5, deform=chubby)
    C.assign(hobj, M['skin'])

    def blush(co):
        n = head.norm(co)
        if n.y > -0.2:
            return 0.0
        d = math.hypot((abs(n.x) - 0.52) / 0.22, (n.z + 0.30) / 0.14)
        return max(0.0, 1.0 - d) ** 2 * 0.75
    C.point_attr_from(hobj, 'blush', blush)
    C.add_outline(hobj, 0.010)

    bm = bmesh.new()
    for sx in (1, -1):    # ears
        m = head.frame_dir((sx * 1.0, 0.05, -0.05), out=-0.01)
        merge(bm, C.ellipsoid_bm((0.045, 0.060, 0.072), subdiv=3), 0, m)
    nm = head.frame(0.0, head.c.z - 0.12 * head.r.z, out=0.01)
    nose_r = spec.get('nose', (0.030, 0.020, 0.024))
    merge(bm, C.ellipsoid_bm(nose_r, subdiv=3), 0, nm)
    if spec.get('detail'):
        for sx in (1, -1):                        # inner ear (darker skin)
            ec = head.frame_dir((sx * 1.0, 0.05, -0.05), out=-0.01) @ Vector((0, 0, 0))
            merge(bm, C.ellipsoid_bm((0.034, 0.012, 0.042), subdiv=3,
                                     center=ec + Vector((sx * 0.010, -0.022, 0.0))), 1)
    feats = C.bm_object(bm, p + '_ears_nose')
    C.assign(feats, M['skin_plain'], M['ear_in'])
    C.add_outline(feats, 0.008)

    eye_r = spec.get('eye_r', 0.058) * head.r.x / 0.25
    eye_x = spec.get('eye_sep', 0.088) * head.r.x / 0.25
    eye_z = head.c.z + 0.10 * head.r.z
    sclera, irises, lids, centres = K.build_eyes(p, head, eye_x, eye_z, eye_r, M, inset=0.80,
                                                 lid_mat=M['skin_plain'])
    bhw = eye_r * 1.05
    brow_frames = [(head.frame(sx * (eye_x + 0.004), eye_z + eye_r * 1.75, out=0.004), sx)
                   for sx in (1, -1)]
    mouth_z = head.c.z - 0.42 * head.r.z
    mouth_frame = head.frame(0.0, mouth_z, out=0.002)
    exprs = K.HUMAN_EXPR
    face = K.build_face(p, brow_frames, bhw, eye_r * 0.22, mouth_frame, M, exprs,
                        mouth_scale=0.85 * head.r.x / 0.25, mouth_basis=K.HUMAN_BASIS,
                        curv=1.0 / (2 * head.r.y))
    hair = build_hair(spec, head, M)
    extras = build_head_extras(spec, head, centres, eye_r, M)
    return dict(head=hobj, feats=feats, sclera=sclera, irises=irises, lids=lids, face=face,
                hair=hair, extras=extras, centres=centres, eye_r=eye_r, ellip=head,
                mouth_frame=mouth_frame, exprs=exprs)


def build_head_extras(spec, head, centres, eye_r, M):
    p = spec['name']
    out = []
    ex = spec.get('extras', ())
    if 'glasses' in ex:
        bm = bmesh.new()
        for side in 'LR':
            c = centres[side] + Vector((0, -eye_r * 1.0, 0))
            ring = [c + Vector((math.cos(a) * eye_r * 1.30, 0, math.sin(a) * eye_r * 1.15))
                    for a in [2 * math.pi * i / 28 for i in range(29)]]
            tb, _ = C.tube_bm(ring, lambda t: 0.0065, segments=8, cap_rings=1)
            merge(bm, tb)
        a = centres['L'] + Vector((-eye_r * 1.30, -eye_r, 0.01))
        b = centres['R'] + Vector((eye_r * 1.30, -eye_r, 0.01))
        tb, _ = C.tube_bm([a, (a + b) / 2 + Vector((0, -0.005, 0.01)), b], lambda t: 0.006,
                          segments=8, cap_rings=1)
        merge(bm, tb)
        g = C.bm_object(bm, p + '_glasses')
        C.assign(g, M['glasses'])
        out.append(g)
    if 'beard' in ex or 'mustache' in ex:
        bm = bmesh.new()
        if 'beard' in ex:
            bf = head.frame_dir((0, -0.55, -0.85), out=0.0)
            merge(bm, C.ellipsoid_bm((0.17 * head.r.x / 0.23, 0.09, 0.15), subdiv=4,
                                     center=(0, 0.02, -0.06)), 0, bf)
        mf = head.frame(0.0, head.c.z - 0.30 * head.r.z, out=0.012)
        for sx in (1, -1):
            merge(bm, C.ellipsoid_bm((0.055, 0.02, 0.022), subdiv=3,
                                     center=(sx * 0.045, 0, -0.005),
                                     deform=lambda n: Vector((n.x, n.y, n.z - 0.2 * n.x * n.x))),
                  0, mf)
        bd = C.bm_object(bm, p + '_beard')
        C.assign(bd, M['beard'])
        C.add_outline(bd, 0.007)
        out.append(bd)
    return out


def _sleeve_attr(obj, param, upto):
    C.set_point_attr(obj, 'sleeve', [1.0 if t <= upto else 0.0 for t in param])


def build_body_parts(spec, L, M):
    """Returns {bone: [objects]} for torso, limbs and clothing."""
    p = spec['name']
    top, bottom = spec['top'], spec['bottom']
    parts = {}
    tr = spec.get('torso_r', (0.17, 0.12))
    belly = spec.get('belly', 0.0)
    hip, sh = L['hip'], L['shoulder']
    tc = Vector((0, 0, (hip + sh) / 2 + 0.01))
    tz = (sh - hip) / 2 + 0.05

    detail = spec.get('detail', False)

    def torso_shape(n):
        w = 1.0 + 0.10 * n.z + belly * max(0.0, -n.z + 0.2) * 0.6
        d = 1.0 + belly * max(0.0, 0.6 - abs(n.z + 0.2)) * (1.0 if n.y < 0 else 0.3)
        if detail:   # cloth folds: bunching at the hem + soft creases from the armpits
            ang = math.atan2(n.y, n.x)
            fold = 0.022 * max(0.0, -n.z - 0.45) / 0.55 * math.sin(11 * ang + 0.7)
            crease = -0.018 * math.exp(-((n.z - 0.10 + 0.55 * (abs(n.x) - 0.45)) / 0.09) ** 2) \
                * (1.0 if n.y < 0 else 0.4) * C.smoothstep(0.15, 0.55, abs(n.x))
            w *= 1.0 + fold + crease
            d *= 1.0 + fold + crease
        return Vector((n.x * w, n.y * d, n.z))
    torso = C.ellipsoid(p + '_torso', (tr[0], tr[1], tz), center=tc, subdiv=5, deform=torso_shape)
    C.assign(torso, M['top'])
    if top.get('stripe'):
        z0 = hip + (sh - hip) * top.get('stripe_at', 0.55)
        C.point_attr_from(torso, 'stripe', lambda co: 1.0 - abs(co.z - z0) / 0.035)
    if top.get('check'):
        C.point_attr_from(torso, 'check', lambda co: _check(co, 18.0))
    if top.get('placket'):
        C.point_attr_from(torso, 'placket', lambda co: (1.0 - abs(co.x) / 0.012)
                          if co.y < tc.y - tr[1] * 0.3 and co.z > hip + 0.1 else 0.0)
    C.add_outline(torso, 0.011)
    parts.setdefault('spine', []).append(torso)

    neck_r = spec.get('neck_r', 0.045)
    neck_bm, _ = C.tube_bm([(0, -0.01, sh - 0.06), (0, -0.01, L['neck_top'] + 0.04)],
                           lambda t: neck_r, segments=16, cap_rings=2)
    neck = C.bm_object(neck_bm, p + '_neck')
    C.assign(neck, M['skin_plain'])
    parts['spine'].append(neck)
    if detail and kind_top_has_collar(spec):      # ribbed collar round the neck hole
        rc = neck_r + 0.020
        zc = tc.z + tz * math.sqrt(max(0.0, 1.0 - (rc / (tr[0] * 1.10)) ** 2)) - 0.006
        ring = [Vector((rc * math.cos(a), -0.01 + rc * 0.92 * math.sin(a), zc + 0.004 * math.sin(a)))
                for a in (2 * math.pi * i / 40 for i in range(41))]
        cb, _ = C.tube_bm(ring, lambda t: 0.012, segments=10, cap_rings=1)
        collar = C.bm_object(cb, p + '_collar')
        C.assign(collar, M['collar'])
        C.add_outline(collar, 0.006)
        parts['spine'].append(collar)

    # bottom / skirt
    kind = bottom.get('type', 'shorts')
    if kind in ('shorts', 'pants'):
        pr = Vector((L['hip_w'] + 0.075, tr[1] * 0.95, 0.10))
        pc = Vector((0, 0, hip + 0.02))
        pel = C.ellipsoid(p + '_pelvis', pr, center=pc, subdiv=4)
        C.assign(pel, M['bottom'])
        C.add_outline(pel, 0.010)
        parts.setdefault('hips', []).append(pel)
        if detail:   # front pocket seams (J-curves) on the shorts
            sb = bmesh.new()
            for sx in (1, -1):
                pts = []
                for i in range(9):
                    u = i / 8
                    x = sx * pr.x * (0.42 + 0.40 * u ** 1.6)
                    z = pc.z + pr.z * (0.85 - 0.95 * u)
                    q = 1.0 - (x / pr.x) ** 2 - ((z - pc.z) / pr.z) ** 2
                    pts.append(Vector((x, -pr.y * math.sqrt(max(0.0, q)) - 0.003, z)))
                tb, _ = C.tube_bm(pts, lambda t: 0.0045, segments=6, cap_rings=1)
                merge(sb, tb)
            seams = C.bm_object(sb, p + '_pockets')
            C.assign(seams, M['seam'])
            parts['hips'].append(seams)
    else:
        z_top = hip + 0.10
        z_bot = {'frock': L['knee'] + 0.04, 'panjabi': L['knee'] + 0.02}.get(kind, L['ankle'] + 0.03)
        r_top = tr[0] * 0.95 + belly * 0.05
        flare = {'frock': 0.30, 'saree': 0.24, 'lungi': 0.22, 'panjabi': 0.24}.get(kind, 0.24)
        r_bot = max(r_top, flare * (spec['thigh'] + spec['shin']) / 0.48 * 0.75)
        sk_bm, sk_param = C.tube_bm([(0, 0, z_top), (0, 0, (z_top + z_bot) / 2), (0, 0, z_bot)],
                                    lambda t: r_top + (r_bot - r_top) * t ** 1.3, segments=32,
                                    cap_rings=2)
        C.transform_bm(sk_bm, lambda co: Vector((co.x, co.y * 0.82, co.z)))
        skirt = C.bm_object(sk_bm, p + '_skirt')
        C.assign(skirt, M['top'] if kind in ('frock', 'panjabi') else M['bottom'])
        if bottom.get('border') and kind not in ('frock', 'panjabi'):
            C.set_point_attr(skirt, 'border', [1.0 if t > 0.90 else 0.0 for t in sk_param])
        if bottom.get('check') and kind not in ('frock', 'panjabi'):
            C.point_attr_from(skirt, 'check', lambda co: _check(co, 14.0))
        if top.get('check') and kind in ('frock', 'panjabi'):
            C.point_attr_from(skirt, 'check', lambda co: _check(co, 18.0))
        C.add_outline(skirt, 0.011)
        parts.setdefault('hips', []).append(skirt)
        if kind == 'panjabi':   # pajama under the tunic: legs fully clothed
            bottom = dict(bottom, type='pants')

    # arms
    sleeve = top.get('sleeve', 'short')
    ar = spec.get('arm_r', 0.042)
    for side, sx in (('L', 1), ('R', -1)):
        shp = Vector((sx * L['sh_w'], 0, L['shoulder'] - 0.03))
        el = Vector((sx * (L['sh_w'] + 0.03), 0, L['elbow']))
        wr = Vector((sx * (L['sh_w'] + 0.045), -0.01, L['wrist']))
        ub, up = C.tube_bm([shp, (shp + el) / 2, el], lambda t: ar * (1.15 - 0.15 * t),
                           segments=16, cap_rings=3)
        upper = C.bm_object(ub, f'{p}_arm_{side}')
        C.assign(upper, M['arm'])
        _sleeve_attr(upper, up, {'short': 0.55, 'long': 1.1, 'none': -1}.get(sleeve, 0.55))
        if top.get('check'):
            C.point_attr_from(upper, 'check', lambda co: _check(co, 18.0))
        C.add_outline(upper, 0.009)
        parts.setdefault(f'arm_{side}', []).append(upper)
        if detail and sleeve == 'short':      # a real sleeve: wider shell + hem
            hem = shp + (el - shp) * 0.55
            sv, _ = C.tube_bm([shp + (shp - el) * 0.06, (shp + hem) / 2, hem],
                              lambda t: ar * (1.36 - 0.04 * t), segments=18, cap_rings=2)
            ax = (el - shp).normalized()
            K.clip_bm(sv, lambda co, h=hem, a=ax: (co - h).dot(a) <= 1e-4)   # open at the hem
            ring = [hem + Vector((math.cos(a), math.sin(a), 0)) * ar * 1.33
                    for a in (2 * math.pi * i / 30 for i in range(31))]
            rb, _ = C.tube_bm(ring, lambda t: 0.008, segments=8, cap_rings=1)
            merge(sv, rb)
            slv = C.bm_object(sv, f'{p}_sleeve_{side}')
            C.assign(slv, M['top'])
            if top.get('check'):
                C.point_attr_from(slv, 'check', lambda co: _check(co, 18.0))
            C.add_outline(slv, 0.008)
            parts[f'arm_{side}'].append(slv)
        lb, lp = C.tube_bm([el, (el + wr) / 2, wr], lambda t: ar * (0.98 - 0.12 * t),
                           segments=16, cap_rings=3)
        lower = C.bm_object(lb, f'{p}_forearm_{side}')
        C.assign(lower, M['arm'])
        _sleeve_attr(lower, lp, 0.92 if sleeve == 'long' else -1)
        C.add_outline(lower, 0.009)
        parts.setdefault(f'forearm_{side}', []).append(lower)
        hb = bmesh.new()
        hc = wr + Vector((0, -0.005, -0.045))
        if detail:      # palm + four fingers + thumb (palm faces the body)
            merge(hb, C.ellipsoid_bm((0.032, 0.026, 0.038), subdiv=3, center=hc + Vector((0, 0, 0.006))))
            for fy, fl in ((-0.019, 0.036), (-0.0065, 0.043), (0.0065, 0.041), (0.019, 0.033)):
                b0 = hc + Vector((0, fy, -0.024))
                tb, _ = C.tube_bm(C.smooth_path([b0, b0 + Vector((-sx * 0.003, 0, -fl * 0.55)),
                                                 b0 + Vector((-sx * 0.011, 0, -fl))], 8),
                                  lambda t: 0.0092 * (1 - 0.18 * t), segments=10, cap_rings=3)
                merge(hb, tb)
            t0 = hc + Vector((-sx * 0.012, -0.020, 0.006))
            tb, _ = C.tube_bm(C.smooth_path([t0, t0 + Vector((-sx * 0.010, -0.015, -0.012)),
                                             t0 + Vector((-sx * 0.014, -0.021, -0.027))], 8),
                              lambda t: 0.0105 * (1 - 0.15 * t), segments=10, cap_rings=3)
            merge(hb, tb)
        else:
            merge(hb, C.ellipsoid_bm((0.040, 0.030, 0.050), subdiv=3, center=hc))
            merge(hb, C.ellipsoid_bm((0.015, 0.015, 0.026), subdiv=2,
                                     center=hc + Vector((-sx * 0.0, -0.032, 0.012))))
        hand = C.bm_object(hb, f'{p}_hand_{side}')
        C.assign(hand, M['skin_plain'])
        C.add_outline(hand, 0.008)
        parts.setdefault(f'hand_{side}', []).append(hand)

    # legs + feet
    lr = spec.get('leg_r', 0.058)
    cloth_thigh = {'shorts': 0.45, 'pants': 1.1}.get(bottom.get('type'), -1)
    cloth_shin = 1.1 if bottom.get('type') == 'pants' else -1
    for side, sx in (('L', 1), ('R', -1)):
        hx = sx * L['hip_w']
        tb, tp = C.tube_bm([(hx, 0, L['hip']), (hx, 0, (L['hip'] + L['knee']) / 2), (hx, 0, L['knee'])],
                           lambda t: lr * (1.15 - 0.15 * t), segments=16, cap_rings=3)
        thigh = C.bm_object(tb, f'{p}_leg_{side}')
        C.assign(thigh, M['leg'])
        C.set_point_attr(thigh, 'cloth', [1.0 if t <= cloth_thigh else 0.0 for t in tp])
        C.add_outline(thigh, 0.009)
        parts.setdefault(f'leg_{side}', []).append(thigh)
        if detail and bottom.get('type') == 'shorts':   # shorts leg: flared shell + hem
            top_p = Vector((hx, 0, L['hip'] + 0.02))
            hem = Vector((hx, 0, L['hip'] - (L['hip'] - L['knee']) * 0.45))
            sv, _ = C.tube_bm([top_p, (top_p + hem) / 2, hem], lambda t: lr * (1.30 + 0.08 * t),
                              segments=18, cap_rings=2)
            K.clip_bm(sv, lambda co, h=hem: co.z >= h.z - 1e-4)              # open at the hem
            ring = [hem + Vector((math.cos(a), math.sin(a), 0)) * lr * 1.37
                    for a in (2 * math.pi * i / 30 for i in range(31))]
            rb, _ = C.tube_bm(ring, lambda t: 0.009, segments=8, cap_rings=1)
            merge(sv, rb)
            leg_sh = C.bm_object(sv, f'{p}_shortsleg_{side}')
            C.assign(leg_sh, M['bottom'])
            if bottom.get('check'):
                C.point_attr_from(leg_sh, 'check', lambda co: _check(co, 14.0))
            C.add_outline(leg_sh, 0.009)
            parts[f'leg_{side}'].append(leg_sh)
        sb, sp = C.tube_bm([(hx, 0, L['knee']), (hx, 0, (L['knee'] + L['ankle']) / 2),
                            (hx, 0, L['ankle'] + 0.01)], lambda t: lr * (0.95 - 0.12 * t),
                           segments=16, cap_rings=3)
        shin = C.bm_object(sb, f'{p}_shin_{side}')
        C.assign(shin, M['leg'])
        C.set_point_attr(shin, 'cloth', [1.0 if t <= cloth_shin else 0.0 for t in sp])
        C.add_outline(shin, 0.009)
        parts.setdefault(f'shin_{side}', []).append(shin)
        if detail and (spec.get('shoes') or {}).get('type') == 'sneaker':
            fb = C.ellipsoid_bm((0.054, 0.100, 0.047), subdiv=3, center=(hx, -0.045, 0.056))
            merge(fb, C.ellipsoid_bm((0.060, 0.113, 0.021), subdiv=3, center=(hx, -0.047, 0.021)), 1)
            merge(fb, C.ellipsoid_bm((0.049, 0.040, 0.032), subdiv=3, center=(hx, -0.113, 0.037)), 1)
            for ly in (-0.060, -0.083, -0.106):            # laces across the top
                zt = 0.056 + 0.047 * math.sqrt(max(0.0, 1 - ((ly + 0.045) / 0.100) ** 2)) - 0.002
                tb, _ = C.tube_bm([(hx - 0.022, ly, zt - 0.006), (hx, ly, zt + 0.001),
                                   (hx + 0.022, ly, zt - 0.006)], lambda t: 0.0045,
                                  segments=6, cap_rings=1)
                merge(fb, tb, 1)
            foot = C.bm_object(fb, f'{p}_foot_{side}')
            C.assign(foot, M['shoe'], M['sole'])
        else:
            fb = C.ellipsoid_bm((0.055, 0.105, 0.045), subdiv=3, center=(hx, -0.045, 0.045))
            foot = C.bm_object(fb, f'{p}_foot_{side}')
            C.assign(foot, M['shoe'])
            C.point_attr_from(foot, 'sole', lambda co: 1.0 if co.z < 0.022 else 0.0)
        C.add_outline(foot, 0.008)
        parts.setdefault(f'foot_{side}', []).append(foot)
    return parts


def kind_top_has_collar(spec):
    return spec['bottom'].get('type') not in ('panjabi',) and spec['top'].get('collar', True) is not False


def _check(co, k):
    a = math.sin(co.x * k * math.pi) > 0
    b = math.sin(co.z * k * math.pi) > 0
    return 1.0 if a != b else 0.0


def build_body_extras(spec, L, M):
    """Accessories attached to body bones: {bone: [objects]}."""
    p = spec['name']
    ex = spec.get('extras', ())
    out = {}
    sh = L['shoulder']
    if 'stick' in ex:
        wr = Vector((-(L['sh_w'] + 0.045), -0.06, L['wrist'] - 0.045))
        tb, _ = C.tube_bm([wr + Vector((0, 0, 0.12)), Vector((wr.x, wr.y, 0.0))],
                          lambda t: 0.016, segments=10, cap_rings=2)
        stick = C.bm_object(tb, p + '_stick')
        C.assign(stick, M['stick'])
        C.add_outline(stick, 0.007)
        out.setdefault('hand_R', []).append(stick)
    if 'teacup' in ex:
        hc = Vector((-(L['sh_w'] + 0.045), -0.075, L['wrist'] - 0.02))
        bm = bmesh.new()
        cb, _ = C.tube_bm([hc, hc + Vector((0, 0, 0.06))], lambda t: 0.032 + 0.006 * t,
                          segments=16, cap_rings=1)
        merge(bm, cb, 0)
        merge(bm, C.ellipsoid_bm((0.034, 0.034, 0.004), subdiv=2, center=hc + Vector((0, 0, 0.062))), 1)
        merge(bm, C.ellipsoid_bm((0.06, 0.06, 0.008), subdiv=2, center=hc + Vector((0, 0, -0.004))), 0)
        cup = C.bm_object(bm, p + '_teacup')
        C.assign(cup, M['cup'], M['tea'])
        C.add_outline(cup, 0.006)
        out.setdefault('hand_R', []).append(cup)
    if 'gamchha' in ex:
        z = sh + 0.02
        path = [(0.12, -0.13, L['hip'] + 0.15), (0.13, -0.11, z - 0.05), (0.10, 0.0, z + 0.05),
                (0.0, 0.08, z + 0.07), (-0.10, 0.0, z + 0.05), (-0.13, -0.11, z - 0.05),
                (-0.12, -0.13, L['hip'] + 0.20)]
        tb, _ = C.tube_bm(C.smooth_path(path, 40), lambda t: 0.032, segments=12, cap_rings=2)
        g = C.bm_object(tb, p + '_gamchha')
        C.assign(g, M['gamchha'])
        C.point_attr_from(g, 'check', lambda co: _check(co, 22.0))
        C.add_outline(g, 0.008)
        out.setdefault('spine', []).append(g)
    if 'saree_drape' in ex:
        z = sh
        path = [(-0.16, -0.12, L['hip'] + 0.08), (-0.05, -0.15, (L['hip'] + z) / 2),
                (0.10, -0.12, z - 0.02), (0.17, -0.02, z + 0.04), (0.17, 0.12, z - 0.05),
                (0.16, 0.16, L['hip'] + 0.05)]
        tb, tp = C.tube_bm(C.smooth_path(path, 40), lambda t: 0.065, segments=14, cap_rings=2)
        d = C.bm_object(tb, p + '_drape')
        C.assign(d, M['bottom'])
        C.set_point_attr(d, 'border', [1.0 if t > 0.88 else 0.0 for t in tp])
        C.add_outline(d, 0.008)
        out.setdefault('spine', []).append(d)
    return out


# --------------------------------------------------------------------------
# assembly
# --------------------------------------------------------------------------
def build_human(spec, location=(0, 0, 0)):
    M = build_materials(spec)
    for key, col in (('glasses', '#3a2a22'), ('beard', '#f4f1ea'), ('stick', '#7a4a24'),
                     ('cup', '#fbfbf7'), ('tea', '#9b5a2c'), ('gamchha', '#d8343a'),
                     ('cap', spec.get('cap_color', '#d6453d')), ('ribbon', spec.get('ribbon', '#e8384f'))):
        if key not in M:
            M[key] = C.toon_material(f"{spec['name']}_{key}", col,
                                     layers=[('check', '#ffffff', 0.5)] if key == 'gamchha' else ())
    L = layout(spec)
    hp = build_head_parts(spec, L, M)
    specs = bone_specs(spec, L, hp['centres'], hp['eye_r'])
    props = tuple(hp['exprs']) + ('blink',) + K.VISEMES + ('look_x', 'look_z')
    meta = {
        'cast_name': spec['name'], 'cast_kind': 'biped', 'gait': 'walk',
        'height': L['head_top'] + (0.06 if spec.get('hair_style') in ('curly', 'bun', 'cap') else 0.02),
        'hip_z': L['hip'], 'gait_T': spec.get('gait_T', 0.95), 'gait_A': spec.get('gait_A', 24.0),
        'mouth_rest': K.mouth_world_rest(hp['mouth_frame']),
        'head_top': [0.0, 0.0, L['head_top']], 'stoop': spec.get('stoop', 0.0),
    }
    rig = K.build_armature(spec['name'], specs, props, meta)
    for obj in [hp['head'], hp['feats'], hp['sclera'], hp['face'], hp['hair']] + hp['extras']:
        parent_to_bone(obj, rig, 'head')
    for side in 'LR':
        parent_to_bone(hp['irises'][side], rig, f'eye_{side}')
        parent_to_bone(hp['lids'][side], rig, f'lid_{side}')
    for group in (build_body_parts(spec, L, M), build_body_extras(spec, L, M)):
        for bone, objs in group.items():
            for o in objs:
                parent_to_bone(o, rig, bone)
    K.wire_drivers(rig, hp['face'], hp['exprs'])
    sh = C.add_contact_shadow(radius=0.42, opacity=0.36, scale=(1.0, 0.8),
                              name=spec['name'] + '_contact')
    parent_to_bone(sh, rig, 'root')
    rig.location = location
    bpy.context.view_layer.update()
    return rig


def parent_to_bone(obj, rig, bone):
    K.parent_to_bone(obj, rig, bone)

