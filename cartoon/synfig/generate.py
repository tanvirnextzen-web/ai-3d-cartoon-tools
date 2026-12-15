"""Scene -> Synfig .sif generator (generalizes gen_benchmark.py).

Scene JSON:
{
  "width": 1280, "height": 720, "fps": 24, "duration": 15,
  "background": "assets-library/backgrounds/bg-uthan-new.png",   // optional
  "actors": [{
     "char": "arif", "x": 520, "y": 640, "height": 460, "z": 0,
     "mirror": false, "mouthless": false,
     "segments": [{"motion": "walk", "start": 0, "end": 3,
                   "params": {"travel": 0.48}}, ...]
     // or shorthand: "motion": "wave" for the whole scene
  }],
  "props": [{
     "file": "assets-library/props/prop-red-ball.png",
     "x": 640, "y": 655, "w": 56, "h": 56, "z": 5,
     "attach": {"actor": 0, "joint": "handR", "dx": 25, "dy": 35,
                "from": 8.4}   // before "from", prop sits at x/y
  }]
}
Paths are relative to the cartoon dir unless absolute. Gaps between an
actor's segments are filled with idle; segment boundaries crossfade
over "blend" seconds (default 0.15).

Layer construction (the benchmark bug, fixed): each part is a group
whose origin is (0,0), whose transformation offset is animated to the
part's FK pivot position, and whose angle is the negated cumulative
FK angle (Synfig is y-up / counter-clockwise, screen is y-down /
clockwise). The import rect inside is pivot-relative. The benchmark
instead put origin=-pivot with offset 0, which rotates every part
around a mirrored point and scatters the limbs (see benchmark
contact.jpg). Angle values in .sif are degrees.
"""
import argparse
import json
import math
import os
from pathlib import Path
from xml.sax.saxutils import escape

from . import rig as rig_mod
from .deform import wp_time
from .motions import blend_poses, sample_motion

PX_PER_UNIT = 100.0


def _vec(x, y):
    return f"<vector><x>{x:.4f}</x><y>{y:.4f}</y></vector>"


def _anim_vec(pts):
    w = "".join(
        f'<waypoint time="{wp_time(t)}" before="constant" after="linear">'
        f"{_vec(*p)}</waypoint>" for t, p in pts)
    return f'<animated type="vector">{w}</animated>'


def _anim_angle(pts):
    w = "".join(
        f'<waypoint time="{wp_time(t)}" before="constant" after="linear">'
        f'<angle value="{a:.3f}"/></waypoint>' for t, a in pts)
    return f'<animated type="angle">{w}</animated>'


def _anim_real(pts):
    # Constant interpolation: visibility swaps are instant, never a
    # crossfade (crossfading limb/face swaps reads as ghost limbs).
    w = "".join(
        f'<waypoint time="{wp_time(t)}" before="constant" after="constant">'
        f'<real value="{v:.3f}"/></waypoint>' for t, v in pts)
    return f'<animated type="real">{w}</animated>'


def _import_layer(path, tl, br, desc):
    return (f'<layer type="import" active="true" version="0.2" '
            f'desc="{escape(desc)}">'
            f'<param name="tl">{_vec(*tl)}</param>'
            f'<param name="br">{_vec(*br)}</param>'
            f'<param name="filename"><string>{escape(str(path))}</string>'
            f"</param></layer>")


def _group_layer(desc, offsets, angles, scales, inner, width, height,
                 amounts=None, skews=None):
    return (f'<layer type="group" active="true" version="0.3" '
            f'desc="{escape(desc)}">'
            f'<param name="origin">{_vec(0, 0)}</param>'
            f'<param name="transformation">'
            f'<composite type="transformation">'
            f"<offset>{_anim_vec(offsets)}</offset>"
            f"<angle>{_anim_angle(angles)}</angle>"
            '<skew_angle>' + (_anim_angle(skews) if skews else '<angle value="0"/>') + '</skew_angle>'
            f"<scale>{_anim_vec(scales)}</scale>"
            f"</composite></param>"
            + (f'<param name="amount">{_anim_real(amounts)}</param>'
               if amounts else "")
            + f'<param name="canvas"><canvas version="1.2" width="{width}" '
            f'height="{height}" '
            f'view-box="{-width/200} {height/200} {width/200} {-height/200}" '
            f'fps="24">{inner}</canvas></param></layer>')


