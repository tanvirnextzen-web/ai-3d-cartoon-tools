"""critter.py — spec-driven procedural cartoon quadruped (Bhulu the dog, Mini the rabbit).

Same bone names and control props as Puchu (puchu_model.py), so animate.py's
quadruped gaits and gestures work for every animal:
  root, body, head, ear_L/R, eye_L/R, lid_L/R, tail_1..4,
  leg_FL/FR/BL/BR + shin_FL/FR/BL/BR. Faces -Y, stands on z=0.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import common as C
import rigkit as K
from rigkit import merge


def build_materials(spec):
    p, pal = spec['name'], spec['pal']
    M = {}
    layers = [('white', pal['belly'], 0.5)]
    if pal.get('patch'):
        layers.append(('patch', pal['patch'], 0.5))
    M['fur'] = C.toon_material(p + '_fur', pal['fur'], layers=layers,
                               shade_tint=pal.get('shade', (0.80, 0.62, 0.58)))
    M['fur_plain'] = C.toon_material(p + '_fur_plain', pal['fur'],
                                     shade_tint=pal.get('shade', (0.80, 0.62, 0.58)))
    M['skin'] = M['fur_plain']
    M['belly'] = C.toon_material(p + '_belly', pal['belly'], shade_tint=(0.86, 0.80, 0.80))
    M['ear'] = C.toon_material(p + '_ear', pal.get('ear', pal['fur']))
    M['ear_in'] = C.toon_material(p + '_ear_in', pal.get('ear_in', pal['fur']))
    M['eye'] = C.toon_material(p + '_eye', '#ffffff', shade_tint=(0.86, 0.88, 0.92), highlight=0.0)
    M['iris'] = C.gradient_material(p + '_iris', pal['iris_in'], pal['iris_out'], 'rad')
    M['pupil'] = C.toon_material(p + '_pupil', '#141414', flat=True)
    M['shine'] = C.toon_material(p + '_shine', '#ffffff', flat=True)
    M['nose'] = C.toon_material(p + '_nose', pal['nose'], highlight=0.35)
    M['brow'] = C.toon_material(p + '_brow', pal.get('brow', '#5a3418'), flat=True)
    M['mouth'] = C.toon_material(p + '_mouth', '#5c1a28', flat=True)
    M['tongue'] = C.toon_material(p + '_tongue', '#ff7f9b')
    M['teeth'] = C.toon_material(p + '_teeth', '#ffffff', shade_tint=(0.9, 0.9, 0.92))
    M['collar'] = C.toon_material(p + '_collar', pal.get('collar', '#d62828'))
    M['tag'] = C.toon_material(p + '_tag', '#f2c230', highlight=0.4)
    M['pad'] = C.toon_material(p + '_pad', pal.get('pad', '#5a3a2a'))
    return M


def bone_specs(spec, eye_centres, eye_r):
    s = [('root', (0, 0, 0), (0, 0, 0.3), None),
         ('body', tuple(spec['body_c']), tuple(Vector(spec['body_c']) + Vector((0, 0, 0.22))), 'root'),
         ('head', tuple(spec['neck']), tuple(Vector(spec['head_c']) + Vector((0, 0, spec['head_r'][2]))),
          'body')]
    for side, sx in (('L', 1), ('R', -1)):
        h, t = spec['ear_bone']
        s.append((f'ear_{side}', (sx * h[0], h[1], h[2]), (sx * t[0], t[1], t[2]), 'head'))
    s += K.eye_bone_specs(eye_centres, eye_r * 1.2)
    pts = C.smooth_path(spec['tail'], samples=97)
    tp = [pts[round(i * 96 / 4)] for i in range(5)]
    parent = 'body'
    for i in range(4):
        s.append((f'tail_{i + 1}', tuple(tp[i]), tuple(tp[i + 1]), parent))
        parent = f'tail_{i + 1}'
    for leg, (x, y, sz, _ru, _rl) in spec['legs'].items():
        s.append((f'leg_{leg}', (x, y, sz), (x, y, spec['knee']), 'body'))
        s.append((f'shin_{leg}', (x, y, spec['knee']), (x, y, spec['ankle']), f'leg_{leg}'))
    return s


def build_critter(spec, location=(0, 0, 0)):
    p, pal = spec['name'], spec['pal']
    M = build_materials(spec)
    head = K.Ellip(spec['head_c'], spec['head_r'])
    body = K.Ellip(spec['body_c'], spec['body_r'])
    objs = {}   # bone -> [objects]

    def put(bone, o):
        objs.setdefault(bone, []).append(o)

    # head + markings
    ho = C.ellipsoid(p + '_head', head.r, center=head.c, subdiv=5)
    C.assign(ho, M['fur'])
    C.point_attr_from(ho, 'white', lambda co: C.smoothstep(-0.55, -0.85, head.norm(co).z)
                      * C.smoothstep(0.2, -0.3, head.norm(co).y))
    if pal.get('patch'):
        C.point_attr_from(ho, 'patch', lambda co: 1.0 if (head.norm(co) - Vector((0.45, -0.55, 0.35))).length < 0.35 else 0.0)
    C.add_outline(ho, 0.012)
    put('head', ho)

    # muzzle
    bm = bmesh.new()
    if spec['muzzle'] == 'snout':
        sc, sr = Vector(spec['snout_c']), spec['snout_r']
        merge(bm, C.ellipsoid_bm(sr, subdiv=4, center=sc), 0)
        tip = sc + Vector((0, -sr[1] * 0.92, sr[2] * 0.45))
        merge(bm, C.ellipsoid_bm((0.052, 0.035, 0.036), subdiv=3, center=tip,
                                 deform=lambda n: Vector((n.x * (0.7 + 0.3 * (n.z + 1) / 2), n.y, n.z))), 1)
        mouth_frame = Matrix.Translation(sc + Vector((0, -sr[1] * 0.70, -sr[2] * 0.55))) @ \
            Matrix.Rotation(math.radians(-25), 4, 'X')
    else:   # 'lobes' (rabbit) — like Puchu's muzzle, plus buck teeth
        for sx in (1, -1):
            f = head.frame(sx * spec['lobe_x'], spec['lobe_z'], out=0.022)
            merge(bm, C.ellipsoid_bm(spec['lobe_r'], subdiv=4), 0, f)
        nf = head.frame(0.0, spec['lobe_z'] + spec['lobe_r'][2] * 0.85, out=0.045)
        merge(bm, C.ellipsoid_bm((0.032, 0.022, 0.022), subdiv=3,
                                 deform=lambda n: Vector((n.x * (0.55 + 0.45 * (n.z + 1) / 2), n.y, n.z))),
              1, nf)
        tf = head.frame(0.0, spec['lobe_z'] - spec['lobe_r'][2] * 0.95, out=0.020)
        for sx in (1, -1):
            merge(bm, C.ellipsoid_bm((0.016, 0.008, 0.024), subdiv=2, center=(sx * 0.017, 0, 0)), 2, tf)
        mouth_frame = head.frame(0.0, spec['lobe_z'] - spec['lobe_r'][2] * 0.4, out=0.004)
    muz = C.bm_object(bm, p + '_muzzle')
    C.assign(muz, M['belly'] if spec['muzzle'] == 'lobes' else M['belly'], M['nose'], M['teeth'])
    C.add_outline(muz, 0.009)
    put('head', muz)

    # eyes, face
    eye_r = spec['eye_r']
    sclera, irises, lids, centres = K.build_eyes(p, head, spec['eye_x'], spec['eye_z'], eye_r, M,
                                                 inset=spec.get('eye_inset', 0.3),
                                                 iris_frac=spec.get('iris_frac', 0.64),
                                                 lid_mat=M['fur_plain'])
    put('head', sclera)
    bhw = eye_r * 0.65
    brow_frames = [(head.frame(sx * (spec['eye_x'] + 0.005), spec['eye_z'] + eye_r * 1.45, out=0.004), sx)
                   for sx in (1, -1)]
    exprs = K.ANIMAL_EXPR
    face = K.build_face(p, brow_frames, bhw, eye_r * 0.16, mouth_frame, M, exprs,
                        mouth_scale=spec.get('mouth_scale', 1.0), curv=spec.get('mouth_curv', 1.5))
    put('head', face)

    # ears
    for side, sx in (('L', 1), ('R', -1)):
        ebm = bmesh.new()
        if spec['ears'] == 'floppy':
            outer = C.ellipsoid_bm(spec['ear_r'], subdiv=3, center=(0, 0, -spec['ear_r'][2] * 0.85))
            merge(ebm, outer, 0)
            m = (Matrix.Translation((sx * spec['ear_bone'][0][0], spec['ear_bone'][0][1],
                                     spec['ear_bone'][0][2]))
                 @ Matrix.Rotation(math.radians(sx * 18), 4, 'Y'))
        else:  # long upright (rabbit)
            ln, rw = spec['ear_len'], spec['ear_w']
            o, _ = C.tube_bm([(0, 0, 0), (0, 0, ln * 0.5), (0, 0, ln)],
                             lambda t: rw * math.sin(math.pi * min(0.98, 0.15 + 0.85 * t)) + 0.01,
                             segments=20, cap_rings=4)
            C.transform_bm(o, lambda co: Vector((co.x, co.y * 0.45, co.z)))
            merge(ebm, o, 0)
            i, _ = C.tube_bm([(0, 0, ln * 0.08), (0, 0, ln * 0.5), (0, 0, ln * 0.92)],
                             lambda t: rw * 0.62 * math.sin(math.pi * min(0.98, 0.15 + 0.85 * t)) + 0.006,
                             segments=16, cap_rings=3)
            C.transform_bm(i, lambda co: Vector((co.x, co.y * 0.3 - rw * 0.30, co.z)))
            merge(ebm, i, 1)
            h = spec['ear_bone'][0]
            m = (Matrix.Translation((sx * h[0], h[1], h[2]))
                 @ Matrix.Rotation(math.radians(sx * 10), 4, 'Y'))
        C.transform_bm(ebm, lambda co: m @ co)
        ear = C.bm_object(ebm, f'{p}_ear_{side}')
        C.assign(ear, M['ear'], M['ear_in'])
        C.add_outline(ear, 0.009)
        put(f'ear_{side}', ear)

    # body
    bo = C.ellipsoid(p + '_body', body.r, center=body.c, subdiv=5)
    C.assign(bo, M['fur'])
    C.point_attr_from(bo, 'white', lambda co: max(
        C.smoothstep(-0.30, -0.55, body.norm(co).z),
        C.smoothstep(-0.55, -0.85, body.norm(co).y) * C.smoothstep(0.45, 0.15, body.norm(co).z)))
    if pal.get('patch'):
        C.point_attr_from(bo, 'patch', lambda co: 1.0 if (body.norm(co) - Vector((0.5, 0.25, 0.6))).length < 0.4 else 0.0)
    C.add_outline(bo, 0.012)
    put('body', bo)
    if spec.get('collar'):
        nc = Vector(spec['neck']) + Vector((0, -0.04, 0.10))
        ring = [nc + Vector((math.cos(a) * spec['collar_r'], math.sin(a) * spec['collar_r'] * 0.9, 0))
                for a in [2 * math.pi * i / 32 for i in range(33)]]
        cb, _ = C.tube_bm(ring, lambda t: 0.022, segments=10, cap_rings=1)
        cbm = bmesh.new()
        merge(cbm, cb, 0)
        merge(cbm, C.ellipsoid_bm((0.028, 0.012, 0.032), subdiv=2,
                                  center=nc + Vector((0, -spec['collar_r'] * 0.92, -0.035))), 1)
        col = C.bm_object(cbm, p + '_collar')
        C.assign(col, M['collar'], M['tag'])
        C.add_outline(col, 0.007)
        put('head', col)

    # legs
    for leg, (x, y, sz, r_up, r_lo) in spec['legs'].items():
        ub, _ = C.tube_bm([(x, y, sz), (x, y, (sz + spec['knee']) / 2), (x, y, spec['knee'])],
                          lambda t, r=r_up: r * (1.1 - 0.2 * t), segments=18, cap_rings=4)
        upper = C.bm_object(ub, f'{p}_leg_{leg}')
        C.assign(upper, M['fur_plain'])
        C.add_outline(upper, 0.010)
        put(f'leg_{leg}', upper)
        lbm = bmesh.new()
        lb, _ = C.tube_bm([(x, y, spec['knee']), (x, y, spec['ankle'] + 0.02)],
                          lambda t, r=r_lo: r, segments=18, cap_rings=4)
        merge(lbm, lb, 0)
        pr = spec['paw_r'] if leg[0] == 'F' else spec.get('hind_paw_r', spec['paw_r'])
        merge(lbm, C.ellipsoid_bm(pr, subdiv=3, center=(x, y - pr[1] * 0.3, pr[2])), 1)
        lower = C.bm_object(lbm, f'{p}_shin_{leg}')
        C.assign(lower, M['fur_plain'], M['belly'] if spec.get('white_paws') else M['fur_plain'])
        C.add_outline(lower, 0.009)
        put(f'shin_{leg}', lower)

    # tail
    rig_props = tuple(exprs) + ('blink',) + K.VISEMES + ('look_x', 'look_z')
    meta = {'cast_name': p, 'cast_kind': 'quadruped', 'gait': spec.get('gait', 'walk'),
            'height': spec['height'], 'hip_z': spec['legs']['FL'][2],
            'gait_T': spec.get('gait_T', 0.65), 'gait_A': spec.get('gait_A', 22.0),
            'mouth_rest': K.mouth_world_rest(mouth_frame),
            'head_top': [0.0, head.c.y, head.c.z + head.r.z]}
    rig = K.build_armature(p, bone_specs(spec, centres, eye_r), rig_props, meta)
    if spec['tail_type'] == 'puff':
        tbm = C.ellipsoid_bm((spec['tail_r'],) * 3, subdiv=3, center=spec['tail'][-1])
        tail = C.bm_object(tbm, p + '_tail')
        C.assign(tail, M['belly'])
        C.add_outline(tail, 0.010)
        K.parent_to_bone(tail, rig, 'tail_4')
    else:
        pts = C.smooth_path(spec['tail'], samples=36)
        tr = spec['tail_r']
        tbm, param = C.tube_bm(pts, lambda t: tr * (1.0 - 0.45 * t) + 0.012, segments=18, cap_rings=5)
        tail = C.bm_object(tbm, p + '_tail')
        C.assign(tail, M['fur'])
        C.set_point_attr(tail, 'white', [C.smoothstep(0.84, 0.88, t) if spec.get('tail_tip') else 0.0
                                         for t in param])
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
        C.add_outline(tail, 0.010)

    for bone, ol in objs.items():
        for o in ol:
            K.parent_to_bone(o, rig, bone)
    for side in 'LR':
        K.parent_to_bone(irises[side], rig, f'eye_{side}')
        K.parent_to_bone(lids[side], rig, f'lid_{side}')
    K.wire_drivers(rig, face, exprs)
    pb = rig.pose.bones
    for side, sx in (('L', 1), ('R', -1)):
        K.add_driver(pb[f'ear_{side}'], 'rotation_euler', 0,
                     '-0.40*scared - 0.15*sad + 0.12*surprised', rig, ['scared', 'sad', 'surprised'])
        K.add_driver(pb[f'ear_{side}'], 'rotation_euler', 2,
                     f'{-sx}*(0.45*sad + 0.20*scared - 0.10*happy)', rig, ['sad', 'scared', 'happy'])
    sh = C.add_contact_shadow(radius=spec.get('shadow_r', 0.55), opacity=0.38, scale=(0.75, 1.15),
                              name=p + '_contact')
    sh.location = (0, Vector(spec['body_c']).y, 0.002)
    K.parent_to_bone(sh, rig, 'root')
    rig.location = location
    bpy.context.view_layer.update()
    return rig
