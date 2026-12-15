"""PIL preview renderer: same FK/motion math as the .sif generator.

Used for frame-check stills without a Synfig binary. Rotation is done
on a padded canvas so parts are never clipped to their sprite box
(matching Synfig import-layer behaviour).
"""
import os

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")
from PIL import Image, ImageDraw  # noqa: E402

from . import rig as rig_mod
from .motions import sample_motion

_part_cache = {}


def _part_image(char, part, mouthless=False, variant="v1"):
    key = (char, part, mouthless, variant)
    if key not in _part_cache:
        _part_cache[key] = Image.open(
            rig_mod.part_path(char, part, mouthless, variant)).convert("RGBA")
    return _part_cache[key]


def _face_image(char, expr):
    key = ("face", char, expr)
    if key not in _part_cache:
        _part_cache[key] = Image.open(
            rig_mod.face_path(char, expr)).convert("RGBA")
    return _part_cache[key]


def render_actor(canvas, char, pose, root, height, mirror=False,
                 mouthless=False, variant="v1", face=None):
    """Composite one actor (sampled pose dict) onto an RGBA canvas.

    root: (x, y) feet-centre px before pose dx/dy. height: actor px.
    """
    info = rig_mod.rig(char, variant)
    W, H = info["size"]
    scale = height / H
    root = (root[0] + pose["dx"] * height, root[1] + pose["dy"] * height)
    sx = pose["sx"] * (-1 if mirror else 1)
    world = rig_mod.fk(char, pose["angles"], root, scale, scale_x=sx,
                       variant=variant)
    draw_list = [(part, d, _part_image(char, part, mouthless, variant))
                 for part, d in rig_mod.parts_by_z(char, variant)]
    if face:
        draw_list.append(("head", info["parts"]["head"],
                          _face_image(char, face)))
    for part, d, src_im in draw_list:
        im = src_im
        psx, psy = pose.get("part_scale", {}).get(part, (1.0, 1.0))
        turn = pose.get("head_turn", 0.0) if part == "head" else 0.0
        if turn:
            psx *= 1.0 - 0.17 * abs(turn)
        w = max(1, round(W * scale * abs(sx) * psx))
        h = max(1, round(H * scale * pose["sy"] * psy))
        im = im.resize((w, h), Image.LANCZOS)
        piv_x = d["pivot"][0] * w
        if sx < 0:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
            piv_x = w - piv_x
        piv = (piv_x, d["pivot"][1] * h)
        bbox = im.getbbox()
        if bbox:
            im = im.crop(bbox)
            piv = (piv[0] - bbox[0], piv[1] - bbox[1])
        pad = max(im.size)
        big = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad),
                        (0, 0, 0, 0))
        big.alpha_composite(im, (pad, pad))
        bp = (piv[0] + pad, piv[1] + pad)
        # PIL rotate is counter-clockwise; screen angles are clockwise.
        # fk already folded sx sign into the cumulative angle.
        rotated = big.rotate(-world[part][1], resample=Image.BICUBIC,
                             center=bp)
        # v8 3/4: skull shifts 13px, face features 22px (draw_list
        # face entry reuses part="head" after the head part)
        shift = 0.0
        if part == "head" and turn:
            shift = turn * (22 if src_im is not _part_image(
                char, "head", mouthless, variant) else 13)
        canvas.alpha_composite(
            rotated,
            (round(world[part][0][0] + shift - bp[0]),
             round(world[part][0][1] - bp[1])))
    return canvas


def render_pose(char, angles, size=(520, 600), height=470, root=None,
                bg=(250, 243, 225, 255), mouthless=False):
    pose = {"angles": angles, "dx": 0.0, "dy": 0.0, "sx": 1.0, "sy": 1.0}
    canvas = Image.new("RGBA", size, bg)
    render_actor(canvas, char, pose, root or (size[0] / 2, size[1] - 50),
                 height, mouthless=mouthless)
    return canvas


def render_motion(char, name, t, size=(520, 600), height=470, params=None,
                  root=None, bg=(250, 243, 225, 255)):
    pose = sample_motion(name, char, t, params)
    canvas = Image.new("RGBA", size, bg)
    render_actor(canvas, char, pose, root or (size[0] / 2, size[1] - 50),
                 height)
    return canvas


def contact_sheet(cells, cols, cell_size, label=True):
    """cells: [(label, PIL image)] -> labelled grid image (RGB)."""
    rows = (len(cells) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_size[0],
                              rows * (cell_size[1] + (18 if label else 0))),
                      (250, 243, 225))
    draw = ImageDraw.Draw(sheet)
    for i, (text, im) in enumerate(cells):
        x = (i % cols) * cell_size[0]
        y = (i // cols) * (cell_size[1] + (18 if label else 0))
        thumb = im.convert("RGB")
        thumb.thumbnail(cell_size)
        sheet.paste(thumb, (x + (cell_size[0] - thumb.width) // 2,
                            y + (18 if label else 0)))
        if label:
            draw.text((x + 6, y + 4), text, fill=(60, 40, 20))
    return sheet


def render_scene_frame(spec, t, bg_image=None):
    """Full scene frame (bg + shadows/props + actors + faces) via the
    same Scene math the .sif generator bakes. For frame-checks."""
    from .generate import Scene
    scene = Scene(spec)
    canvas = Image.new("RGBA", (scene.width, scene.height),
                       (250, 243, 225, 255))
    if bg_image is not None:
        canvas.alpha_composite(
            bg_image.convert("RGBA").resize(canvas.size))
    elif spec.get("background"):
        bg = Image.open(rig_mod.CARTOON / spec["background"]).convert("RGBA")
        canvas.alpha_composite(bg.resize(canvas.size))
    actors = spec.get("actors", [])
    frames = [[scene.actor_fk(a, t)] for a in actors]
    items = []
    for ai, actor in enumerate(actors):
        items.append((actor.get("z", 0) * 100, "actor", ai))
    for pi, prop in enumerate(spec.get("props", [])):
        items.append((prop.get("z", 50) * 100, "prop", pi))
    for _z, kind, idx in sorted(items):
        if kind == "actor":
            actor = actors[idx]
            pose = frames[idx][0][0]
            render_actor(canvas, actor["char"], pose,
                         (actor["x"], actor["y"]), actor["height"],
                         mirror=actor.get("mirror", False),
                         variant=actor.get("parts", "v1"),
                         face=scene.face_at(actor, t))
        else:
            prop = spec["props"][idx]
            x, y, pscale, amount, pangle = scene.prop_state(prop, t, frames, 0)
            if amount <= 0:
                continue
            im = Image.open(rig_mod.CARTOON / prop["file"]).convert("RGBA")
            psx, psy = pscale if isinstance(pscale, tuple) else (pscale, pscale)
            w = max(1, round(prop.get("w", 56) * psx))
            h = max(1, round(prop.get("h", prop.get("w", 56)) * psy))
            im = im.resize((w, h), Image.LANCZOS)
            if amount < 1:
                alpha = im.getchannel("A").point(
                    lambda a: int(a * amount))
                im.putalpha(alpha)
            if pangle:
                im = im.rotate(-pangle, resample=Image.BICUBIC,
                               expand=True)
                w, h = im.size
            canvas.alpha_composite(im, (round(x - w / 2), round(y - h / 2)))
    return canvas