# Safe joint ranges (deg): beyond these the cut art tears at the
# socket or bends backwards (Gemini pilot flaws: detached shoulders,
# backward forearm, scissoring hips, horizontal paw bars).
JOINT_CLAMPS = {
    "arif": {"torso": (-72, 72), "head": (-35, 35),
             "upperArmL": (-220, 220), "upperArmR": (-220, 220),  # v7 fall-flat both ways
             "lowerArmL": (-25, 125), "lowerArmR": (-125, 25),
             "handL": (-60, 60), "handR": (-60, 60),
             "upperLegL": (-70, 70), "upperLegR": (-70, 70),
             "lowerLegL": (-15, 105), "lowerLegR": (-15, 105),
             "footL": (-45, 45), "footR": (-45, 45)},
    "puchu": {"body": (-62, 62), "head": (-35, 35), "tail": (-70, 70),
              "frontUpperL": (-220, 220), "frontUpperR": (-220, 220),
              "frontLowerL": (-25, 105), "frontLowerR": (-105, 25),
              "pawL": (-55, 55), "pawR": (-55, 55),
              "hindLegL": (-45, 45), "hindLegR": (-45, 45),
              "hindPawL": (-45, 45), "hindPawR": (-45, 45)},
}
ANTICIPATE = {"jump", "hop", "fall", "throw", "kick", "startle", "spin"}


