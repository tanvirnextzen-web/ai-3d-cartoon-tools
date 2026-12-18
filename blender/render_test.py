"""render_test.py — plan step 1.4: 5 s Puchu test clip + speed report.

Puchu walks in from screen-left with real ground travel (foot speed matched to
body speed, no walk-in-place), slows, turns to camera (head and eyes lead),
blinks, goes happy and waves his front-right paw. Tail swishes throughout.

Outputs (default renders/puchu_test/):
  frames/f_0001.png ...   rendered frames (resumable: existing frames are skipped)
  puchu_test.mp4          H.264 720x1280 24fps
  strip.png               every 12th frame side by side (frame-check strip)
  report.json / report.md seconds-per-frame, machine, settings

Run (Home PC / InstaBox — NOT the coding laptop):
  blender -b --factory-startup --offline-mode --python-exit-code 1 \
      -P blender/render_test.py -- --out renders/puchu_test
Options after '--':
  --out DIR          output folder
  --samples N        Eevee TAA samples (default 16)
  --percent P        resolution scale %, e.g. 50 for a quick speed probe
  --frames A-B       render only this frame range (default 1-120)
  --save-blend PATH  also save the animated scene as .blend for inspection
  --no-video         skip the ffmpeg mp4 / strip step
"""
import json
import math
import os
import platform
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

import common as C  # noqa: E402
import puchu_model as P  # noqa: E402

FPS = C.FPS
DURATION = 5.0
N_FRAMES = int(DURATION * FPS)          # 120

# walk cycle
STRIDE_T = P.GAIT_T                     # seconds per full stride cycle (chibi 0.70)
SWING = math.radians(P.GAIT_A)          # upper-leg swing amplitude
HIP_TO_GROUND = P.HIP_Z                 # chibi 0.42, anatomy 0.58
WALK_SPEED = HIP_TO_GROUND * SWING * 4 / STRIDE_T   # foot speed in stance ~0.92 u/s
WALK_FULL_UNTIL = 1.75                  # s at full speed, then ease to a stop
WALK_STOP_AT = 2.10


# --------------------------------------------------------------------------
# small curve helpers
# --------------------------------------------------------------------------
def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ramp(t, t0, t1):
    return ease((t - t0) / (t1 - t0)) if t1 > t0 else float(t >= t1)


def pulse(t, t0, t1, rise=0.08):
    """0 -> 1 -> 0 between t0 and t1 with eased edges."""
    return min(ramp(t, t0, t0 + rise), 1.0 - ramp(t, t1 - rise, t1))


def walk_speed_factor(t):
    if t <= WALK_FULL_UNTIL:
        return 1.0
    return 1.0 - ramp(t, WALK_FULL_UNTIL, WALK_STOP_AT)


def plan_travel():
    """Integrate root x so the walk ends at x=0 (centre). Returns per-frame x."""
    dt = 1.0 / FPS
    xs, x = [], 0.0
    for f in range(N_FRAMES):
        xs.append(x)
        x += WALK_SPEED * walk_speed_factor(f * dt) * dt
    end = xs[-1]
    return [v - end for v in xs]


# --------------------------------------------------------------------------
# animation
# --------------------------------------------------------------------------
def key_bone(pb, frame, rot=None, loc=None):
    if rot is not None:
        pb.rotation_euler = rot
        pb.keyframe_insert('rotation_euler', frame=frame)
    if loc is not None:
        pb.location = loc
        pb.keyframe_insert('location', frame=frame)


def key_prop(rig, name, value, frame):
    rig[name] = float(value)
    rig.keyframe_insert(f'["{name}"]', frame=frame)


