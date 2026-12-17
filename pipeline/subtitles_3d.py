#!/usr/bin/env python3
"""subtitles_3d.py — karaoke Bangla subtitles (.ass) from a 3D timeline (plan 3.1).

Style follows cartoon/subtitles/SUBTITLES-LOCKED.md (Tanvir 2026-12-13):
  1 normal line : pill box, white text, brown outline, compact, bottom safe area
  2 karaoke     : the word being spoken turns yellow
  3 shout       : big orange burst (angry / shocked / scared / "shout": true)
  4 hook        : big bold text at the top (line "hook")
Plus the outro: series title bounce + catchphrase + walking paw-prints.

Word timing, best first:
  --whisper  : faster-whisper word timestamps on each line's WAV (optional
               dependency, runs locally/offline once the model is cached),
               aligned to the KNOWN script words (script text always wins)
  visemes    : voiced frames of the line (Rhubarb / RMS envelope) split across
               words in proportion to their length
Rendered by libass (ffmpeg subtitles filter), which shapes Bangla correctly.

    python pipeline/subtitles_3d.py --timeline T.json --aspect vertical --out subs.ass \
        [--audio-dir DIR --whisper] [--font "Noto Sans Bengali"]
"""
import argparse
import json
import os
import sys

FPS = 24
# ASS colours are &HAABBGGRR
WHITE, YELLOW, BROWN = '&H00FFFFFF', '&H0033D6FF', '&H00203A5A'
ORANGE, BOX = '&H001A8CFF', '&H5A203A5A'


def ass_time(t):
    t = max(0.0, t)
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    s = t % 60
    return f'{h:d}:{m:02d}:{s:05.2f}'


def esc(text):
    return text.replace('\\', '\\\\').replace('{', '(').replace('}', ')')


