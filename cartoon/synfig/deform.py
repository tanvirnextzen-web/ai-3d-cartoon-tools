"""Synfig skeleton_deformation + switch layer emitters.

XML formats verified by real renders with Synfig 1.5.3 CLI (2026-12-15,
.scratch/deform-test): a single striped limb PNG bent 0->75deg at the
elbow stays one seamless piece (no joint gap), and an animated switch
layer_name swaps child layers by their desc.

Verified rules (each found by a failed render first):
- bone pair list type is "pair_bone_object_bone_object"
  (not "bone_pair"/"bone_object_pair": "Bad type in <list>").
- inside <first>/<second> the bone is referenced as
  <bone type="bone_object" guid=".."/> (bone_valuenode ref fails:
  "Unable to connect value node").
- first = rest bone, second = posed bone; both need their own
  <bone> definitions in the canvas <bones> section.
- deformation applies to every layer below it in the same canvas,
  so put it inside the character's own group, never at scene level.
- pixels outside all bone capsules (width/tipwidth) are dropped:
  bone widths must cover the art.
- synfig CLI `--time 1` means frame 1; use `--time 1s`.
"""
from xml.sax.saxutils import escape


def wp_time(t):
    """Waypoint time string, floored to the millisecond. Synfig holds a
    constant waypoint's value only from its exact time on: frame 22 at
    24fps is 0.91667 s, and a rounded "0.917s" lands after it, so every
    on/off switch keyed on such a frame fired one frame late (blinks,
    face and limb swaps). Flooring keeps the key at or before its frame;
    for linear keys the shift is under 1 ms."""
    import math
    return f"{math.floor(t * 1000 + 1e-6) / 1000:.3f}s"

ROOT_GUID = "0" * 31 + "1"


def _angle(value):
    """Static degrees or [(t_seconds, deg), ...] waypoints."""
    if isinstance(value, (int, float)):
        return f'<angle value="{value:.3f}"/>'
    wps = "".join(
        f'<waypoint time="{wp_time(t)}" before="linear" after="linear">'
        f'<angle value="{a:.3f}"/></waypoint>' for t, a in value)
    return f'<animated type="angle">{wps}</animated>'


def bone(guid, name, parent_guid, origin, angle, length, width, tipwidth):
    """One <bone>. origin is in the parent's frame (units); a child at
    the parent's tip has origin (parent_length, 0)."""
    return (f'<bone type="bone_object" guid="{guid}">'
            f'<name><string>{escape(name)}</string></name>'
            f'<parent><bone_valuenode type="bone_object" '
            f'guid="{parent_guid}"/></parent>'
            f'<origin><vector><x>{origin[0]:.4f}</x><y>{origin[1]:.4f}</y>'
            f'</vector></origin>'
            f'<angle>{_angle(angle)}</angle>'
            f'<scalelx><real value="1"/></scalelx>'
            f'<width><real value="{width:.4f}"/></width>'
            f'<scalex><real value="1"/></scalex>'
            f'<tipwidth><real value="{tipwidth:.4f}"/></tipwidth>'
            f'<bone_depth><real value="0"/></bone_depth>'
            f'<length><real value="{length:.4f}"/></length></bone>')


def bones_section(bone_xml):
    """<bones> block for the root canvas (goes before the layers)."""
    return (f'<bones><bone_root type="bone_object" guid="{ROOT_GUID}"/>'
            + "".join(bone_xml) + "</bones>")


def skeleton_deformation_layer(pairs, point1, point2, xdiv=32, ydiv=48,
                               desc="deform"):
    """pairs = [(rest_guid, pose_guid), ...]; point1/point2 = mesh box
    corners (units) that must enclose the art being bent."""
    entries = "".join(
        f'<entry><composite type="pair_bone_object_bone_object">'
        f'<first><bone type="bone_object" guid="{a}"/></first>'
        f'<second><bone type="bone_object" guid="{b}"/></second>'
        f'</composite></entry>' for a, b in pairs)
    return (f'<layer type="skeleton_deformation" active="true" '
            f'version="0.1" desc="{escape(desc)}">'
            f'<param name="bones"><static_list '
            f'type="pair_bone_object_bone_object">{entries}</static_list>'
            f'</param>'
            f'<param name="point1"><vector><x>{point1[0]:.4f}</x>'
            f'<y>{point1[1]:.4f}</y></vector></param>'
            f'<param name="point2"><vector><x>{point2[0]:.4f}</x>'
            f'<y>{point2[1]:.4f}</y></vector></param>'
            f'<param name="x_subdivisions"><integer value="{xdiv}"/></param>'
            f'<param name="y_subdivisions"><integer value="{ydiv}"/></param>'
            f'</layer>')


def switch_layer(children_xml, keys, desc="switch"):
    """children_xml: layers whose desc are the switch names.
    keys: static name or [(t_seconds, name), ...] instant swaps."""
    if isinstance(keys, str):
        name = f"<string>{escape(keys)}</string>"
    else:
        name = '<animated type="string">' + "".join(
            f'<waypoint time="{wp_time(t)}" before="constant" '
            f'after="constant"><string>{escape(n)}</string></waypoint>'
            for t, n in keys) + "</animated>"
    return (f'<layer type="switch" active="true" version="0.0" '
            f'desc="{escape(desc)}">'
            f'<param name="canvas"><canvas>{"".join(children_xml)}'
            f'</canvas></param>'
            f'<param name="layer_name">{name}</param>'
            f'<param name="layer_depth"><integer value="-1"/></param>'
            f'</layer>')