def animate(rig):
    """Keyframe every frame procedurally (exact, no interpolation surprises).

    Bone conventions (puchu_model): every bone's local X = world X at rest.
      legs/shins rotation.x  + = swing backwards (tip towards the tail)
      body location[1]       = vertical (body bone points up)
      body rotation.x        + = lean forward
      head rotation.y        = yaw (+ turns towards Puchu's left)
      head rotation.z        = head tilt
      tail rotation.z        = side-to-side sway
    """
    pb = rig.pose.bones
    xs = plan_travel()
    phase = 0.0
    omega = 2 * math.pi / STRIDE_T
    dt = 1.0 / FPS

    for i in range(N_FRAMES):
        f = i + 1
        t = i * dt

        # ---- root: travel along +X facing +X, then turn to camera ------------
        turn = ramp(t, 2.00, 2.55)
        rig.location = (xs[i], 0.0, 0.0)
        rig.rotation_euler = (0.0, 0.0, math.radians(90.0) * (1.0 - turn))
        rig.keyframe_insert('location', frame=f)
        rig.keyframe_insert('rotation_euler', frame=f)

        # ---- legs: diagonal-pair walk; little steps while turning ------------
        s_walk = walk_speed_factor(t)
        s_turn = 0.35 * pulse(t, 1.95, 2.65, rise=0.15)
        s = max(s_walk, s_turn)
        phase += omega * dt * (1.0 if s_walk > 0.01 else 1.3)
        wave_on = ramp(t, 2.90, 3.15) * (1.0 - ramp(t, 4.45, 4.75))
        for leg, off in (('FL', 0.0), ('BR', 0.0), ('FR', math.pi), ('BL', math.pi)):
            a = SWING * s * math.sin(phase + off)
            lift = math.radians(48) * s * max(0.0, -math.cos(phase + off))
            up, lo = a, lift
            if leg == 'FR' and wave_on > 0:
                # happy "hi" wave: paw raised up and out beside the cheek (clear of the
                # big head), swinging side to side with a little paw curl.
                # rotation z + = leg tip swings out to Puchu's right (-X), see bone axes.
                osc = math.sin(2 * math.pi * 2.2 * (t - 3.15)) if t > 3.15 else 0.0
                osc *= ramp(t, 3.10, 3.30)
                up = (1 - wave_on) * a + wave_on * math.radians(-20)
                side = wave_on * math.radians(130) + math.radians(14) * osc
                lo = (1 - wave_on) * lift + wave_on * math.radians(-35 - 12 * osc)
                key_bone(pb['leg_FR'], f, rot=(up, 0.0, side))
                key_bone(pb['shin_FR'], f, rot=(lo, 0.0, 0.0))
                continue
            key_bone(pb[f'leg_{leg}'], f, rot=(up, 0.0, 0.0))
            key_bone(pb[f'shin_{leg}'], f, rot=(lo, 0.0, 0.0))

        # ---- body: bob with the stride, lean back + shift while waving --------
        bob = 0.012 * s * math.cos(2 * phase)
        key_bone(pb['body'], f,
                 rot=(math.radians(-5) * wave_on, math.radians(3) * wave_on,
                      math.radians(1.5) * s * math.sin(phase) - math.radians(4) * wave_on),
                 loc=(0.0, bob + 0.01 * wave_on, 0.0))

        # ---- head: counter-bob, leads the turn, cute tilt while waving -------
        # cartoon "cheat": while walking in profile the head is turned ~22 deg towards
        # the camera so the face reads (pure profile hides it behind the big head)
        cheat = math.radians(-22) * (1.0 - ramp(t, 1.9, 2.6))
        lead = cheat + math.radians(-38) * pulse(t, 1.95, 2.62, rise=0.18)
        tilt = math.radians(9) * ramp(t, 2.85, 3.2) * (1 - ramp(t, 4.6, 4.95))
        nod = math.radians(-2.5) * s * math.cos(2 * phase) - math.radians(4) * ramp(t, 2.5, 2.8)
        key_bone(pb['head'], f, rot=(nod, lead, tilt))

        # ---- ears: perk up when he sees the camera ----------------------------
        perk = math.radians(-6) * pulse(t, 2.45, 3.0, rise=0.1)
        for side in 'LR':
            key_bone(pb[f'ear_{side}'], f, rot=(perk, 0.0, 0.0))

        # ---- tail: S-wave sway, livelier when happy ---------------------------
        happy = ramp(t, 2.45, 2.80)
        freq = 1.1 + 0.9 * happy
        amp = math.radians(10 + 8 * happy)
        for k in range(4):
            sway = amp * math.sin(2 * math.pi * freq * t - 0.7 * k)
            lift_t = math.radians(-4) * happy + math.radians(2) * math.sin(2 * math.pi * 0.5 * t - k)
            key_bone(pb[f'tail_{k + 1}'], f, rot=(lift_t, 0.0, sway))

        # ---- face: eyes lead the turn, blink, happy ---------------------------
        look_x = -0.8 * pulse(t, 1.98, 2.50, rise=0.10) - 0.25 * (1.0 - ramp(t, 1.9, 2.4))
        key_prop(rig, 'look_x', look_x, f)
        key_prop(rig, 'look_z', 0.0, f)   # eye contact with the camera (0.15 looked over it)
        blink = max(pulse(t, 2.62, 2.80, rise=0.07), pulse(t, 4.80, 4.96, rise=0.06),
                    pulse(t, 0.90, 1.05, rise=0.06))
        key_prop(rig, 'blink', blink, f)
        key_prop(rig, 'happy', happy, f)
        key_prop(rig, 'mouth_B', 0.6 * pulse(t, 3.2, 3.7, rise=0.08), f)   # little "hi"
        for name in ('sad', 'scared', 'surprised'):
            key_prop(rig, name, 0.0, f)


def animate_camera(cam):
    """Wide at the start and trucking with Puchu (he is in frame from frame 1),
    pushing in to the medium shot as he turns to camera. Pure truck (no pan), so
    the ground and horizon don't skew."""
    xs = plan_travel()
    x0 = cam.location.x
    for i in range(N_FRAMES):
        f, t = i + 1, i / FPS
        cam.location.x = x0 + 0.6 * xs[i]
        cam.keyframe_insert('location', index=0, frame=f)
        cam.data.lens = 36 + (50 - 36) * ramp(t, 1.5, 2.7)
        cam.data.keyframe_insert('lens', frame=f)