class Scene:
    def __init__(self, spec):
        # scene-level "rig" ("deform" / "cut") is the default for every
        # actor without its own "rig" — one line moves a whole episode
        if spec.get("rig") and spec.get("actors"):
            spec = dict(spec, actors=[a if "rig" in a else
                                      dict(a, rig=spec["rig"])
                                      for a in spec["actors"]])
        self.spec = spec
        self.width = int(spec.get("width", 1280))
        self.height = int(spec.get("height", 720))
        self.fps = int(spec.get("fps", 24))
        self.duration = float(spec["duration"])
        self.blend = float(spec.get("blend", 0.22))

    def to_units(self, px, py):
        return ((px - self.width / 2) / PX_PER_UNIT,
                (self.height / 2 - py) / PX_PER_UNIT)

    def _actor_pose_raw(self, actor, t):
        segments = actor.get("segments")
        if not segments:
            segments = [{"motion": actor.get("motion", "idle"),
                         "start": 0, "end": self.duration,
                         "params": actor.get("params")}]
        char = actor["char"]
        pose = sample_motion("idle", char, t)
        active_dx = None
        for seg in segments:
            start, end = float(seg["start"]), float(seg["end"])
            if t < start - self.blend or t > end + self.blend:
                continue
            seg_pose = sample_motion(seg["motion"], char, t - start,
                                     seg.get("params"))
            if "dx_from" in seg or "dx_to" in seg:
                # position continuity: travel smoothly across the beat
                # instead of teleporting at the cut. v10: dx_from->dx_to
                # is the TOTAL displacement (incl. walk/run travel), so
                # a 150px walk stays 150px after the beat instead of
                # sliding back when the travel track resets. Travel
                # segments move linearly (constant ground speed).
                u = min(1.0, max(0.0, (t - start) / max(0.01, end - start)))
                if not (seg.get("params") or {}).get("travel"):
                    u = u * u * (3 - 2 * u)
                ramp = float(seg.get("dx_from", 0)) + (
                    float(seg.get("dx_to", 0))
                    - float(seg.get("dx_from", 0))) * u
                if (seg.get("params") or {}).get("travel"):
                    seg_pose["dx"] = ramp
                else:
                    seg_pose["dx"] += ramp
            else:
                seg_pose["dx"] += float(seg.get("dx", 0))
            seg_pose["dy"] += float(seg.get("dy", 0))
            if start <= t < end:
                # v10: root dx is position, not a pose to crossfade
                # toward idle dx=0 (that dipped 139->113px at the
                # walk beat boundary = visible slide-back flicker)
                active_dx = seg_pose["dx"]
            # envelope: fade in/out over blend seconds at the edges,
            # except where the segment touches the scene boundary
            u = 1.0
            if start > 0 and t < start + self.blend:
                u = min(u, max(0.0, (t - (start - self.blend))
                               / (2 * self.blend)))
            if end < self.duration and t > end - self.blend:
                u = min(u, max(0.0, ((end + self.blend) - t)
                               / (2 * self.blend)))
            pose = blend_poses(pose, seg_pose, u)
            # anticipation squash before explosive motions, landing
            # squash at the end of jumps/hops
            if seg["motion"] in ANTICIPATE:
                dt = t - start
                if 0 <= dt < 0.18:
                    k = math.sin(math.pi * dt / 0.18)
                    pose["sy"] *= 1 - 0.07 * k
                    pose["sx"] *= 1 + 0.05 * k
                if seg["motion"] in ("jump", "hop") and end - t < 0.16 \
                        and t < end:
                    k = math.sin(math.pi * (end - t) / 0.16)
                    pose["sy"] *= 1 - 0.05 * k
                    pose["sx"] *= 1 + 0.04 * k
        if active_dx is not None:
            pose["dx"] = active_dx
        # keep-alive: breathing + head micro-motion + tail sway so
        # holds are never dead (blink is a face segment, see scene)
        # keep-alive v3: breathing, weight sway, shoulder/arm micro,
        # ear/tail secondary — holds are never frozen statues
        # v4: stronger secondary so no hold reads frozen (Gemini 66:
        # dead holds) — breathing, weight shift, head glance/nod,
        # ear flicks (asymmetric), tail lash, arm sway, elbow micro
        pose["sy"] *= 1 + 0.026 * math.sin(2 * math.pi * t / 2.2)
        pose["sx"] *= 1 + 0.011 * math.sin(2 * math.pi * t / 2.2 + 1.2)
        pose["dy"] += 0.006 * math.sin(2 * math.pi * t / 2.2 + 0.6)
        pose["dx"] += 0.006 * math.sin(2 * math.pi * t / 3.4) \
            + 0.002 * math.sin(2 * math.pi * t / 1.7 + 2.0)
        trunk = "torso" if char == "arif" else "body"
        pose["angles"][trunk] = pose["angles"].get(trunk, 0.0) \
            + 2.6 * math.sin(2 * math.pi * t / 3.4 + 0.4)
        pose["angles"]["head"] = pose["angles"].get("head", 0.0) \
            + 3.6 * math.sin(2 * math.pi * t / 2.9 + 0.7) \
            + 1.6 * math.sin(2 * math.pi * t / 1.15) \
            + 1.2 * math.sin(2 * math.pi * t / 0.83 + 2.4)
        for joint, amp, per, ph in (
                ("upperArmL", 3.6, 2.2, 0.9), ("upperArmR", -3.6, 2.2, 0.9),
                ("lowerArmL", 4.5, 2.2, 1.7), ("lowerArmR", -4.5, 2.2, 1.7),
                ("frontUpperL", 3.4, 2.2, 0.9),
                ("frontUpperR", -3.4, 2.2, 0.9),
                ("frontLowerL", 4.2, 2.2, 1.7),
                ("frontLowerR", -4.2, 2.2, 1.7),
                ("earL", -6.0, 1.6, 0.2), ("earR", 5.0, 2.3, 1.4)):
            if joint in pose["angles"] or char == "puchu":
                pose["angles"][joint] = pose["angles"].get(joint, 0.0) \
                    + amp * math.sin(2 * math.pi * t / per + ph)
        if char == "puchu":
            pose["angles"]["tail"] = pose["angles"].get("tail", 0.0) \
                + 17 * math.sin(2 * math.pi * t / 1.6) \
                + 6 * math.sin(2 * math.pi * t / 0.8 + 1.0)
        # spin squash must never collapse the actor to invisibility
        if abs(pose["sx"]) < 0.55:  # v6: spin never smear-thin
            pose["sx"] = 0.55 if pose["sx"] >= 0 else -0.55
        for joint, (lo, hi) in JOINT_CLAMPS.get(char, {}).items():
            if joint in pose["angles"]:
                pose["angles"][joint] = min(hi, max(lo,
                                                    pose["angles"][joint]))
        return pose

    def actor_pose(self, actor, t):
        """Raw pose + secondary elbow/knee/hand/foot lag (follow-through).

        Lower joints lag the upper joint's motion over the last 0.1s, so
        arms/legs articulate instead of moving as stiff single pieces.
        """
        pose = self._actor_pose_raw(actor, t)
        if t <= 0.05:
            return pose
        prev = self._actor_pose_raw(actor, t - 0.1)
        # v4 elbow/knee LEAD: lower joint starts bending toward where
        # the upper joint is about to go (anticipation), so limbs
        # articulate ahead of the hand/foot instead of trailing stiff
        fut = self._actor_pose_raw(actor, t + 0.09)
        for joint, parent, k in (
                ("lowerArmL", "upperArmL", 0.58),
                ("lowerArmR", "upperArmR", 0.58),
                ("lowerLegL", "upperLegL", -0.30),
                ("lowerLegR", "upperLegR", -0.30),
                ("frontLowerL", "frontUpperL", 0.58),
                ("frontLowerR", "frontUpperR", 0.58)):
            if parent in pose["angles"] or parent in fut["angles"]:
                delta = (fut["angles"].get(parent, 0.0)
                         - pose["angles"].get(parent, 0.0))
                pose["angles"][joint] = pose["angles"].get(joint, 0.0) \
                    + max(-28.0, min(28.0, k * delta))  # v7 bigger elbow delta
        lag = [("lowerArmL", "upperArmL", -0.58),
               ("lowerArmR", "upperArmR", -0.58),
               ("handL", "lowerArmL", -0.30),
               ("handR", "lowerArmR", -0.30),
               ("lowerLegL", "upperLegL", 0.28),
               ("lowerLegR", "upperLegR", 0.28),
               ("footL", "lowerLegL", -0.22),
               ("footR", "lowerLegR", -0.22),
               ("frontLowerL", "frontUpperL", -0.58),
               ("frontLowerR", "frontUpperR", -0.58),
               ("pawL", "frontLowerL", -0.30),
               ("pawR", "frontLowerR", -0.30),
               ("hindPawL", "hindLegL", 0.24),
               ("hindPawR", "hindLegR", 0.24)]
        for joint, parent, k in lag:
            if parent in pose["angles"] or parent in prev["angles"]:
                delta = (pose["angles"].get(parent, 0.0)
                         - prev["angles"].get(parent, 0.0))
                add = max(-32.0, min(32.0, k * delta))  # v7
                pose["angles"][joint] = pose["angles"].get(joint, 0.0) + add
        # v5 true elbow bend + torso counter-lean
        swing = 0.0
        for lower, upper, sign in (
                ("lowerArmL", "upperArmL", 1),
                ("lowerArmR", "upperArmR", -1),
                ("frontLowerL", "frontUpperL", 1),
                ("frontLowerR", "frontUpperR", -1)):
            if upper in pose["angles"]:
                bend = min(78.0, 34.0 + 0.55 * abs(pose["angles"][upper]))  # v10 elbow read
                cur = pose["angles"].get(lower, 0.0)
                if sign * cur < bend:
                    pose["angles"][lower] = sign * bend + 0.35 * cur
                swing += pose["angles"][upper]
        trunk = "torso" if actor["char"] == "arif" else "body"
        if abs(pose["angles"].get(trunk, 0.0)) > 36:  # v8 seated sprawl
            # v7 lying flat: BOTH arms sprawled visibly on the ground
            # plane (FK-solved targets: hands y~635-668, spread apart;
            # v6 handR was raised y531, handL buried y770). Blend in
            # as trunk tips 45->70deg so arms drop, not snap. Forced
            # elbow bend/lead-lag must not lift forearms back up.
            raw = self._actor_pose_raw(actor, t)
            fall_left = pose["angles"][trunk] < 0
            # v8 readable sprawl: far arm stretched along the ground
            # away from the torso, near arm planted straight DOWN to
            # the ground beside (not across) the torso. v7 near arm
            # (35/-20) lay diagonally over shirt/shorts and both
            # hands read as crossed over the body at 2fps.
            # v9 EXAGGERATED: BOTH arms straight DOWN low beside
            # the hips, hands on the ground in FRONT of the body
            # (v8 far arm sprawled sideways, near hand y~576 read
            # as raised/across torso). Targets are relative to the
            # tipped trunk (~-50deg fall-left), so cumulative arm
            # direction is ~+40deg = down-and-out to the ground.
            # v10 PLANTED FRONT: both hands flat on the ground in
            # FRONT of the torso (v9 handR pivot y~585 floated above
            # the ground plane). Near arm rotated further down so
            # its hand lands y~650 beside/in front of the hip, far
            # hand y~655; elbows slightly bent, palms planted.
            if actor["char"] == "arif":
                targets = ({"upperArmL": 70, "lowerArmL": 50,
                            "upperArmR": 60, "lowerArmR": -10}
                           if fall_left else
                           {"upperArmL": -60, "lowerArmL": 10,
                            "upperArmR": -70, "lowerArmR": -50})
            else:
                targets = ({"frontUpperL": 70, "frontLowerL": 50,
                            "frontUpperR": 60, "frontLowerR": -10}
                           if fall_left else
                           {"frontUpperL": -60, "frontLowerL": 10,
                            "frontUpperR": -70, "frontLowerR": -50})
            k = min(1.0, (abs(pose["angles"][trunk]) - 30.0) / 12.0)  # v8 full sprawl by 42deg
            for j, target in targets.items():
                if j in raw["angles"]:
                    cur = raw["angles"][j]
                    diff = (target - cur + 180.0) % 360.0 - 180.0
                    pose["angles"][j] = cur + diff * k
        if trunk in pose["angles"] and abs(pose["angles"][trunk]) < 45:
            pose["angles"][trunk] -= max(-9.0, min(9.0, swing * 0.055))
            pose["angles"]["head"] = pose["angles"].get("head", 0.0) \
                + max(-6.0, min(6.0, swing * 0.035))
        for joint, (lo, hi) in JOINT_CLAMPS.get(actor["char"], {}).items():
            if joint in pose["angles"]:
                pose["angles"][joint] = min(hi, max(lo,
                                                    pose["angles"][joint]))
        # v8 3/4 head turn: actor spec keyframes [[t, -1..1], ...];
        # rendered as head squash + feature shift (see to_sif/preview)
        pose["head_turn"] = 0.0
        keys = actor.get("head_turn") or []
        if keys:
            pts = sorted((float(a), float(b)) for a, b in keys)
            if t <= pts[0][0]:
                pose["head_turn"] = pts[0][1]
            elif t >= pts[-1][0]:
                pose["head_turn"] = pts[-1][1]
            else:
                for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
                    if t0 <= t <= t1:
                        u = (t - t0) / max(1e-9, t1 - t0)
                        u = u * u * (3 - 2 * u)
                        pose["head_turn"] = v0 + (v1 - v0) * u
                        break
        # v8 secondary hair/shirt + stride leg lift: per-part scale
        # lagging the body (head/torso hem breathe out of phase;
        # swinging leg shortens, planted leg stretches)
        ps = {}
        trunk_name = "torso" if actor["char"] == "arif" else "body"
        ps["head"] = (1.0 + 0.012 * math.sin(2 * math.pi * t / 2.2 + 2.1),
                      1.0 + 0.016 * math.sin(2 * math.pi * t / 2.2 + 2.6))
        ps[trunk_name] = (1.0 + 0.020 * math.sin(2 * math.pi * t / 2.2 + 1.4),
                          1.0)
        for seg in actor.get("segments", []):
            if seg["motion"] in ("walk", "run", "sneak") and \
                    float(seg["start"]) <= t < float(seg["end"]):
                dur = {"walk": 0.8, "run": 0.55, "sneak": 1.2}[seg["motion"]]
                ph = ((t - float(seg["start"])) / dur) % 1.0
                lift_l = max(0.0, math.sin(2 * math.pi * ph))
                lift_r = max(0.0, -math.sin(2 * math.pi * ph))
                pairs = (("upperLegL", "lowerLegL", "footL", lift_l),
                         ("upperLegR", "lowerLegR", "footR", lift_r)) \
                    if actor["char"] == "arif" else \
                    (("frontUpperL", "frontLowerL", "pawL", lift_l),
                     ("frontUpperR", "frontLowerR", "pawR", lift_r),
                     ("hindLegL", "hindPawL", None, lift_r),
                     ("hindLegR", "hindPawR", None, lift_l))
                for up, lo_, ft, lift in pairs:
                    ps[up] = (1.0, 1.0 - 0.07 * lift)
                    ps[lo_] = (1.0, 1.0 - 0.13 * lift)
                    if ft:
                        ps[ft] = (1.0, 1.0 - 0.10 * lift)
        if abs(pose["angles"].get(trunk_name, 0.0)) > 36:
            # v8: sprawled arms read longer/clearer on the ground
            for j in ("upperArmL", "lowerArmL", "handL", "frontUpperL",
                      "frontLowerL", "pawL"):
                ps[j] = (1.70, 1.70)  # v9 hands big/front
            for j in ("upperArmR", "lowerArmR", "handR", "frontUpperR",
                      "frontLowerR", "pawR"):
                ps[j] = (2.05, 2.05)  # v9 near arm long to ground, front
        pose["part_scale"] = ps
        return pose

    def actor_fk(self, actor, t):
        pose = self.actor_pose(actor, t)
        height = float(actor["height"])
        info = rig_mod.rig(actor["char"], actor.get("parts", "v1"))
        scale = height / info["size"][1]
        root = (float(actor["x"]) + pose["dx"] * height,
                float(actor["y"]) + pose["dy"] * height)
        sx = pose["sx"] * (-1 if actor.get("mirror") else 1)
        world = rig_mod.fk(actor["char"], pose["angles"], root, scale,
                           scale_x=sx, variant=actor.get("parts", "v1"))
        return pose, world, scale, sx

    def _resolve(self, path, out_dir, relative):
        p = Path(path)
        if not p.is_absolute():
            p = rig_mod.CARTOON / p
        if relative and out_dir is not None:
            return os.path.relpath(p, out_dir)
        return str(p)

    def prop_state(self, prop, t, actor_frames=None, ti=None):
        """(x, y, scale, amount, angle_deg) for a prop at time t.

        Supports visible=[start,end] (instant constant swaps),
        path=[[t,x,y],...] smooth keyframed travel,
        attach={actor,joint,dx,dy,from,to}, and
        follow_actor=i (contact shadow: x follows actor root,
        scale/amount shrink as the actor leaves the ground)."""
        x, y = float(prop.get("x", 0)), float(prop.get("y", 0))
        scale, amount, angle = 1.0, 1.0, float(prop.get("angle", 0))
        vis = prop.get("visible")
        if vis and not (float(vis[0]) <= t < float(vis[1])):
            amount = 0.0
        path = prop.get("path")
        if path:
            pts = sorted((float(a), float(b), float(c)) for a, b, c in path)
            if t <= pts[0][0]:
                x, y = pts[0][1], pts[0][2]
            elif t >= pts[-1][0]:
                x, y = pts[-1][1], pts[-1][2]
            else:
                for i, ((t0, x0, y0), (t1, x1, y1)) in enumerate(
                        zip(pts, pts[1:])):
                    if t0 <= t <= t1:
                        u = (t - t0) / max(1e-9, t1 - t0)
                        if prop.get("parabolic"):
                            # v4: true projectile segments — x at
                            # constant velocity, y a parabola through
                            # the endpoints with apex lift; velocity
                            # never dies at keyframes (smoothstep made
                            # props stop-start and read as pops)
                            lift = float(prop.get("arc_lift", 0.35)) \
                                * abs(y1 - y0) + float(
                                    prop.get("arc_min", 26))
                            if y0 > y1:  # rising leg: ease-out up
                                y = y0 + (y1 - y0) * (1 - (1 - u) ** 2)
                            elif y1 > y0:  # falling leg: gravity in
                                y = y0 + (y1 - y0) * u * u
                            elif t1 - t0 <= 1.2:  # short flat leg: hop
                                y = y0 - lift * 4 * u * (1 - u) * 0.4
                            else:  # long rest: stays put
                                y = y0
                            x = x0 + (x1 - x0) * u
                        else:
                            u = u * u * (3 - 2 * u)
                            x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
                        break
        spin = prop.get("spin")
        if spin:
            pts = sorted((float(a), float(b)) for a, b in spin)
            if t <= pts[0][0]:
                angle = pts[0][1]
            elif t >= pts[-1][0]:
                angle = pts[-1][1]
            else:
                for (t0, a0), (t1, a1) in zip(pts, pts[1:]):
                    if t0 <= t <= t1:
                        u = (t - t0) / max(1e-9, t1 - t0)
                        angle = a0 + (a1 - a0) * (u * u * (3 - 2 * u))
                        break
        attach = prop.get("attach")
        if attach and actor_frames is not None and ti is not None:
            if float(attach.get("from", 0)) <= t < float(
                    attach.get("to", self.duration + 1)):
                ai = int(attach["actor"])
                _pose, world, _s, _sx = actor_frames[ai][ti]
                jx, jy = world[attach["joint"]][0]
                x = jx + float(attach.get("dx", 0))
                y = jy + float(attach.get("dy", 0))
        if "follow_actor" in prop and actor_frames is not None \
                and ti is not None:
            ai = int(prop["follow_actor"])
            pose, _world, _s, _sx = actor_frames[ai][ti]
            actor = self.spec["actors"][ai]
            x = float(actor["x"]) + pose["dx"] * float(actor["height"])
            # lean shifts the shadow with the body mass
            trunk = pose["angles"].get(
                "torso", pose["angles"].get("body", 0.0))
            x += trunk * 1.6
            air = max(0.0, -pose["dy"])  # height above ground, frac
            press = max(0.0, pose["dy"])  # crouch/fall squash presses wide
            # v4: stronger dynamic shadow — wider/darker grounded,
            # much smaller/paler airborne, broad press under fall
            # v5 jump shadow shrinks/pales; lying shadow stretches
            lying = max(0.0, (abs(trunk) - 45.0) / 35.0)
            if lying > 0:
                x += (1 if trunk > 0 else -1) * 100 * min(1.0, lying)
                scale = (1.30 + 1.25 * min(1.0, lying),
                         0.90 + 0.40 * min(1.0, lying))
                amount = 0.98
            else:
                base = max(0.12, min(1.70, 1.22 - air * 5.2 + press * 1.6))  # v7 jump shadow
                scale = (base, base * (1.0 - min(0.65, air * 2.2)))
                amount = max(0.05, min(1.0, 1.0 - air * 5.8 + press * 0.6))  # v7
        if "follow_joint" in prop and actor_frames is not None \
                and ti is not None:
            # v10 elbow/hand contact shadow: ground ellipse under a
            # joint (planted fall hands), darker/wider as the hand
            # presses to the ground plane, paler when lifted.
            fj = prop["follow_joint"]
            _pose, world, _s, _sx = actor_frames[int(fj["actor"])][ti]
            jx, jy = world[fj["joint"]][0]
            ground = float(fj.get("ground", y))
            x, y = jx, ground
            lift = max(0.0, ground - jy)
            scale = (max(0.45, 1.25 - lift / 260.0),
                     max(0.4, 1.0 - lift / 320.0))
            amount = min(amount, max(0.10, 1.0 - lift / 240.0))
        if "follow_prop" in prop:
            # ground shadow for a travelling prop (stone/ball/jar):
            # x tracks the prop, y stays on the ground plane, size and
            # darkness shrink as the prop rises on its arc
            target = self.spec["props"][int(prop["follow_prop"])]
            tx, ty, _ts, tamount, _ta = self.prop_state(
                target, t, actor_frames, ti)
            ground = float(prop.get("ground", y))
            x, y = tx, ground
            height_above = max(0.0, ground - ty)
            scale = max(0.30, 1.15 - height_above / 300.0)
            amount = tamount * max(0.18, 1.0 - height_above / 280.0)
        return x, y, scale, amount, angle

    def face_at(self, actor, t):
        for seg in actor.get("face", []):
            if float(seg["start"]) <= t < float(seg["end"]):
                return seg["expr"]
        return None

    def to_sif(self, out_dir=None, relative=False, step=None):
        if any(a.get("rig") == "deform"
               for a in self.spec.get("actors", [])):
            # locked drawings bent whole (no cut parts) — deform_actor.py
            from .deform_actor import deform_scene_sif
            return deform_scene_sif(self, out_dir, relative, step)
        layers, _frames = self._cut_layers(out_dir, relative, step)
        layers.sort(key=lambda item: (item[0], item[1]))
        body = "\n".join(xml for _z, _o, xml in layers)
        return (f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<canvas version="1.2" width="{self.width}" '
                f'height="{self.height}" xres="2834.65" yres="2834.65" '
                f'view-box="{-self.width/200} {self.height/200} '
                f'{self.width/200} {-self.height/200}" fps="{self.fps}" '
                f'begin-time="0s" end-time="{self.duration}s">\n'
                f"<name>{escape(self.spec.get('name', 'synfig-scene'))}</name>\n"
                f"{body}\n</canvas>\n")

    def _cut_layers(self, out_dir=None, relative=False, step=None):
        """Cut-part engine layers [(z, order, xml)] + per-actor frames
        (also used for the cut-part actors of a mixed deform scene)."""
        step = step or (1.0 / self.fps)
        times = []
        t = 0.0
        while t < self.duration - 1e-9:
            times.append(round(t, 4))
            t += step
        times.append(self.duration)

        # (z, order, xml) — first layer in file = bottom of stack
        layers = []
        order = 0
        if self.spec.get("background"):
            layers.append((-1000, order, _import_layer(
                self._resolve(self.spec["background"], out_dir, relative),
                self.to_units(0, 0), self.to_units(self.width, self.height),
                "bg")))
            order += 1

        actors = self.spec.get("actors", [])
        self.baked = None
        if self.spec.get("timeline") in ("baked-v11", "baked-v12", "baked-v13", "baked-v14", "baked-v16"):
            # v11 single source: springs/lifecycle/lookTarget baked once
            from .timeline import BakedSceneTimeline
            self.baked = BakedSceneTimeline(self).bake()
            if self.baked.errors:
                raise ValueError("timeline validation: "
                                 + "; ".join(self.baked.errors))
            actor_frames = self.baked.actor_frames()
        else:
            actor_frames = []
            for actor in actors:
                actor_frames.append([self.actor_fk(actor, t) for t in times])

        for ai, actor in enumerate(actors):
            char = actor["char"]
            variant = actor.get("parts", "v1")
            info = rig_mod.rig(char, variant)
            W, H = info["size"]
            height = float(actor["height"])
            scale = height / H
            for part, d in rig_mod.parts_by_z(char, variant):
                # Phase 3 pose library: front head + profile heads
                # (locked model-sheet crops) swap at |head_turn|>=0.62;
                # other parts single layer. Hair/hem lag (timeline
                # springs) trails head/trunk scale+offset.
                # v13 REVERT: profile-head swap removed (neck seam /
                # broken look, Tanvir v12). Front head only, as v11;
                # head_turn only does subtle 3/4 squash + shift.
                variants = [(part, None)]
                for vname, vkind in variants:
                    offsets, angles, scales, amounts, skews = [], [], [], [], []
                    for t, (pose, world, _s, sx) in zip(
                            times, actor_frames[ai]):
                        pos, ang = world[part]
                        psx, psy = pose.get("part_scale", {}).get(
                            part, (1.0, 1.0))
                        turn = pose.get("head_turn", 0.0)
                        if part == "head":
                            # mirror flips the visual turn direction
                            vturn = turn * (-1 if actor.get("mirror") else 1)
                            profile = False  # v13: never swap to profile crop
                            side = "right" if vturn > 0 else "left"
                            amounts.append((t, 1.0 if (
                                (vkind == "front" and not profile) or
                                vkind == side and profile) else 0.0))
                            if not profile:
                                pos = (pos[0] + turn * 20, pos[1])  # v14 stronger 3/4
                                psx *= 1.0 - 0.28 * abs(turn)
                            lag = max(-20.0, min(20.0,
                                                 pose.get("hair_lag", 0.0)))
                            pos = (pos[0] - lag * 1.45, pos[1])  # v16 secondary lag visible
                            psx *= 1.0 + abs(lag) * 0.004
                        elif part in ("torso", "body"):
                            lag = max(-14.0, min(14.0,
                                                 pose.get("hem_lag", 0.0)))
                            psx *= 1.0 + abs(lag) * 0.005
                            psy *= 1.0 - abs(lag) * 0.003
                        offsets.append((t, self.to_units(*pos)))
                        angles.append((t, -ang))
                        skews.append((t, pose.get("part_skew", {}).get(part, 0.0)))
                        scales.append((t, ((sx if abs(sx) > 0.001
                                            else 0.001) * psx,
                                           pose["sy"] * psy)))
                    pw = W * scale / PX_PER_UNIT
                    ph = H * scale / PX_PER_UNIT
                    piv = d["pivot"]
                    tl = (-piv[0] * pw, piv[1] * ph)
                    br = ((1 - piv[0]) * pw, -(1 - piv[1]) * ph)
                    if vkind in ("left", "right"):
                        path = (rig_mod.ASSETS / "pose-library" /
                                f"{char}-head-{vkind}.png")
                    else:
                        path = rig_mod.part_path(
                            char, part, actor.get("mouthless", False),
                            variant)
                    inner = _import_layer(
                        self._resolve(path, out_dir, relative), tl, br,
                        f"{char}-{vname}")
                    layers.append((actor.get("z", 0) * 100 + d["z"], order,
                                   _group_layer(
                                       f"{char}-{vname}", offsets, angles,
                                       scales, inner, self.width,
                                       self.height,
                                       amounts=amounts if vkind else None, skews=skews)))
                    order += 1

            # expression face overlays: same transform as the head
            # part, amount switched instantly (constant) per segment
            exprs = []
            for seg in actor.get("face", []):
                if seg["expr"] not in exprs:
                    exprs.append(seg["expr"])
            head_piv = info["parts"]["head"]["pivot"]
            for expr in exprs:
                offsets, angles, scales, amounts = [], [], [], []
                for t, (pose, world, _s, sx) in zip(times,
                                                    actor_frames[ai]):
                    pos, ang = world["head"]
                    turn = pose.get("head_turn", 0.0)
                    # features shift further than skull = 3/4 read
                    pos = (pos[0] + turn * 34, pos[1])  # v14 features lead skull
                    psx, psy = pose.get("part_scale", {}).get(
                        "head", (1.0, 1.0))
                    offsets.append((t, self.to_units(*pos)))
                    angles.append((t, -ang))
                    mouth_pulse = (1.0 + 0.16 * abs(math.sin(t * 19.0))) if expr in ("talk", "talk2") else 1.0
                    scales.append((t, ((sx if abs(sx) > 0.001 else 0.001)
                                       * psx * (1.0 - 0.28 * abs(turn)) / math.sqrt(mouth_pulse),
                                       pose["sy"] * psy * mouth_pulse)))
                    vturn = turn * (-1 if actor.get("mirror") else 1)
                    amounts.append((t, 1.0 if (
                        self.face_at(actor, t) == expr
                         ) else 0.0))
                pw = W * scale / PX_PER_UNIT
                ph = H * scale / PX_PER_UNIT
                tl = (-head_piv[0] * pw, head_piv[1] * ph)
                br = ((1 - head_piv[0]) * pw, -(1 - head_piv[1]) * ph)
                inner = _import_layer(
                    self._resolve(rig_mod.face_path(char, expr),
                                  out_dir, relative),
                    tl, br, f"{char}-face-{expr}")
                layers.append((actor.get("z", 0) * 100 + 7, order,
                               _group_layer(f"{char}-face-{expr}", offsets,
                                            angles, scales, inner,
                                            self.width, self.height,
                                            amounts=amounts)))
                order += 1

        for prop in self.spec.get("props", []):
            w = float(prop.get("w", 56))
            h = float(prop.get("h", w))
            offsets, scales, amounts, angles = [], [], [], []
            pi = self.spec.get("props", []).index(prop)
            for ti, t in enumerate(times):
                if self.baked is not None:
                    x, y, pscale, amount, pangle, _st = \
                        self.baked.frames[ti]["props"][pi]
                else:
                    x, y, pscale, amount, pangle = self.prop_state(
                        prop, t, actor_frames, ti)
                offsets.append((t, self.to_units(x, y)))
                scales.append((t, pscale if isinstance(pscale, tuple)
                               else (pscale, pscale)))
                amounts.append((t, amount))
                angles.append((t, pangle))
            inner = _import_layer(
                self._resolve(prop["file"], out_dir, relative),
                (-w / 2 / PX_PER_UNIT, h / 2 / PX_PER_UNIT),
                (w / 2 / PX_PER_UNIT, -h / 2 / PX_PER_UNIT),
                prop.get("desc", "prop"))
            layers.append((prop.get("z", 50) * 100, order, _group_layer(
                prop.get("desc", "prop"), offsets,
                [(t, -pangle) for t, pangle in angles], scales,
                inner, self.width, self.height, amounts=amounts)))
            order += 1

        return layers, actor_frames


def generate(scene_path, out_path, relative=False, step=None):
    spec = json.loads(Path(scene_path).read_text(encoding="utf-8"))
    sif = Scene(spec).to_sif(out_dir=Path(out_path).resolve().parent,
                             relative=relative, step=step)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(sif, encoding="utf-8")
    return sif


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scene", help="scene JSON path")
    ap.add_argument("-o", "--out", required=True, help="output .sif path")
    ap.add_argument("--relative", action="store_true",
                    help="image paths relative to the .sif location")
    ap.add_argument("--step", type=float, default=None,
                    help="waypoint interval seconds (default 1/fps)")
    args = ap.parse_args()
    sif = generate(args.scene, args.out, args.relative, args.step)
    print(f"wrote {args.out} ({len(sif)} bytes)")


if __name__ == "__main__":
    main()
