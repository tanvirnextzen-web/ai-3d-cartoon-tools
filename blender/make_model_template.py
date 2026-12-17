"""make_model_template.py: starting .blend for modelling a character by hand.

    blender -b --factory-startup --offline-mode --python-exit-code 1 \
        -P blender/make_model_template.py -- --who arif [--out assets3d/arif/arif_template.blend]
    ... --who all

The file contains:
  collection <id>             the joint markers J_* placed on the current (procedural)
                              model. Put your meshes in this collection and move the
                              markers onto your model's joints.
  collection REFERENCE_<id>   the procedural model, not rendered: proportions guide,
                              same scale and orientation as the locked model sheet
  text block MODEL-SPEC       the full rules (blender/MODEL-SPEC.md)

Save your finished model as assets3d/<id>/<id>.blend (NOT the template name), then
check it with validate_model.py. Light: no rendering.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

import cast  # noqa: E402
import common as C  # noqa: E402
from cast import imported  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def joints_from_rig(rig, kind):
    """Joint marker positions read off the procedural rig (rest pose)."""
    B = rig.data.bones
    m = rig.matrix_world
    head = lambda b: m @ B[b].head_local  # noqa: E731
    tail = lambda b: m @ B[b].tail_local  # noqa: E731
    J = {'neck': head('head'), 'head_top': tail('head')}
    J['mouth'] = m @ type(J['neck'])(rig['mouth_rest'])
    for s in 'LR':
        J[f'eye_{s}'] = head(f'eye_{s}')
    if kind == 'biped':
        J['hips'] = head('hips')
        for s in 'LR':
            J.update({f'shoulder_{s}': head(f'arm_{s}'), f'elbow_{s}': head(f'forearm_{s}'),
                      f'wrist_{s}': head(f'hand_{s}'), f'hand_tip_{s}': tail(f'hand_{s}'),
                      f'hip_{s}': head(f'leg_{s}'), f'knee_{s}': head(f'shin_{s}'),
                      f'ankle_{s}': head(f'foot_{s}'), f'toe_{s}': tail(f'foot_{s}')})
    else:
        J['body'] = head('body')
        for s in 'LR':
            if f'ear_{s}' in B:
                J[f'ear_{s}'], J[f'ear_tip_{s}'] = head(f'ear_{s}'), tail(f'ear_{s}')
        if 'tail_1' in B:
            J['tail_0'] = head('tail_1')
            for i in range(1, 5):
                J[f'tail_{i}'] = tail(f'tail_{i}')
        for leg in ('FL', 'FR', 'BL', 'BR'):
            J.update({f'leg_{leg}': head(f'leg_{leg}'), f'knee_{leg}': head(f'shin_{leg}'),
                      f'ankle_{leg}': tail(f'shin_{leg}')})
    return J


def make_template(who, out):
    cid = cast.canonical(who)
    kind = cast.KIND[cast.CAST[cid]['builder']]
    C.reset_scene()
    scene = bpy.context.scene
    rig = cast.build(cid, procedural=True)
    J = joints_from_rig(rig, kind)

    ref = bpy.data.collections.new(f'REFERENCE_{cid}')
    scene.collection.children.link(ref)
    for o in list(scene.collection.objects):
        scene.collection.objects.unlink(o)
        ref.objects.link(o)
        o.hide_render = True
        if o.type == 'MESH':
            o.hide_select = True          # guide only: can't be picked by accident
    ref.hide_render = True

    coll = bpy.data.collections.new(cid)
    scene.collection.children.link(coll)
    for name, p in sorted(J.items()):
        e = bpy.data.objects.new('J_' + name, None)
        e.empty_display_type = 'SPHERE'
        e.empty_display_size = 0.025
        e.location = p
        e.show_in_front = True
        coll.objects.link(e)

    spec_path = os.path.join(HERE, 'MODEL-SPEC.md')
    if os.path.exists(spec_path):
        txt = bpy.data.texts.new('MODEL-SPEC')
        txt.write(open(spec_path, encoding='utf-8').read())
    missing = [j for j in imported.required_joints(kind) if j not in J]
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out))
    print(f'[template] {cid} ({kind}): {len(J)} joint markers -> {out}'
          + (f'  MISSING {missing}' if missing else ''))


def main():
    a = C.script_args()
    who = a[a.index('--who') + 1] if '--who' in a else 'arif'
    names = cast.ORDER if who == 'all' else [who]
    for w in names:
        cid = cast.canonical(w)
        out = a[a.index('--out') + 1] if '--out' in a and len(names) == 1 else os.path.join(
            imported.assets_dir(), cid, f'{cid}_template.blend')
        make_template(cid, out)


if __name__ == '__main__':
    main()