# --------------------------------------------------------------------------
# output
# --------------------------------------------------------------------------
def ffmpeg(*args):
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *args], check=True)


def make_video(frames_dir, out_dir):
    mp4 = os.path.join(out_dir, 'puchu_test.mp4')
    ffmpeg('-framerate', str(FPS), '-i', os.path.join(frames_dir, 'f_%04d.png'),
           '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-movflags', '+faststart', mp4)
    strip = os.path.join(out_dir, 'strip.png')
    ffmpeg('-i', mp4, '-vf', "select='not(mod(n\\,12))',scale=216:384,tile=10x1",
           '-frames:v', '1', strip)
    return mp4, strip


def opt(args, name, default=None):
    return args[args.index(name) + 1] if name in args else default


def main():
    args = C.script_args()
    out_dir = os.path.abspath(opt(args, '--out', 'renders/puchu_test'))
    samples = int(opt(args, '--samples', 16))
    percent = int(opt(args, '--percent', 100))
    a, b = (int(x) for x in opt(args, '--frames', f'1-{N_FRAMES}').split('-'))
    frames_dir = os.path.join(out_dir, 'frames')

    t_setup = time.perf_counter()
    C.reset_scene()
    scene = C.setup_render(*C.VERTICAL, samples=samples, percent=percent)
    samples, percent = scene.eevee.taa_render_samples, scene.render.resolution_percentage  # after preset
    scene.frame_start, scene.frame_end = 1, N_FRAMES
    C.setup_world()
    C.add_lights()
    C.add_ground()
    lift = P.VIEW_TGT.z - 0.62             # anatomy build stands taller
    cam = C.add_camera(location=(0.0, -3.6 - 1.2 * lift, 0.85 + lift), target=(0.0, 0.0, 0.62 + lift),
                       lens=50)
    rig = P.build_puchu()
    animate(rig)
    animate_camera(cam)
    setup_s = time.perf_counter() - t_setup
    if opt(args, '--save-blend'):
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(opt(args, '--save-blend')))

    t0 = time.perf_counter()
    times = C.render_frames(frames_dir, a, b)
    wall = time.perf_counter() - t0

    video = strip = None
    if '--no-video' not in args and shutil.which('ffmpeg'):
        have_all = all(os.path.exists(os.path.join(frames_dir, f'f_{f:04d}.png'))
                       for f in range(1, N_FRAMES + 1))
        if have_all:
            video, strip = make_video(frames_dir, out_dir)

    vals = sorted(times.values())
    # first frame includes shader compilation: report it separately
    steady = [times[f] for f in sorted(times)][1:] or vals
    report = {
        'blender': bpy.app.version_string,
        'engine': scene.render.engine,
        'gpu': C.gpu_name(),
        'cpu': platform.processor() or platform.machine(),
        'host': platform.node(),
        'resolution': [scene.render.resolution_x * percent // 100,
                       scene.render.resolution_y * percent // 100],
        'samples': samples, 'quality': C.QUALITY, 'style': C.STYLE, 'puchu_build': P.BUILD,
        'frames_rendered': len(times),
        'frame_range': [a, b],
        'setup_seconds': round(setup_s, 2),
        'first_frame_seconds': round(times[min(times)], 2) if times else None,
        'sec_per_frame_mean_steady': round(sum(steady) / len(steady), 3) if steady else None,
        'sec_per_frame_min': round(vals[0], 3) if vals else None,
        'sec_per_frame_max': round(vals[-1], 3) if vals else None,
        'render_wall_seconds': round(wall, 1),
        'est_seconds_for_50s_episode': round(sum(steady) / len(steady) * 50 * FPS)
        if steady else None,
        'video': video, 'strip': strip,
        'per_frame': {str(k): round(v, 3) for k, v in sorted(times.items())},
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, 'report.json'), 'w', encoding='utf-8') as fh:
        json.dump(report, fh, indent=2)
    md = [f'# Puchu 5s test ({P.BUILD}) — render report', '',
          f'- Blender {report["blender"]} / {report["engine"]} / GPU: {report["gpu"]}',
          f'- Host: {report["host"]} ({report["cpu"]})',
          f'- {report["resolution"][0]}x{report["resolution"][1]}, {samples} samples, '
          f'frames {a}-{b} ({len(times)} rendered this run)',
          f'- Setup (build + keyframes): {report["setup_seconds"]} s',
          f'- First frame (shader compile): {report["first_frame_seconds"]} s',
          f'- **Seconds per frame (steady mean): {report["sec_per_frame_mean_steady"]}** '
          f'(min {report["sec_per_frame_min"]}, max {report["sec_per_frame_max"]})',
          f'- Estimated 50 s episode (1200 frames): {report["est_seconds_for_50s_episode"]} s',
          f'- Video: {video}', f'- Strip: {strip}']
    with open(os.path.join(out_dir, 'report.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(md) + '\n')
    print('[render_test] ' + ' | '.join(md[2:8]))


if __name__ == '__main__':
    main()
