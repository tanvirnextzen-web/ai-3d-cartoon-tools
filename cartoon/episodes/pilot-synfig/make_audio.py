#!/usr/bin/env python3
"""Pilot placeholder audio: synth BGM + beat SFX (no voice track yet —
dialogue is subtitle-carried until AI Studio TTS lines are recorded).
60s stereo WAV, mixed under dialogue level, loudnorm applied at mux."""
import math
import os
import struct
import wave

os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")
SR = 44100
DUR = 60.0
N = int(SR * DUR)
L = [0.0] * N
R = [0.0] * N


def add(buf, start, samples, gain=1.0, pan=0.0):
    i0 = int(start * SR)
    gl, gr = gain * (1 - max(pan, 0)), gain * (1 + min(pan, 0))
    for i, s in enumerate(samples):
        j = i0 + i
        if 0 <= j < N:
            L[j] += s * gl
            R[j] += s * gr


def pluck(freq, dur=0.42, decay=9.0):
    n = int(dur * SR)
    return [math.sin(2 * math.pi * freq * i / SR)
            * math.exp(-decay * i / SR)
            + 0.35 * math.sin(4 * math.pi * freq * i / SR)
            * math.exp(-decay * 1.7 * i / SR) for i in range(n)]


def tone(freq, dur, gain=1.0, slide_to=None):
    n = int(dur * SR)
    out, phase = [], 0.0
    for i in range(n):
        f = freq if slide_to is None else \
            freq + (slide_to - freq) * i / n
        phase += 2 * math.pi * f / SR
        env = math.sin(math.pi * i / n) ** 0.7
        out.append(gain * env * math.sin(phase))
    return out


# Cheerful pentatonic loop, 120bpm eighth notes, 4-bar phrase x repeats.
NOTES = {"C4": 261.63, "D4": 293.66, "E4": 329.63, "G4": 392.0,
         "A4": 440.0, "C5": 523.25, "D5": 587.33, "E5": 659.25,
         "G3": 196.0, "A3": 220.0, "F3": 174.61, "C3": 130.81}
MELODY = ["E4", "G4", "A4", "G4", "E4", "D4", "E4", None,
          "C4", "D4", "E4", "G4", "A4", None, "G4", "E4",
          "E4", "G4", "A4", "C5", "A4", "G4", "E4", "D4",
          "C4", "D4", "E4", None, "D4", None, "C4", None]
BASS = ["C3", None, "G3", None, "A3", None, "G3", None,
        "F3", None, "C3", None, "G3", None, "G3", None]
step = 0.25
t = 0.0
bar = 0
while t < DUR - 0.5:
    note = MELODY[bar % len(MELODY)]
    if note:
        add(None, t, pluck(NOTES[note]), gain=0.16,
            pan=0.15 if bar % 2 else -0.15)
    bass = BASS[bar % len(BASS)]
    if bass and bar % 2 == 0:
        add(None, t, pluck(NOTES[bass], 0.5, 6.0), gain=0.20)
    bar += 1
    t += step

# Beat SFX (beat starts every 3s)
for i in range(20):
    add(None, i * 3.0 + 0.05, tone(620, 0.09, 0.10, 980))       # pop
add(None, 9.2, tone(300, 1.6, 0.07, 900))                        # chase whoosh-ish
add(None, 15.2, tone(880, 0.35, 0.14, 1320))                     # jump boing up
add(None, 39.3, tone(520, 0.7, 0.16, 130))                       # fall slide down
add(None, 42.2, tone(500, 0.5, 0.10, 1500))                      # throw
for k, f in enumerate([1046.5, 1318.5, 1568.0, 2093.0]):         # celebrate sparkle
    add(None, 48.1 + k * 0.13, pluck(f, 0.5, 7.0), gain=0.14)
add(None, 57.2, tone(392, 1.8, 0.08, 330))                       # outro settle

peak = max(max(abs(x) for x in L), max(abs(x) for x in R), 1e-6)
scale = 0.89 / peak
out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                   "pilot-audio.wav")
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    frames = b"".join(
        struct.pack("<hh", int(max(-1, min(1, L[i] * scale)) * 32767),
                    int(max(-1, min(1, R[i] * scale)) * 32767))
        for i in range(N))
    w.writeframes(frames)
print(f"wrote {out} peak={peak:.3f}")
