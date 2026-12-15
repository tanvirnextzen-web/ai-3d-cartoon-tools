"""BakedSceneTimeline — single source of truth for a scene (v11 big upgrade).

Phase 1+2 (Gemini premium-feedback plan, validated):
- One sequential bake at fps: actor poses, FK joints, faces, props and
  shadows are sampled ONCE here; Synfig .sif, Remotion props, preview and
  validators all read the same baked frames instead of re-deriving motion
  in three places (the divergence that made Gemini see pops we could not).
- Damped-spring solver (semi-implicit Euler, substeps) drives 2-segment
  limbs (elbow/knee/paw), spine and head: lower joints follow the upper
  joint with physical lag/overshoot instead of hand-tuned lead/lag deltas.
- Prop lifecycle state machine: hidden -> trajectory -> attached ->
  trajectory -> resting, declared per prop; illegal transitions and
  visible flicker (amount toggling) fail validation at bake time.
- Acting beats carry lookTarget: head turn + head angle are solved from
  the target actor/prop position each frame, not keyframed by hand.
- Grounding: one shadow model (lift, lying stretch, press) shared by
  actor, joint and prop shadows.
"""
import copy
import math

# joints driven by springs: joint -> (parent, stiffness, damping ratio)
SPRING_JOINTS = {
    "lowerArmL": ("upperArmL", 90.0, 0.55),
    "lowerArmR": ("upperArmR", 90.0, 0.55),
    "handL": ("lowerArmL", 70.0, 0.60),
    "handR": ("lowerArmR", 70.0, 0.60),
    "lowerLegL": ("upperLegL", 110.0, 0.70),
    "lowerLegR": ("upperLegR", 110.0, 0.70),
    "footL": ("lowerLegL", 80.0, 0.65),
    "footR": ("lowerLegR", 80.0, 0.65),
    "frontLowerL": ("frontUpperL", 90.0, 0.55),
    "frontLowerR": ("frontUpperR", 90.0, 0.55),
    "pawL": ("frontLowerL", 70.0, 0.60),
    "pawR": ("frontLowerR", 70.0, 0.60),
    "hindPawL": ("hindLegL", 80.0, 0.65),
    "hindPawR": ("hindLegR", 80.0, 0.65),
    # Phase 3 secondary lag: ears + tail are spring-driven too, so a
    # head/body snap leaves them trailing with overshoot (not sine-only)
    "earL": ("head", 34.0, 0.36),
    "earR": ("head", 34.0, 0.36),
    "tail": ("body", 28.0, 0.34),
}
# Phase 3 anticipation / hit-stop / weight: impact moments per motion
# (seconds into the segment). At impact the pose holds 2 frames
# (hit-stop), then weight settles: dy overshoot + volume squash.
IMPACT_AT = {"fall": 1.05, "jump": 0.78, "hop": 0.62, "kick": 0.45,
             "throw": 0.42, "startle": 0.18, "spin": 0.85}
TALK_EXPRS = {"talk", "talk2"}
SPINE = {"arif": "torso", "puchu": "body"}


class DampedSpring:
    """x'' = k(target-x) - 2*zeta*sqrt(k)*x'  (semi-implicit, substeps)."""

    def __init__(self, stiffness=90.0, zeta=0.55, x=0.0):
        self.k = float(stiffness)
        self.zeta = float(zeta)
        self.x = float(x)
        self.v = 0.0

    def step(self, target, dt):
        if dt <= 0:
            return self.x
        n = max(1, int(math.ceil(dt / (1.0 / 240.0))))
        h = dt / n
        c = 2.0 * self.zeta * math.sqrt(self.k)
        for _ in range(n):
            a = self.k * (target - self.x) - c * self.v
            self.v += a * h
            self.x += self.v * h
        return self.x


def grounding_shadow(lift_px=0.0, lying=0.0, press=0.0):
    """Shared shadow model -> (scale_x, scale_y, amount).

    lift: px above ground plane; lying: 0..1 trunk-tip factor;
    press: 0..1 squash press. Grounded = wide/dark, airborne =
    small/pale, lying = stretched along the body."""
    lying = min(1.0, max(0.0, lying))
    if lying > 0:
        return (1.30 + 1.25 * lying, 0.90 + 0.40 * lying, 0.98)
    air = max(0.0, lift_px) / 460.0  # frac of actor height
    base = max(0.12, min(1.70, 1.22 - air * 5.2 + press * 1.6))
    return (base, base * (1.0 - min(0.65, air * 2.2)),
            max(0.05, min(1.0, 1.0 - air * 5.8 + press * 0.6)))


