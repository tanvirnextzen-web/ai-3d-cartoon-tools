"""synfig/deform.py: skeleton_deformation + switch emitters.

Structure tests always run. Render tests need a Synfig CLI (SYNFIG_BIN
env, or synfig on PATH) and check real pixels: a straight bar bent 75deg
at the elbow puts art where the straight bar had none, and an animated
switch swaps by desc.
"""
import os
import shutil
import subprocess
import xml.dom.minidom
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from synfig import deform

SYNFIG = os.environ.get("SYNFIG_BIN") or shutil.which("synfig")
needs_synfig = pytest.mark.skipif(not SYNFIG, reason="no synfig CLI")

REST_UP, REST_LO = "A" + "0" * 30 + "1", "A" + "0" * 30 + "2"
POSE_UP, POSE_LO = "B" + "0" * 30 + "1", "B" + "0" * 30 + "2"


def _limb_scene(lower_angle):
    b = [deform.bone(REST_UP, "upR", deform.ROOT_GUID, (0, 4.8), -90, 4.8,
                     2.5, 2.5),
         deform.bone(REST_LO, "loR", REST_UP, (4.8, 0), 0, 4.6, 2.5, 2.5),
         deform.bone(POSE_UP, "upP", deform.ROOT_GUID, (0, 4.8), -90, 4.8,
                     2.5, 2.5),
         deform.bone(POSE_LO, "loP", POSE_UP, (4.8, 0), lower_angle, 4.6,
                     2.5, 2.5)]
    img = ('<layer type="import" active="true" version="0.2" desc="limb">'
           '<param name="tl"><vector><x>-1.6667</x><y>5</y></vector></param>'
           '<param name="br"><vector><x>1.6667</x><y>-5</y></vector></param>'
           '<param name="filename"><string>limb.png</string></param>'
           '</layer>')
    group_inner = img + deform.skeleton_deformation_layer(
        [(REST_UP, POSE_UP), (REST_LO, POSE_LO)], (-4, 6), (4, -6))
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<canvas version="1.2" width="480" height="720" '
            'xres="2834.65" yres="2834.65" view-box="-4 6 4 -6" fps="24" '
            'begin-time="0s" end-time="1s">'
            + deform.bones_section(b) + group_inner + "</canvas>\n")


def test_xml_well_formed_and_types():
    sif = _limb_scene([(0, 0), (1, 75)])
    xml.dom.minidom.parseString(sif)
    assert 'static_list type="pair_bone_object_bone_object"' in sif
    assert '<first><bone type="bone_object"' in sif
    assert '<animated type="angle">' in sif
    sw = deform.switch_layer(["<layer desc='a'/>"], [(0, "a"), (0.5, "b")])
    assert '<animated type="string">' in sw and 'name="layer_name"' in sw


def _render(tmp, sif_text, time):
    (tmp / "s.sif").write_text(sif_text, encoding="utf-8")
    out = tmp / "o.png"
    subprocess.run([SYNFIG, "s.sif", "-t", "png", "--time", time, "-o",
                    "o.png"], cwd=tmp, check=True, capture_output=True)
    return Image.open(out).convert("RGBA")


@needs_synfig
def test_render_elbow_bend_moves_lower_limb(tmp_path):
    im = Image.new("RGBA", (200, 600), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([40, 10, 160, 590], radius=50,
                                         fill=(240, 156, 62, 255))
    im.save(tmp_path / "limb.png")
    straight = _render(tmp_path, _limb_scene(0), "0s")
    bent = _render(tmp_path, _limb_scene(75), "0s")
    sb = straight.getchannel("A").point(lambda a: 255 if a > 128 else 0)
    bb = bent.getchannel("A").point(lambda a: 255 if a > 128 else 0)
    s_box, b_box = sb.getbbox(), bb.getbbox()
    # straight bar ~ 2 units (120px) wide; 75deg elbow swings the lower
    # limb sideways, so the art spreads much wider and ends higher
    assert s_box[2] - s_box[0] < 160
    assert b_box[2] - b_box[0] > s_box[2] - s_box[0] + 120
    assert b_box[3] < s_box[3] - 100
    # upper limb (rest == pose) stays in place, one piece, no gap
    assert abs(b_box[1] - s_box[1]) < 6
    col = [bb.getpixel((s_box[0] + 40, y)) for y in range(s_box[1] + 5, 330)]
    assert all(col)


@needs_synfig
def test_render_switch_swaps_by_desc(tmp_path):
    def circle(desc, rgb):
        r, g, b = rgb
        return (f'<layer type="circle" active="true" version="0.2" '
                f'desc="{desc}"><param name="color"><color><r>{r}</r>'
                f'<g>{g}</g><b>{b}</b><a>1</a></color></param>'
                f'<param name="radius"><real value="0.6"/></param></layer>')
    sif = ('<?xml version="1.0" encoding="UTF-8"?>\n<canvas version="1.2" '
           'width="200" height="200" xres="2834.65" yres="2834.65" '
           'view-box="-1 1 1 -1" fps="24" begin-time="0s" end-time="1s">'
           + deform.switch_layer([circle("happy", (0, 0.8, 0)),
                                  circle("angry", (0.9, 0, 0))],
                                 [(0, "happy"), (0.5, "angry")])
           + "</canvas>\n")
    assert _render(tmp_path, sif, "0.2s").getpixel((100, 100))[:3] == \
        (0, 204, 0)
    assert _render(tmp_path, sif, "0.8s").getpixel((100, 100))[:3] == \
        (230, 0, 0)


def test_waypoint_time_never_after_its_frame():
    # A constant key written as rounded "0.917s" sits after frame 22
    # (0.91667 s) and Synfig switched one frame late (blinks, swaps).
    from synfig.deform import wp_time
    for fps in (24, 25, 30):
        for n in range(0, 400):
            t = round(n / fps, 4)
            s = float(wp_time(t)[:-1])
            assert (n - 1) / fps < s <= n / fps + 1e-9, (fps, n, s)
