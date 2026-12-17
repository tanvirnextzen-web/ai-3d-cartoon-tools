"""sheets.py — compose labelled review sheets (turnarounds, expression grids).

Bangla labels need proper text shaping, which ffmpeg's drawtext does not do
reliably (vowel signs detach). So the sheet is laid out as HTML and captured
with a headless Chromium browser (Edge on Windows, Chrome/Chromium on Linux).
If no browser is found, falls back to ffmpeg with English-only labels.

Pure Python (no bpy) — usable from Blender scripts or standalone. Offline:
only local file:// pages are opened.
"""
import html
import os
import shutil
import subprocess
import tempfile

BROWSERS = [
    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
    r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    'google-chrome', 'chromium', 'chromium-browser', 'microsoft-edge',
]


def find_browser():
    for b in BROWSERS:
        p = b if os.path.isabs(b) else shutil.which(b)
        if p and os.path.exists(p):
            return p
    return None


def make_sheet(items, out_png, cols, cell, title='', label_h=56, bg='#fbf5e6', cell_h=None):
    """items: [(image_path, bangla_label, english_label)], cell: tile width px (cell_h: height)."""
    cell_h = cell_h or cell
    out_png = os.path.abspath(out_png)
    rows = (len(items) + cols - 1) // cols
    title_h = 70 if title else 0
    w, h = cols * cell, title_h + rows * (cell_h + label_h)
    browser = find_browser()
    if browser:
        tiles = ''.join(
            f'<figure><img src="file:///{os.path.abspath(p).replace(os.sep, "/")}">'
            f'<figcaption><b>{html.escape(bn)}</b> {html.escape(en)}</figcaption></figure>'
            for p, bn, en in items)
        page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{{margin:0;width:{w}px;background:{bg};font-family:'Nirmala UI','Noto Sans Bengali',
'Vrinda',sans-serif;color:#2a1a1f}}
h1{{margin:0;height:{title_h}px;line-height:{title_h}px;text-align:center;font-size:34px}}
.g{{display:grid;grid-template-columns:repeat({cols},{cell}px)}}
figure{{margin:0;width:{cell}px}} img{{width:{cell}px;height:{cell_h}px;display:block}}
figcaption{{height:{label_h}px;line-height:{label_h}px;text-align:center;font-size:26px}}
</style></head><body>{f'<h1>{html.escape(title)}</h1>' if title else ''}
<div class="g">{tiles}</div></body></html>"""
        tmp = tempfile.mkdtemp(prefix='sheet_')
        page_path = os.path.join(tmp, 'sheet.html')
        with open(page_path, 'w', encoding='utf-8') as fh:
            fh.write(page)
        # never mistake a stale sheet from an earlier run for success
        if os.path.exists(out_png):
            os.remove(out_png)
        for mode in ('--headless=new', '--headless'):
            subprocess.run([browser, mode, '--disable-gpu', '--hide-scrollbars',
                            '--no-first-run', '--no-default-browser-check',
                            '--allow-file-access-from-files',
                            f'--user-data-dir={os.path.join(tmp, "prof")}',
                            f'--window-size={w},{h}', f'--screenshot={out_png}',
                            'file:///' + page_path.replace(os.sep, '/')],
                           check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           timeout=120)
            if os.path.exists(out_png):
                break
        shutil.rmtree(tmp, ignore_errors=True)
        if os.path.exists(out_png):
            return out_png
        print('[sheets] browser capture failed, using ffmpeg with English labels')
    # fallback: ffmpeg, English labels only
    ins, filt = [], []
    for i, (p, _bn, en) in enumerate(items):
        ins += ['-i', p]
        txt = en.replace(':', '\\:').replace("'", '')
        filt.append(f'[{i}:v]scale={cell}:{cell_h},pad={cell}:{cell_h + label_h}:0:0:white,'
                    f"drawtext=text='{txt}':fontsize=26:fontcolor=0x2a1a1f:"
                    f'x=(w-text_w)/2:y={cell_h}+({label_h}-text_h)/2[v{i}]')
    layout = '|'.join(f'{(i % cols) * cell}_{(i // cols) * (cell_h + label_h)}'
                      for i in range(len(items)))
    filt.append(''.join(f'[v{i}]' for i in range(len(items)))
                + f'xstack=inputs={len(items)}:layout={layout}:fill=white')
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', *ins,
                    '-filter_complex', ';'.join(filt), out_png], check=True)
    return out_png