# v16 deforming rig: volume-preserving mesh-warp approximation.
# Stretch along a bone is paid for across it (sx*sy ~= 1), and
# angular velocity shears the part (Synfig skew_angle) so limbs
# bend/warp instead of rotating as rigid cutouts.
LIMB_PARTS = ("upperArmL","lowerArmL","handL","upperArmR","lowerArmR","handR",
              "upperLegL","lowerLegL","footL","upperLegR","lowerLegR","footR",
              "frontUpperL","frontLowerL","pawL","frontUpperR","frontLowerR","pawR",
              "hindLegL","hindPawL","hindLegR","hindPawR","earL","earR","tail")

def volume_scale(stretch):
    stretch=max(0.72,min(1.28,float(stretch)))
    return (1.0/stretch, stretch)

def deform_pose(pose, prev_angles, prev_dy, dt, char):
    """Add part_scale/part_skew warp from joint velocity + weight."""
    if dt<=0 or prev_angles is None:
        pose.setdefault("part_skew",{}); return pose
    ps=dict(pose.get("part_scale",{})); skew={}
    for part in LIMB_PARTS:
        if part not in pose["angles"]: continue
        vel=(pose["angles"][part]-prev_angles.get(part,pose["angles"][part]))/dt
        stretch=1.0+min(0.17,abs(vel)/1500.0)
        # deep bend compresses the lower segment (flesh bunching)
        if part.startswith(("lower","frontLower")) and abs(pose["angles"][part])>62:
            stretch*=0.94
        vx,vy=volume_scale(stretch)
        ox,oy=ps.get(part,(1.0,1.0))
        # fall sprawl scale (>1.4) is authored length, keep it
        ps[part]=(ox*vx,oy*vy) if ox<1.4 else (ox,oy)
        skew[part]=max(-15.0,min(15.0,-vel*0.038))
    trunk=SPINE.get(char,"torso")
    tvel=(pose["angles"].get(trunk,0)-prev_angles.get(trunk,0))/dt
    dyvel=(pose["dy"]-prev_dy)/dt
    press=max(-1.0,min(1.0,dyvel*2.6))  # falling/crouching >0
    # torso volume squash: shorter+wider under weight, longer+thinner airborne
    tsy=1.0-0.11*press; tsx=1.0/max(0.7,tsy)
    ox,oy=ps.get(trunk,(1.0,1.0)); ps[trunk]=(ox*tsx,oy*tsy)
    skew[trunk]=max(-11.0,min(11.0,tvel*0.022))
    # head counter-deforms (keeps face readable while body squashes)
    hsy=1.0+0.05*press; hsx=1.0/hsy
    ox,oy=ps.get("head",(1.0,1.0)); ps["head"]=(ox*hsx,oy*hsy)
    hvel=(pose["angles"].get("head",0)-prev_angles.get("head",0))/dt
    skew["head"]=max(-9.0,min(9.0,-hvel*0.025))
    pose["part_scale"]=ps; pose["part_skew"]=skew
    return pose

def validate_prop_entry_speed(prop, frames_props, fps=24, max_px=34.0):
    """Entry must travel, not teleport: cap px/frame while visible."""
    if str(prop.get("desc","")).startswith("shadow"): return []
    prev=None; since=None
    for i,(x,y,_s,amount,_a,state) in enumerate(frames_props):
        if amount>0 and since is None: since=i
        if amount>0 and prev is not None and prev[2]>0 and since is not None and i-since<=int(fps*0.75):
            d=math.hypot(x-prev[0],y-prev[1])
            if d>max_px and state!="attached":
                return [f"{prop.get('desc','prop')}: entry/teleport {d:.0f}px/frame > {max_px:.0f}"]
        prev=(x,y,amount)
    return []

def validate_fall_planted(frames, actors):
    """Arif fall: both hands planted near ground plane, spread apart."""
    errs=[]
    for ai,actor in enumerate(actors):
        if actor.get("char")!="arif": continue
        for seg in actor.get("segments",[]):
            if seg.get("motion")!="fall": continue
            t0=float(seg["start"])+1.5; t1=float(seg["end"])-0.4
            for f in frames:
                if t0<=f["t"]<=t1:
                    _p,world,_s,_sx=f["actors"][ai]
                    hl,hr=world["handL"][0],world["handR"][0]
                    if not (590<=hl[1]<=700 and 590<=hr[1]<=700):
                        errs.append(f"fall hands not planted t={f['t']:.2f} y={hl[1]:.0f}/{hr[1]:.0f}"); break
                    if abs(hl[0]-hr[0])<110:
                        errs.append(f"fall hands not spread t={f['t']:.2f}"); break
    return errs

