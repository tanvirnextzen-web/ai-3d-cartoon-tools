"""cast_sheet.py — approval stills for any cast member (plan 2.1 approval loop).

Renders front / side / back / three-quarter + expression and mouth close-ups,
then labelled sheets (Bangla + English) for Tanvir:
  <out>/<who>/turnaround.png, expressions.png, mouths.png, render_times.txt

    blender -b --factory-startup --offline-mode --python-exit-code 1 \
        -P blender/cast_sheet.py -- --who arif --out renders/cast
    ... --who all        every character, one after another (fresh scene each)

Run on the Home PC / InstaBox, not the coding laptop.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import cast  # noqa: E402
import common as C  # noqa: E402
import rigkit as K  # noqa: E402
import sheets  # noqa: E402

EXPR_LABELS = [('neutral', 'স্বাভাবিক', 'neutral'), ('happy', 'খুশি', 'happy'),
               ('sad', 'দুঃখ', 'sad'), ('scared', 'ভয়', 'scared'),
               ('surprised', 'অবাক', 'surprised'), ('angry', 'রাগ', 'angry'),
               ('blink', 'চোখ বন্ধ', 'blink'), ('look_left', 'বামে তাকানো', 'look left')]
MOUTH_DESC = ('M B P', 'slight', 'EH', 'AA', 'O', 'OO', 'F V', 'L')


def set_props(rig, **props):
    for k in list(rig.keys()):
        if k in ('blink', 'look_x', 'look_z') or k in K.VISEMES or k in K.HUMAN_EXPR:
            rig[k] = 0.0
    for k, v in props.items():
        if k in rig.keys():
            rig[k] = float(v)
    rig.update_tag()
    bpy.context.view_layer.update()


def render_cast_member(who, out_root):
    who = cast.canonical(who)
    out = os.path.join(os.path.abspath(out_root), who)
    os.makedirs(out, exist_ok=True)
    C.reset_scene()
    C.setup_render(1080, 1080, samples=24)
    C.setup_world()
    C.add_lights()
    C.add_ground()
    rig = cast.build(who)
    h = float(rig['height'])
    cam = C.add_camera()
    times = []
    d = 2.1 * h          # closer than before: the character fills ~70% of the frame
    mid = (0, 0.1, 0.50 * h)
    views = {'front': (0, -d, 0.62 * h), 'side': (d, 0.1, 0.62 * h),
             'back': (0, d, 0.65 * h), 'three_quarter': (0.68 * d, -0.76 * d, 0.80 * h)}
    for v, loc in views.items():
        cam.location = loc
        C.aim(cam, mid)
        times.append(f'{v}: {C.render_still(os.path.join(out, f"{v}.png")):.1f}s')

    # close-ups around the face
    sc = bpy.context.scene
    sc.render.resolution_x = sc.render.resolution_y = 560
    head_top = Vector(rig['head_top'])
    mouth = Vector(rig['mouth_rest'])
    face_c = (head_top + mouth) / 2
    span = max(0.35, (head_top - mouth).length * 2.4)
    cam.data.lens = 62
    cam.location = face_c + Vector((0, -span * 3.2, span * 0.25))
    C.aim(cam, face_c)
    shots = [('neutral', {}), ('happy', {'happy': 1}), ('sad', {'sad': 1}),
             ('scared', {'scared': 1}), ('surprised', {'surprised': 1}), ('angry', {'angry': 1}),
             ('blink', {'blink': 1}), ('look_left', {'look_x': -1})]
    shots += [(v, {v: 1}) for v in K.VISEMES]
    for name, props in shots:
        set_props(rig, **props)
        times.append(f'face {name}: {C.render_still(os.path.join(out, f"face_{name}.png")):.1f}s')
    set_props(rig)

    label = cast.CAST[who]['label_bn']
    P = lambda n: os.path.join(out, n)  # noqa: E731
    sheets.make_sheet([(P(f'{v}.png'), bn, en) for v, bn, en in (
        ('front', 'সামনে', 'front'), ('side', 'পাশ', 'side'), ('back', 'পেছন', 'back'),
        ('three_quarter', 'তিন-চতুর্থাংশ', '3/4'))], P('turnaround.png'), cols=4, cell=640,
        title=f'{label} — 3D মডেল (খসড়া, অনুমোদনের জন্য)')
    sheets.make_sheet([(P(f'face_{n}.png'), bn, en) for n, bn, en in EXPR_LABELS],
                      P('expressions.png'), cols=4, cell=420, title=f'{label} — এক্সপ্রেশন')
    sheets.make_sheet([(P(f'face_{v}.png'), f'মুখ {v[-1]}', d_) for v, d_ in zip(K.VISEMES, MOUTH_DESC)],
                      P('mouths.png'), cols=4, cell=420, title=f'{label} — লিপ-সিঙ্ক মুখ')
    with open(P('render_times.txt'), 'w', encoding='utf-8') as fh:
        fh.write(f'gpu: {C.gpu_name()}\nstatus: {cast.STATUS[who]}\n' + '\n'.join(times) + '\n')
    print(f'[cast_sheet] {who}: ' + '; '.join(times[:4]))


def main():
    a = C.script_args()
    who = a[a.index('--who') + 1] if '--who' in a else 'arif'
    out = a[a.index('--out') + 1] if '--out' in a else 'renders/cast'
    for w in (cast.ORDER if who == 'all' else [who]):
        render_cast_member(w, out)


if __name__ == '__main__':
    main()
