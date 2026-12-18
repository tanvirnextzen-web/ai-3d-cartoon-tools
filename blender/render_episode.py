"""render_episode.py — render an episode timeline shot by shot (plan 3.2).

Resumable: frames already on disk are skipped, so a stopped run (power cut,
"stop means stop") continues where it left off. Writes progress + ETA to
render.log after every frame.

    blender -b --factory-startup --offline-mode --python-exit-code 1 \
        -P blender/render_episode.py -- --timeline <timeline.json> \
        --aspect vertical --out <dir> [--samples 16] [--percent 100] \
        [--shots 0-3] [--qc-tracks] [--save-blend] [--no-video]

Output in <dir>:
  frames/f_00001.png ...  video_only.mp4 (no audio; the pipeline muxes audio + subs)
  render.log  render_report.json  qc_tracks.json (with --qc-tracks)
Main route: Home PC / InstaBox (Eevee). Not on the coding laptop, and never
regular production on Kaggle.
"""
import json
import os
import platform
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

import animate  # noqa: E402
import common as C  # noqa: E402


def opt(args, name, default=None):
    return args[args.index(name) + 1] if name in args else default


def fmt(sec):
    sec = int(sec)
    return f'{sec // 3600:d}:{sec % 3600 // 60:02d}:{sec % 60:02d}'


def main():
    args = C.script_args()
    tl_path = os.path.abspath(opt(args, '--timeline'))
    aspect = opt(args, '--aspect', 'vertical')
    out = os.path.abspath(opt(args, '--out', os.path.join(os.path.dirname(tl_path), aspect)))
    samples = int(opt(args, '--samples', 16))
    percent = int(opt(args, '--percent', 100))
    frames_dir = os.path.join(out, 'frames')
    os.makedirs(frames_dir, exist_ok=True)
    log_path = os.path.join(out, 'render.log')

    def log(msg):
        line = time.strftime('%Y-%m-%d %H:%M:%S ') + msg
        print(line, flush=True)
        with open(log_path, 'a', encoding='utf-8') as fh:
            fh.write(line + '\n')

    t0 = time.perf_counter()
    info = animate.build_from_timeline(tl_path, aspect, samples=samples, percent=percent)
    n = info['frames']
    stats = C.scene_stats()
    log(f'built scene: {n} frames, {len(info["actors"])} actors, aspect {aspect}, '
        f'mood {info.get("mood", "day")}, {stats["polygons"]} polygons in {stats["mesh_objects"]} meshes '
        f'(density {stats["density"]}), setup {time.perf_counter() - t0:.1f}s')
    if '--save-blend' in args:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, 'episode.blend'))
    if '--qc-tracks' in args:
        animate.qc_tracks(info, os.path.join(out, 'qc_tracks.json'))
        log('wrote qc_tracks.json')

    shots = sorted(info['timeline']['shots'], key=lambda s: s['start'])
    sel = opt(args, '--shots')
    if sel:
        a, b = (int(x) for x in sel.split('-')) if '-' in sel else (int(sel), int(sel))
        shots = shots[a:b + 1]
    todo = []
    for s in shots:
        f0 = int(round(s['start'] * C.FPS)) + 1
        f1 = min(n, int(round((s['start'] + s['duration']) * C.FPS)))
        todo += [(f, s) for f in range(f0, f1 + 1)]
    todo = sorted({f: s for f, s in todo}.items())
    pending = [(f, s) for f, s in todo if not C.frame_ok(os.path.join(frames_dir, f'f_{f:05d}.png'))]
    log(f'{len(todo)} frames selected, {len(todo) - len(pending)} already done, {len(pending)} to render')

    scene = info['scene']
    times = []
    shot_of = dict(pending)

    def on_frame(f, dt):
        times.append(dt)
        recent = times[-20:]
        steady = recent[1:] or recent
        eta = sum(steady) / len(steady) * (len(pending) - len(times))
        s = shot_of.get(f, {})
        log(f'frame {f}/{n} shot@{s.get("start", 0):.2f}s {s.get("type", "")} {dt:.2f}s '
            f'| {len(times)}/{len(pending)} | ETA {fmt(eta)}')
    # contiguous frames render as one animation job each (faster than a still per frame)
    C.render_frame_list([f for f, _ in pending], frames_dir, 'f_', 5, on_frame=on_frame)

    video = None
    all_done = all(C.frame_ok(os.path.join(frames_dir, f'f_{f:05d}.png')) for f in range(1, n + 1))
    if all_done and '--no-video' not in args and shutil.which('ffmpeg'):
        video = os.path.join(out, 'video_only.mp4')
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-framerate', str(C.FPS),
                        '-i', os.path.join(frames_dir, 'f_%05d.png'), '-c:v', 'libx264',
                        '-pix_fmt', 'yuv420p', '-crf', '17', '-movflags', '+faststart', video],
                       check=True)
        log(f'encoded {video}')
    steady = times[1:] or times
    report = {
        'timeline': tl_path, 'aspect': aspect, 'frames_total': n,
        'frames_rendered_this_run': len(times), 'all_frames_done': all_done,
        'sec_per_frame_mean': round(sum(steady) / len(steady), 3) if steady else None,
        'first_frame_seconds': round(times[0], 2) if times else None,
        'wall_seconds': round(time.perf_counter() - t0, 1),
        'samples': scene.eevee.taa_render_samples, 'percent': scene.render.resolution_percentage,
        'quality': C.QUALITY, 'style': C.STYLE, 'mood': info.get('mood', 'day'), **stats,
        'blender': bpy.app.version_string, 'engine': scene.render.engine, 'gpu': C.gpu_name(),
        'host': platform.node(), 'video_only': video,
    }
    with open(os.path.join(out, 'render_report.json'), 'w', encoding='utf-8') as fh:
        json.dump(report, fh, indent=2)
    log(f'done: {json.dumps({k: report[k] for k in ("frames_rendered_this_run", "sec_per_frame_mean", "wall_seconds", "all_frames_done")})}')


if __name__ == '__main__':
    main()