def header(aspect, font):
    vertical = aspect == 'vertical'
    w, h = (720, 1280) if vertical else (1280, 720)
    fs = 46 if vertical else 40
    mv = 250 if vertical else 48          # bottom safe area (Reels UI covers the bottom)
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Box,{font},{fs},&HFF000000,&HFF000000,{BOX},{BOX},1,0,0,0,100,100,0,0,3,14,0,2,40,40,{mv},1
Style: Line,{font},{fs},{WHITE},{WHITE},{BROWN},&H00000000,1,0,0,0,100,100,0,0,1,3.2,0,2,40,40,{mv},1
Style: Shout,{font},{int(fs * 1.45)},{ORANGE},{ORANGE},{BROWN},&H00000000,1,0,0,0,100,100,0,0,1,5,2,2,30,30,{mv},1
Style: Hook,{font},{int(fs * 1.35)},{YELLOW},{YELLOW},{BROWN},&H00000000,1,0,0,0,100,100,0,0,1,5,2,8,30,30,{150 if vertical else 40},1
Style: Title,{font},{int(fs * 1.7)},{YELLOW},{YELLOW},{BROWN},&H00000000,1,0,0,0,100,100,0,0,1,6,3,5,30,30,0,1
Style: Tag,{font},{int(fs * 1.0)},{WHITE},{WHITE},{BROWN},&H00000000,1,0,0,0,100,100,0,0,1,4,1,5,30,30,0,1
Style: Paw,{font},20,&H00203A5A,&H00203A5A,&H00203A5A,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""", (w, h)


# --------------------------------------------------------------------------
# word timing
# --------------------------------------------------------------------------
def words_from_visemes(words, line):
    """Split voiced frames across words by length (fallback)."""
    vis = line.get('visemes') or ''
    voiced = [k for k, ch in enumerate(vis) if ch != 'X'] or list(range(len(vis) or 1))
    t0 = line['start'] + voiced[0] / FPS
    t1 = line['start'] + (voiced[-1] + 1) / FPS
    weights = [max(1, len(w)) for w in words]
    tot = sum(weights)
    out, acc = [], 0.0
    for w, wt in zip(words, weights):
        a = t0 + (t1 - t0) * acc / tot
        acc += wt
        out.append((w, a, t0 + (t1 - t0) * acc / tot))
    return out


def words_from_whisper(words, line, wav, model):
    segs, _ = model.transcribe(wav, language='bn', word_timestamps=True, vad_filter=True)
    got = [w for s in segs for w in (s.words or [])]
    if not got:
        return None
    if len(got) == len(words):
        return [(w, line['start'] + g.start, line['start'] + g.end) for w, g in zip(words, got)]
    # different tokenisation: keep the script words, spread over whisper's speech span
    a, b = got[0].start, got[-1].end
    span = dict(line, start=line['start'] + a, visemes='B' * max(1, int((b - a) * FPS)))
    return words_from_visemes(words, span)


def chunk_words(timed, max_chars):
    """Group words into compact chunks (≤2 rows of max_chars)."""
    chunks, cur, n = [], [], 0
    for w in timed:
        if cur and n + len(w[0]) + 1 > max_chars * 2:
            chunks.append(cur)
            cur, n = [], 0
        cur.append(w)
        n += len(w[0]) + 1
    if cur:
        chunks.append(cur)
    return chunks


def render_chunk_text(chunk, hi, max_chars):
    parts, n = [], 0
    for i, (w, _a, _b) in enumerate(chunk):
        if parts and n + len(w) > max_chars:
            parts.append('\\N')
            n = 0
        elif parts:
            parts.append(' ')
        word = esc(w)
        parts.append(f'{{\\c{YELLOW}}}{word}{{\\c{WHITE}}}' if i == hi else word)
        n += len(w) + 1
    return ''.join(parts)


# --------------------------------------------------------------------------
PAW = ('m 0 0 b 8 -10 26 -10 34 0 b 40 10 30 22 17 22 b 4 22 -6 10 0 0 '
       'm -4 -14 b -4 -22 6 -22 6 -14 b 6 -7 -4 -7 -4 -14 '
       'm 9 -22 b 9 -30 19 -30 19 -22 b 19 -15 9 -15 9 -22 '
       'm 24 -22 b 24 -30 34 -30 34 -22 b 34 -15 24 -15 24 -22 '
       'm 37 -14 b 37 -22 47 -22 47 -14 b 47 -7 37 -7 37 -14')


def build_ass(tl, aspect, font, audio_dir=None, whisper=False):
    head, (W, H) = header(aspect, font)
    max_chars = 18 if aspect == 'vertical' else 32
    ev = []
    model = None
    if whisper:
        try:
            from faster_whisper import WhisperModel   # optional
            model = WhisperModel('small', device='auto', compute_type='int8')
        except Exception as e:  # noqa: BLE001
            print(f'subtitles: whisper unavailable ({e}); using viseme timing', file=sys.stderr)
    for ln in tl['lines']:
        words = ln['text'].split()
        if not words:
            continue
        timed = None
        if model and audio_dir and ln.get('file'):
            wav = os.path.join(audio_dir, ln['file'])
            if os.path.exists(wav):
                try:
                    timed = words_from_whisper(words, ln, wav, model)
                except Exception as e:  # noqa: BLE001
                    print(f'subtitles: whisper failed on {wav}: {e}', file=sys.stderr)
        timed = timed or words_from_visemes(words, ln)
        shout = ln.get('shout') or ln.get('emotion') in ('angry', 'shocked', 'scared')
        style = 'Shout' if shout else 'Line'
        line_end = ln['start'] + ln['duration'] + 0.25
        chunks = chunk_words(timed, max_chars if not shout else int(max_chars * 0.75))
        for ci, ch in enumerate(chunks):
            c0 = ch[0][1] - 0.08
            c1 = chunks[ci + 1][0][1] - 0.08 if ci + 1 < len(chunks) else line_end
            plain = render_chunk_text(ch, -1, max_chars)
            if not shout:
                ev.append(f'Dialogue: 0,{ass_time(c0)},{ass_time(c1)},Box,,0,0,0,,{plain}')
            pop = '{\\fscx70\\fscy70\\t(0,120,\\fscx112\\fscy112)\\t(120,220,\\fscx100\\fscy100)}' \
                if (shout or ln.get('punchline')) and ci == 0 else ''
            for wi, (_w, a, b) in enumerate(ch):
                s = c0 if wi == 0 else a
                e = ch[wi + 1][1] if wi + 1 < len(ch) else c1
                txt = render_chunk_text(ch, wi, max_chars)
                ev.append(f'Dialogue: 1,{ass_time(s)},{ass_time(e)},{style},,0,0,0,,'
                          f'{pop if wi == 0 else ""}{txt}')
    for hk in tl.get('hooks', []):
        ev.append(f'Dialogue: 2,{ass_time(hk["start"])},{ass_time(hk["start"] + hk["duration"])},Hook,,0,0,0,,'
                  f'{{\\fad(120,200)\\fscx60\\fscy60\\t(0,160,\\fscx108\\fscy108)\\t(160,260,\\fscx100\\fscy100)}}'
                  f'{esc(hk["text"])}')
    outro = next((l for l in tl['lines'] if l.get('outro')), None)
    if outro:
        t0 = outro['start']
        t1 = tl['duration']
        ty = int(H * (0.20 if aspect == 'vertical' else 0.18))
        ev.append(f'Dialogue: 3,{ass_time(t0 + 0.2)},{ass_time(t1)},Title,,0,0,0,,'
                  f'{{\\pos({W // 2},{ty})\\fscx20\\fscy20\\t(0,260,\\fscx118\\fscy118)'
                  f'\\t(260,420,\\fscx94\\fscy94)\\t(420,520,\\fscx100\\fscy100)}}{esc(tl.get("series", ""))}')
        if tl.get('title'):
            ev.append(f'Dialogue: 3,{ass_time(t0 + 0.7)},{ass_time(t1)},Tag,,0,0,0,,'
                      f'{{\\pos({W // 2},{ty + int(H * 0.07)})\\fad(250,0)}}{esc(tl["title"])}')
        # paw-prints walking across the bottom (one hidden paw is the series' easter egg)
        for k in range(7):
            x = int(W * 0.08 + k * W * 0.13)
            y = int(H * 0.86 + (18 if k % 2 else -6))
            s = t0 + 0.15 + k * 0.18
            ev.append(f'Dialogue: 2,{ass_time(s)},{ass_time(t1)},Paw,,0,0,0,,'
                      f'{{\\pos({x},{y})\\fad(120,0)\\p1}}{PAW}{{\\p0}}')
    return head + '\n'.join(ev) + '\n'


def main():
    ap = argparse.ArgumentParser(description='3D timeline -> karaoke Bangla .ass')
    ap.add_argument('--timeline', required=True)
    ap.add_argument('--aspect', default='vertical', choices=('vertical', 'landscape'))
    ap.add_argument('--out', required=True)
    ap.add_argument('--audio-dir')
    ap.add_argument('--whisper', action='store_true')
    ap.add_argument('--font', default='Noto Sans Bengali' if os.name != 'nt' else 'Nirmala UI')
    a = ap.parse_args()
    with open(a.timeline, encoding='utf-8') as fh:
        tl = json.load(fh)
    text = build_ass(tl, a.aspect, a.font, a.audio_dir, a.whisper)
    with open(a.out, 'w', encoding='utf-8-sig') as fh:
        fh.write(text)
    print(f'subtitles: {text.count("Dialogue:")} events -> {a.out}')


if __name__ == '__main__':
    main()
