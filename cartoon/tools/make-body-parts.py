#!/usr/bin/env python3
"""Split locked Arif/Puchu front art into body-part layers for FK rigging.

Joint overlap caps (JOINT_CAPS) are painted on parent layers at child
pivots so big-angle bends do not tear transparent holes; polygons are
kept tight to each limb so neighbouring art (shirt/chest/eye strips)
does not rotate along as a flap.

Each part is a full-canvas transparent PNG masked by a polygon (fractions
of the trimmed sprite). Polygons deliberately OVERLAP 15-20%+ at joints (caps, Gemini-validated):
the parent layer keeps the pixels under the child, so rotating a limb
does not immediately tear a transparent hole. It cannot invent occluded
art (e.g. skin behind a rotated forearm) — large bends still show gaps;
see assets-library/parts/README.md.

Outputs:
  assets-library/parts/<char>/<part>.png           (from characters/)
  assets-library/parts/<char>-mouthless/<part>.png (from mouthless/)
  assets-library/parts/contact-sheet.png + neutral-check.png
  characters/anchors.json  -> adds "bodyParts" (pivots/parents/z/polygon)
  engine/src/bodyParts.ts  -> generated rig data for BodyPartRig.tsx
Locked source art is never modified. Offline, PIL only.
"""
import json
import os
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")
from PIL import Image, ImageDraw  # noqa: E402

CARTOON = Path(__file__).resolve().parent.parent
ASSETS = CARTOON / "assets-library"


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def mirror(poly):
    return [(round(1 - x, 4), y) for x, y in reversed(poly)]


# part: (polygon, pivot, parent, z)  — pivots/parents form the FK tree.
ARIF = {
    "torso":      ([(.24,.345),(.76,.345),(.835,.50),(.82,.665),(.18,.665),(.165,.50)], (.50, .63), None, 3),
    "head":       (rect(.01, 0, .99, .435), (.50, .365), "torso", 6),
    "upperArmL":  (rect(.04, .36, .25, .575), (.24, .46), "torso", 4),
    "lowerArmL":  (rect(.02, .50, .165, .705), (.115, .575), "upperArmL", 4),
    "handL":      (rect(.01, .63, .16, .80), (.10, .695), "lowerArmL", 5),
    "upperLegL":  (rect(.19, .595, .505, .835), (.35, .65), "torso", 1),
    "lowerLegL":  (rect(.23, .74, .47, .945), (.355, .825), "upperLegL", 1),
    "footL":      (rect(.14, .86, .42, 1.0), (.35, .935), "lowerLegL", 2),
}
for name in ["upperArm", "lowerArm", "hand", "upperLeg", "lowerLeg", "foot"]:
    poly, piv, parent, z = ARIF[name + "L"]
    ARIF[name + "R"] = (mirror(poly), (round(1 - piv[0], 4), piv[1]),
                        parent[:-1] + "R" if parent.endswith("L") else parent, z)

PUCHU = {
    "body":         (rect(.17, .49, .83, .975), (.50, .92), None, 3),
    "tail":         (rect(.74, .40, 1.0, .90), (.75, .88), "body", 1),
    "head":         ([(.01, .32), (.08, .15), (.36, .095), (.64, .095),
                      (.92, .15), (.99, .32), (.99, .615), (.01, .615)],
                     (.50, .52), "body", 6),
    "earL":         ([(.04, .265), (.035, .06), (.13, 0), (.30, .03),
                      (.38, .10), (.34, .265)], (.22, .21), "head", 7),
    "frontUpperL":  (rect(.23, .52, .40, .825), (.35, .62), "body", 4),
    "frontLowerL":  (rect(.24, .71, .40, .945), (.35, .81), "frontUpperL", 4),
    "pawL":         (rect(.21, .84, .42, 1.0), (.35, .93), "frontLowerL", 5),
    "hindLegL":     (rect(.04, .55, .235, .95), (.20, .70), "body", 2),
    "hindPawL":     (rect(.03, .83, .27, 1.0), (.18, .935), "hindLegL", 2),
}
for name in ["ear", "frontUpper", "frontLower", "paw", "hindLeg", "hindPaw"]:
    poly, piv, parent, z = PUCHU[name + "L"]
    PUCHU[name + "R"] = (mirror(poly), (round(1 - piv[0], 4), piv[1]),
                         parent[:-1] + "R" if parent.endswith("L") else parent, z)

