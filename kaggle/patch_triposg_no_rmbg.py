"""patch_triposg_no_rmbg.py: stop TripoSG from downloading or loading BRIA RMBG-1.4.

    python kaggle/patch_triposg_no_rmbg.py /content/TripoSG

RMBG-1.4 is licensed for non-commercial use only. With an RGBA input from prep_rgba.py
TripoSG never calls it, but its script still downloads and loads it. This edits the
LOCAL clone (in the Colab/Kaggle session, never committed anywhere):
  - the RMBG weight download line  -> skipped
  - the RMBG model load            -> rmbg_net = None
  - calls on the model alone on a line (rmbg_net.eval(), rmbg_net.to(...)) -> skipped
Safe to run again on an already patched clone.
If an input picture has no usable alpha, TripoSG then fails loudly instead of quietly
using RMBG: fix the picture with prep_rgba.py. Stops with an error if TripoSG changed
and the lines are not found, so nothing is half-patched.
"""
import os
import py_compile
import re
import sys


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else '.'
    path = os.path.join(root, 'scripts', 'inference_triposg.py')
    src = open(path, encoding='utf-8').read()
    done_load = 'rmbg_net = None  # RMBG disabled' in src
    out, load, dl, calls = [], 0, 0, 0
    for line in src.splitlines(keepends=True):
        ind = re.match(r'\s*', line).group(0)
        whole = line.count('(') == line.count(')')     # a one-line statement only
        if 'BriaRMBG.from_pretrained' in line and '=' in line and whole:
            out.append(f'{ind}rmbg_net = None  # RMBG disabled (non-commercial licence)\n')
            load += 1
        elif 'snapshot_download' in line and 'RMBG' in line and whole:
            out.append(f'{ind}pass  # RMBG disabled: weights not downloaded\n')
            dl += 1
        elif re.fullmatch(r'\s*rmbg_net\.\w+\(.*\)\s*', line) and whole:
            out.append(f'{ind}pass  # RMBG disabled: {line.strip()}\n')
            calls += 1
        else:
            out.append(line)
    if load == 0 and done_load and not (dl or calls):
        print('[patch] already patched, nothing new')
        return
    if load != 1 and not done_load:
        raise SystemExit(f'[patch] expected 1 RMBG load line, found {load}: TripoSG changed, read '
                         f'{path} and disable RMBG by hand')
    open(path, 'w', encoding='utf-8').write(''.join(out))
    try:
        py_compile.compile(path, doraise=True)
    except py_compile.PyCompileError as e:
        open(path, 'w', encoding='utf-8').write(src)       # put the original back
        raise SystemExit(f'[patch] patched file did not compile, original restored: {e}')
    print(f'[patch] {path}: RMBG load disabled'
          + (f', {calls} rmbg_net call(s) skipped' if calls else '')
          + (', download skipped' if dl or done_load else
             ' (download line not found: delete pretrained_weights/RMBG-1.4 if it appears)'))
    left = [ln.strip() for ln in ''.join(out).splitlines()
            if 'rmbg' in ln.lower() and 'RMBG disabled' not in ln and not ln.strip().startswith('#')]
    if left:
        print('[patch] other lines still mention rmbg (fine if they only pass it along):')
        for ln in left:
            print('    ' + ln)


if __name__ == '__main__':
    main()