# --- prop lifecycle ---------------------------------------------------
STATES = ("hidden", "trajectory", "attached", "resting")
LEGAL = {
    "hidden": {"hidden", "trajectory", "resting", "attached"},
    "trajectory": {"trajectory", "attached", "resting", "hidden"},
    "attached": {"attached", "trajectory", "resting"},
    "resting": {"resting", "trajectory", "attached", "hidden"},
}


def prop_lifecycle(prop, t, duration):
    """Declared lifecycle if present, else derived from legacy keys.

    Spec: "lifecycle": [[t, state], ...] sorted; state holds until next.
    Legacy: visible window + attach window + path end => resting."""
    lc = prop.get("lifecycle")
    if lc:
        state = "hidden"
        for ts, st in sorted((float(a), b) for a, b in lc):
            if t >= ts:
                state = st
        return state
    vis = prop.get("visible")
    if vis and not (float(vis[0]) <= t < float(vis[1])):
        return "hidden"
    attach = prop.get("attach")
    if attach and float(attach.get("from", 0)) <= t < float(
            attach.get("to", duration + 1)):
        return "attached"
    path = prop.get("path")
    if path and t < float(sorted(path)[-1][0]):
        return "trajectory"
    return "resting"


def validate_lifecycle(prop, duration, fps=24):
    """Return list of errors: illegal transitions / visible flicker."""
    errors, prev, toggles = [], None, 0
    steps = int(duration * fps) + 1
    for i in range(steps):
        t = i / fps
        st = prop_lifecycle(prop, t, duration)
        if prev is not None and st != prev:
            if st not in LEGAL.get(prev, set()):
                errors.append(f"{prop.get('desc','prop')}: {prev}->{st} "
                              f"at {t:.2f}s illegal")
            if (prev == "hidden") != (st == "hidden"):
                toggles += 1
        prev = st
    if toggles > 2:
        errors.append(f"{prop.get('desc','prop')}: visibility toggles "
                      f"{toggles}x (flicker)")
    return errors


def validate_prop_spawn(prop, frames_props, width, height):
    """Phase 3 strict spawn: a prop may only BECOME visible fully
    offscreen (or attached to a hand). On-screen pop-in fails bake.
    Shadows are exempt (they fade with their owner)."""
    if str(prop.get("desc", "")).startswith("shadow"):
        return []
    w = float(prop.get("w", 56)); h = float(prop.get("h", w))
    prev_amount = 0.0
    for x, y, _sc, amount, _ang, state in frames_props:
        if amount > 0 and prev_amount == 0 and state != "attached":
            off = (x + w / 2 <= 0 or x - w / 2 >= width
                   or y + h / 2 <= 0 or y - h / 2 >= height)
            if not off:
                return [f"{prop.get('desc','prop')}: spawns on-screen "
                        f"at ({x:.0f},{y:.0f}) state={state}"]
        prev_amount = amount
    return []


def validate_mouth_gating(actor, faces, times):
    """Phase 3 mouth gating: talk mouths only inside the actor's
    declared speaking windows; a listener never mouths the line."""
    windows = actor.get("speaking") or []
    if not windows:
        return []
    errs = []
    for t, expr in zip(times, faces):
        if expr in TALK_EXPRS and not any(
                float(a) <= t < float(b) for a, b in windows):
            errs.append(f"{actor.get('char')}: talk mouth at {t:.2f}s "
                        f"outside speaking window")
            break
    return errs


def look_target_turn(actor_x, target_x, strength=0.65):
    """Head-turn -1..1 toward a target x (acting beat lookTarget)."""
    dx = target_x - actor_x
    return max(-1.0, min(1.0, dx / 420.0)) * strength