RIGS = {"arif": ARIF, "puchu": PUCHU}


def clean(part, piv):
    """Drop stray slivers: keep components >=2% of largest (kata-kata fix)."""
    import numpy as np
    a=np.array(part); alpha=a[:,:,3]>10; h,w=alpha.shape
    seen=np.zeros_like(alpha); comps=[]
    for y,x in zip(*np.where(alpha)):
        if seen[y,x]: continue
        stack=[(y,x)]; seen[y,x]=True; pts=[]
        while stack:
            cy,cx=stack.pop(); pts.append((cy,cx))
            for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
                ny,nx=cy+dy,cx+dx
                if 0<=ny<h and 0<=nx<w and alpha[ny,nx] and not seen[ny,nx]:
                    seen[ny,nx]=True; stack.append((ny,nx))
        comps.append(pts)
    if not comps: return part
    big=max(len(c) for c in comps); keep=np.zeros_like(alpha)
    for c in comps:
        if len(c)>=0.002*big:
            for y,x in c: keep[y,x]=True
    a[~keep]=0; return Image.fromarray(a)


# Joint overlap caps: for every non-root part, a filled disc is painted
# on its PARENT layer (under the parent art, so neutral pose is almost
# unchanged) centred exactly on the child's pivot, radius ~ the child's
# proximal half-width, in the child's proximal colour (sleeve/skin/
# shorts/fur/cream). A disc is rotation-invariant: when the child swings
# to a big angle the cap stays behind the joint and fills the wedge that
# would otherwise tear open to transparent background. Child-side discs
# were rejected: same coverage, but they sit above the parent in z and
# read as blobs in neutral pose.
# child base name -> (rx, ry as fractions of sprite width, RGBA, side)
# side "parent": painted on parent layer under parent art.
# side "child": painted on the child's own layer under its art — used
# where child z < parent z (hip, tail) so parent art occludes the cap
# top in neutral pose instead of it peeking over the shirt/body.
JOINT_CAPS = {
    "arif": {
        "head":     (.040, .034, (225, 163, 114, 255), "parent"),  # neck
        "upperArm": (.050, .030, (244, 124, 95, 255), "parent"),   # sleeve
        "lowerArm": (.034, .028, (238, 169, 116, 255), "parent"),  # elbow
        "hand":     (.034, .028, (238, 169, 116, 255), "parent"),  # wrist
        "upperLeg": (.060, .048, (52, 76, 105, 255), "child"),     # hip
        "lowerLeg": (.042, .034, (238, 169, 116, 255), "parent"),  # knee
        "foot":     (.036, .028, (245, 240, 230, 255), "parent"),  # ankle
    },
    "puchu": {
        "head":       (.058, .044, (252, 240, 220, 255), "parent"),  # neck
        "ear":        (.022, .022, (243, 161, 74, 255), "parent"),   # ear base
        "tail":       (.038, .032, (232, 145, 70, 255), "child"),    # tail base
        "frontUpper": (.048, .040, (243, 161, 74, 255), "parent"),   # shoulder
        "frontLower": (.044, .036, (243, 161, 74, 255), "parent"),   # elbow
        "paw":        (.040, .032, (252, 246, 235, 255), "parent"),  # wrist
        "hindLeg":    (.048, .040, (243, 161, 74, 255), "parent"),   # hip
        "hindPaw":    (.040, .032, (252, 246, 235, 255), "parent"),  # ankle
    },
}


def paint_joint_caps(part, char, name, spec):
    """Paint joint caps under this part's art (see JOINT_CAPS)."""
    w, h = part.size
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    painted = False
    for child, (_poly, piv, parent, _z) in spec.items():
        cap = JOINT_CAPS[char].get(child.rstrip("LR"))
        if cap is None:
            continue
        rx_f, ry_f, col, side = cap
        if not ((side == "parent" and parent == name)
                or (side == "child" and child == name)):
            continue
        cx, cy, rx, ry = piv[0] * w, piv[1] * h, rx_f * w, ry_f * w
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col)
        painted = True
    if not painted:
        return part
    canvas.alpha_composite(part)
    return canvas


