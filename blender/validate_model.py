"""validate_model.py: check a hand-made character model against blender/MODEL-SPEC.md.

    blender -b --factory-startup --offline-mode --python-exit-code 1 \
        -P blender/validate_model.py -- --who arif [--file path.blend] [--out renders/validate]
    ... --who all        every character that has a model file

Prints and writes <out>/<id>.md: FAIL items must be fixed, WARN items should be.
The exit code is 1 if anything FAILs. Then render the approval sheets with
cast_sheet.py (it uses the hand-made model automatically once the file exists).
Light: no rendering.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

import cast  # noqa: E402
import common as C  # noqa: E402
from cast import imported as I  # noqa: E402


def check_file(cid, kind, path):
    fails, warns, info = [], [], []
    C.reset_scene()
    try:
        coll = I.load_collection(cid, path)
    except Exception as e:  # noqa: BLE001 — report, don't crash
        return [f'cannot load: {e}'], warns, info
    objs = list(coll.all_objects)
    meshes = [o for o in objs if o.type == 'MESH']
    J = I.joints_of(objs)
    info.append(f'{len(meshes)} meshes, {sum(len(o.data.vertices) for o in meshes)} vertices, '
                f'{len(J)} joint markers')
    if not meshes:
        fails.append(f'no meshes in collection {cid!r}')
    miss = [j for j in I.required_joints(kind) if j not in J]
    if miss:
        fails.append('missing joint markers: ' + ', '.join('J_' + m for m in miss))
    miss_opt = [j for j in I.optional_joints(kind) if j not in J]
    if miss_opt:
        warns.append('optional markers missing (feature off): ' + ', '.join('J_' + m for m in miss_opt))

    keys = I.shape_key_names(meshes)
    need = list(I.REQUIRED_EXPR[kind]) + list(I.VISEMES)
    miss_k = [k for k in need if k not in keys]
    if 'blink' not in keys and not {'blink_L', 'blink_R'} <= keys and len(I.lid_objects(meshes)) < 2:
        miss_k.append('blink (shape key, or eyelid shells <id>_lid_L/R)')
    if miss_k:
        fails.append('missing face shape keys: ' + ', '.join(miss_k))
    extra = sorted(k for k in keys if k not in need + ['Basis', 'blink', 'blink_L', 'blink_R'])
    if extra:
        info.append('other shape keys (not driven): ' + ', '.join(extra))

    if meshes:
        z0, z1 = I.world_bounds(meshes)
        info.append(f'height {z1 - z0:.3f} m (lowest point z={z0:.3f})')
        if abs(z0) > 0.03:
            fails.append(f'feet must stand on z=0 (lowest point is z={z0:.3f})')
        if not 0.4 <= z1 - z0 <= 2.4:
            fails.append(f'height {z1 - z0:.2f} m is outside 0.4-2.4 m: model in metres, same size as the template')
    if 'eye_L' in J and 'eye_R' in J and 'neck' in J:
        if J['eye_L'].y >= J['neck'].y:
            fails.append('character must face -Y (front view = Blender front view, numpad 1)')
        if J['eye_L'].x <= J['eye_R'].x:
            fails.append("left/right swapped: the character's LEFT side (J_*_L) must be at +X")
    for o in meshes:
        if any(abs(s - 1.0) > 1e-4 for s in o.scale):
            warns.append(f'{o.name}: unapplied scale {tuple(round(s, 3) for s in o.scale)} (Ctrl+A > Scale)')
        b = o.get('bone')
        if b and not isinstance(b, str):
            fails.append(f"{o.name}: custom property 'bone' must be text")
    for img in bpy.data.images:
        if img.source == 'FILE' and not img.packed_file:
            warns.append(f'image {img.name} not packed (File > External Data > Pack Resources)')
    return fails, warns, info


def check_build(cid, kind, path):
    """Build the rig the way an episode does and look for skinning holes."""
    fails, warns, info = [], [], []
    C.reset_scene()
    spec = dict(cast.CAST[cid].get('spec') or {})
    try:
        rig = I.build_imported(cid, kind, spec, path=path)
    except Exception as e:  # noqa: BLE001
        return [f'rig build failed: {e}'], warns, info
    info.append(f"rig: {len(rig.data.bones)} bones, props: {', '.join(k for k in rig.keys() if not k.startswith('_'))[:200]}")
    for o in rig.children_recursive:
        if o.type != 'MESH':
            continue
        n = I.zero_weight_vertices(o)
        if n:
            share = n / max(1, len(o.data.vertices))
            (fails if share > 0.005 else warns).append(
                f'{o.name}: {n} vertices ({share:.1%}) not moved by any bone (weight paint them)')
    return fails, warns, info


def validate(cid, path, out_dir):
    kind = cast.KIND[cast.CAST[cid]['builder']]
    lines = [f'# Model check: {cid} ({kind})', '', f'- file: {path}']
    if not os.path.isfile(path):
        lines.append('- **FAIL** file not found')
        fails = ['file not found']
    else:
        f1, w1, i1 = check_file(cid, kind, path)
        f2, w2, i2 = check_build(cid, kind, path) if not f1 else ([], [], [])
        fails, warns, info = f1 + f2, w1 + w2, i1 + i2
        lines += [f'- {x}' for x in info]
        lines += [f'- **FAIL** {x}' for x in fails] + [f'- WARN {x}' for x in warns]
        lines.append('')
        lines.append('**RESULT: ' + ('FAIL' if fails else 'PASS') + '**'
                     + ('' if fails else ': next, render cast_sheet.py and send the sheets to Tanvir'))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, f'{cid}.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    return not fails


def main():
    a = C.script_args()
    who = a[a.index('--who') + 1] if '--who' in a else 'arif'
    out = a[a.index('--out') + 1] if '--out' in a else 'renders/validate'
    names = [n for n in cast.ORDER if I.available(n)] if who == 'all' else [cast.canonical(who)]
    if not names:
        print(f'[validate] no model files under {I.assets_dir()}')
        sys.exit(1)
    ok = True
    for cid in names:
        path = a[a.index('--file') + 1] if '--file' in a and len(names) == 1 else I.asset_path(cid)
        if os.path.abspath(path) != os.path.abspath(I.asset_path(cid)):
            print(f'[validate] note: episodes only use {I.asset_path(cid)}; '
                  f'save the model there when it passes')
        ok = validate(cid, path, out) and ok
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