class BakedSceneTimeline:
    """Sequential bake of a Scene (duck-typed, see generate.Scene).

    frames[i] = {"t", "actors": [(pose, world, scale, sx), ...],
                 "props": [(x,y,scale,amount,angle,state), ...],
                 "faces": [expr|None, ...]}
    Springs replace the hand-tuned lead/lag in actor_pose: the raw pose
    is the target, spring state carries velocity across frames, so
    segment cuts inherit momentum instead of snapping."""

    def __init__(self, scene):
        self.scene = scene
        self.times = []
        t = 0.0
        step = 1.0 / scene.fps
        while t < scene.duration - 1e-9:
            self.times.append(round(t, 4))
            t += step
        self.times.append(scene.duration)
        self.frames = []
        self.errors = []

    def bake(self):
        from . import rig as rig_mod
        scene = self.scene
        actors = scene.spec.get("actors", [])
        props = scene.spec.get("props", [])
        for prop in props:
            self.errors += validate_lifecycle(prop, scene.duration,
                                              scene.fps)
        springs = [dict() for _ in actors]
        lag_springs = [dict() for _ in actors]  # hair / shirt-hem lag
        # Phase 3 hit-stop frames per actor (2-frame freeze at impact)
        hitstop = [set() for _ in actors]
        impacts = [[] for _ in actors]
        for ai, actor in enumerate(actors):
            for seg in actor.get("segments", []):
                off = IMPACT_AT.get(seg["motion"])
                if off is None:
                    continue
                ti = int(round((float(seg["start"]) + off) * scene.fps))
                if 0 < ti < len(self.times):
                    hitstop[ai].update({ti, ti + 1})
                    impacts[ai].append(ti)
        prev_poses = [None] * len(actors)
        prev_angles=[None]*len(actors); prev_dys=[0.0]*len(actors)
        prev_t = None
        actor_frames = [[] for _ in actors]  # for prop attach/shadow
        raw_frames = []
        for t in self.times:
            dt = 0.0 if prev_t is None else t - prev_t
            frame_idx = len(raw_frames)
            frame_actors = []
            for ai, actor in enumerate(actors):
                pose = scene.actor_pose(actor, t)
                pose = copy.deepcopy(pose)
                # spring-drive 2-seg limbs + spine + head toward target
                trunk = SPINE.get(actor["char"])
                driven = dict(SPRING_JOINTS)
                if trunk:
                    driven[trunk] = (None, 60.0, 0.75)
                    driven["head"] = (trunk, 80.0, 0.65)
                for joint, (_parent, k, zeta) in driven.items():
                    if joint not in pose["angles"]:
                        continue
                    target = pose["angles"][joint]
                    sp = springs[ai].get(joint)
                    if sp is None:
                        sp = springs[ai][joint] = DampedSpring(k, zeta,
                                                               target)
                    elif dt > 0:
                        # blend spring output with target: springs add
                        # lag/overshoot, target keeps the authored pose
                        # v14: secondary joints mostly spring (visible lag),
                        # primary limbs keep authored pose
                        w = 0.90 if joint in ("earL", "earR", "tail",
                                              "handL", "handR", "pawL",
                                              "pawR", "footL", "footR") else 0.45
                        pose["angles"][joint] = (
                            (1 - w) * target + w * sp.step(target, dt))
                # acting lookTarget: solve head turn from target actor
                lt = actor.get("look_target")
                if lt is not None and actors:
                    ti = int(lt.get("actor", 1 - ai)) if isinstance(
                        lt, dict) else int(lt)
                    if 0 <= ti < len(actors):
                        # target root incl. its dx at this t (raw pose)
                        tpose = scene._actor_pose_raw(actors[ti], t)
                        tx = float(actors[ti]["x"]) + tpose["dx"] * float(
                            actors[ti]["height"])
                        ax = float(actor["x"]) + pose["dx"] * float(
                            actor["height"])
                        want = look_target_turn(ax, tx)
                        cur = pose.get("head_turn", 0.0)
                        pose["head_turn"] = 0.5 * cur + 0.5 * want
                # Phase 3 hair/hem secondary lag: spring follows the
                # head/trunk angle; lag = spring - target drives a
                # trailing scale/offset in the renderer (generate.py)
                for key, joint, k, zeta in (
                        ("hair_lag", "head", 38.0, 0.40),
                        ("hem_lag", trunk or "head", 34.0, 0.45)):
                    target = pose["angles"].get(joint, 0.0)
                    sp = lag_springs[ai].get(key)
                    if sp is None:
                        sp = lag_springs[ai][key] = DampedSpring(
                            k, zeta, target)
                    pose[key] = (sp.step(target, dt) - target) if dt else 0.0
                # Phase 3 hit-stop + weight settle
                if frame_idx in hitstop[ai] and prev_poses[ai] is not None:
                    keep = {k2: pose.get(k2) for k2 in
                            ("head_turn", "hair_lag", "hem_lag")}
                    pose = copy.deepcopy(prev_poses[ai])
                    pose.update(keep)
                else:
                    for imp in impacts[ai]:
                        # v14 anticipation: crouch/squash 4f before impact
                        d0 = imp - frame_idx
                        if 1 <= d0 <= 4:
                            u0 = (5 - d0) / 4.0
                            pose["dy"] += 0.014 * u0
                            pose["sy"] *= 1 - 0.035 * u0
                            pose["sx"] *= 1 + 0.028 * u0
                        d = frame_idx - imp
                        if 2 <= d <= 8:  # weight settle after hit-stop
                            u = (d - 2) / 6.0
                            settle = math.sin(math.pi * u) * (1 - u)
                            pose["dy"] += 0.018 * settle
                            pose["sy"] *= 1 - 0.045 * settle
                            pose["sx"] *= 1 + 0.035 * settle  # volume
                deform_pose(pose, prev_angles[ai], prev_dys[ai], dt, actor["char"])
                prev_angles[ai]=dict(pose["angles"]); prev_dys[ai]=pose["dy"]
                prev_poses[ai] = copy.deepcopy(pose)
                height = float(actor["height"])
                info = rig_mod.rig(actor["char"], actor.get("parts", "v1"))
                scale = height / info["size"][1]
                root = (float(actor["x"]) + pose["dx"] * height,
                        float(actor["y"]) + pose["dy"] * height)
                sx = pose["sx"] * (-1 if actor.get("mirror") else 1)
                world = rig_mod.fk(actor["char"], pose["angles"], root,
                                   scale, scale_x=sx,
                                   variant=actor.get("parts", "v1"))
                frame_actors.append((pose, world, scale, sx))
                actor_frames[ai].append(frame_actors[-1])
            raw_frames.append(frame_actors)
            prev_t = t
        for ti, t in enumerate(self.times):
            frame_props = []
            for prop in props:
                x, y, pscale, amount, angle = scene.prop_state(
                    prop, t, actor_frames, ti)
                state = prop_lifecycle(prop, t, scene.duration)
                if state == "hidden":
                    amount = 0.0
                frame_props.append((x, y, pscale, amount, angle, state))
            self.frames.append({
                "t": t,
                "actors": raw_frames[ti],
                "props": frame_props,
                "faces": [scene.face_at(a, t) for a in actors],
            })
        for pi, prop in enumerate(props):
            self.errors += validate_prop_spawn(
                prop, [f["props"][pi] for f in self.frames],
                scene.width, scene.height)
            self.errors += validate_prop_entry_speed(
                prop, [f["props"][pi] for f in self.frames], scene.fps)
        self.errors += validate_fall_planted(self.frames, actors)
        for ai, actor in enumerate(actors):
            self.errors += validate_mouth_gating(
                actor, [f["faces"][ai] for f in self.frames], self.times)
        return self

    def actor_frames(self):
        """Per-actor frame list in generate.to_sif's expected shape."""
        n = len(self.scene.spec.get("actors", []))
        return [[f["actors"][ai] for f in self.frames] for ai in range(n)]

    def to_json(self):
        """Serializable baked timeline (Remotion/validator single source)."""
        out = {"version": "baked-v16", "fps": self.scene.fps,
               "duration": self.scene.duration, "errors": self.errors,
               "frames": []}
        for f in self.frames:
            out["frames"].append({
                "t": f["t"], "faces": f["faces"],
                "actors": [{"dx": round(p["dx"], 4),
                            "dy": round(p["dy"], 4),
                            "head_turn": round(p.get("head_turn", 0), 3),
                            "part_skew": {k: round(v,2) for k,v in p.get("part_skew",{}).items()},
                            "part_scale": {k: [round(v[0],3),round(v[1],3)] for k,v in p.get("part_scale",{}).items()},
                            "angles": {k: round(v, 2) for k, v in
                                       p["angles"].items()},
                            "joints": {k: [round(v[0][0], 1),
                                           round(v[0][1], 1)]
                                       for k, v in w.items()}}
                           for p, w, _s, _sx in f["actors"]],
                "props": [{"x": round(x, 1), "y": round(y, 1),
                           "amount": round(a, 3), "angle": round(ang, 2),
                           "state": st}
                          for x, y, _sc, a, ang, st in f["props"]],
            })
        return out