def make_parts(char, spec, src, out_dir):
    im = Image.open(src).convert("RGBA")
    w, h = im.size
    out_dir.mkdir(parents=True, exist_ok=True)
    parts = {}
    for name, (poly, piv, parent, z) in spec.items():
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).polygon([(x * w, y * h) for x, y in poly], fill=255)
        part = im.copy()
        alpha = Image.composite(im.getchannel("A"), Image.new("L", (w, h), 0), mask)
        part.putalpha(alpha)
        part=clean(part,piv)
        part=paint_joint_caps(part,char,name,spec)
        part.save(out_dir / f"{name}.png")
        parts[name] = part
    return im, parts


def assemble(spec, parts, size):
    canvas = Image.new("RGBA", size, (0, 0, 0, 0))
    for name in sorted(spec, key=lambda n: spec[n][3]):
        canvas.alpha_composite(parts[name])
    return canvas


def main():
    rig_data = {}
    neutral = []
    for char, spec in RIGS.items():
        for variant, src in [("", ASSETS / "characters" / f"{char}-front.png"),
                             ("-mouthless", ASSETS / "mouthless" / f"{char}-front.png")]:
            im, parts = make_parts(char, spec, src, ASSETS / "parts" / f"{char}{variant}")
            if not variant:
                asm = assemble(spec, parts, im.size)
                # Neutral-pose fidelity: assembled parts vs locked original.
                diff = [abs(a - b) for a, b in zip(asm.tobytes(), im.tobytes())]
                mae = sum(diff) / len(diff)
                print(f"{char}: {len(spec)} parts, neutral MAE vs original = {mae:.3f}")
                neutral.append((char, im, asm))
                rig_data[char] = {
                    "size": list(im.size),
                    "parts": {n: {"pivot": list(p), "parent": par, "z": z,
                                  "polygon": [list(pt) for pt in poly]}
                              for n, (poly, p, par, z) in spec.items()},
                }
    # anchors.json: add bodyParts, keep everything else untouched.
    anchors_path = ASSETS / "characters" / "anchors.json"
    anchors = json.loads(anchors_path.read_text())
    anchors["bodyParts"] = rig_data
    anchors_path.write_text(json.dumps(anchors, indent=1, ensure_ascii=False) + "\n")
    # Generated TS for the engine.
    ts = ("// GENERATED by tools/make-body-parts.py — do not edit by hand.\n"
          "// FK body-part rig data (pivots/parents/z/polygon, sprite fractions).\n"
          "export interface BodyPart {pivot: [number, number]; parent: string | null;"
          " z: number; polygon: [number, number][]}\n"
          "export const BODY_RIGS: Record<string, {size: [number, number];"
          " parts: Record<string, BodyPart>}> = "
          + json.dumps(rig_data) + ";\n")
    (CARTOON / "engine" / "src" / "bodyParts.ts").write_text(ts)
    # Contact sheet: every part on checker-ish cream + neutral vs original.
    cell_w, cell_h, cols = 150, 190, 8
    rows = []
    for char, spec in RIGS.items():
        names = sorted(spec, key=lambda n: spec[n][3])
        for i in range(0, len(names), cols):
            rows.append((char, names[i:i + cols]))
    sheet = Image.new("RGB", (cols * cell_w, (len(rows) + 1) * cell_h), (250, 243, 225))
    d = ImageDraw.Draw(sheet)
    for r, (char, names) in enumerate(rows):
        for c, name in enumerate(names):
            p = Image.open(ASSETS / "parts" / char / f"{name}.png")
            p.thumbnail((cell_w - 8, cell_h - 24))
            sheet.paste(p, (c * cell_w + 4, r * cell_h + 18), p)
            d.text((c * cell_w + 6, r * cell_h + 4), f"{char}/{name}", fill=(60, 40, 20))
    y = len(rows) * cell_h
    for i, (char, im, asm) in enumerate(neutral):
        for j, img in enumerate([im, asm]):
            t = img.copy(); t.thumbnail((cell_w - 8, cell_h - 24))
            sheet.paste(t, ((i * 2 + j) * cell_w + 4, y + 18), t)
            d.text(((i * 2 + j) * cell_w + 6, y + 4),
                   f"{char} {'original' if j == 0 else 'assembled'}", fill=(60, 40, 20))
    sheet.save(ASSETS / "parts" / "contact-sheet.png")
    print("wrote parts/, anchors.bodyParts, engine/src/bodyParts.ts, contact-sheet.png")


if __name__ == "__main__":
    main()
