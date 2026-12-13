import React from 'react';
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {Minu, Rafi} from './characters';
import {Background} from './scene';
import timeline from './timeline.json';

type Line = {
  speaker: string;
  action: string;
  text: string;
  start: number;
  end: number;
  duration: number;
  envelope: number[];
};
const LINES = timeline.lines as Line[];
const TOTAL = timeline.totalDuration;
const FPS = timeline.fps;
const FONT = "'Noto Sans Bengali', sans-serif";

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const smooth = (t: number, a: number, b: number) => {
  const x = clamp01((t - a) / (b - a));
  return x * x * (3 - 2 * x);
};
// amount active during [start,end] with soft edges
const windowAmt = (t: number, start: number, end: number, edge = 0.35) =>
  smooth(t, start - edge, start + edge) * (1 - smooth(t, end - edge, end + edge));

// Precompute scroll + walk phases per frame (deterministic integration)
const FRAMES = timeline.totalFrames;
const scrollArr = new Float32Array(FRAMES + 1);
const phaseRafi = new Float32Array(FRAMES + 1);
const phaseMinu = new Float32Array(FRAMES + 1);

function modeAt(t: number): {walk: number; run: number} {
  if (t < timeline.leadIn) return {walk: 1, run: 0};
  const idx = LINES.findIndex((l) => t >= l.start - 0.25 && t <= l.end + 0.25);
  if (idx === -1) {
    // gaps: keep previous mode briefly
    const prev = [...LINES].reverse().find((l) => l.end < t);
    if (prev && t - prev.end < 0.5) return modeAt(prev.end - 0.1);
    return {walk: 0, run: 0};
  }
  switch (idx) {
    case 0:
    case 1:
    case 4:
    case 5:
      return {walk: 1, run: 0};
    case 11:
      return {walk: 0, run: 1};
    default:
      return {walk: 0, run: 0};
  }
}

{
  let scroll = 0;
  let pr = 0;
  let pm = 0;
  for (let f = 0; f <= FRAMES; f++) {
    const t = f / FPS;
    const m = modeAt(t);
    const speed = m.run ? 300 : m.walk ? 62 : 0;
    scroll += speed / FPS;
    pr += ((m.run ? 3.15 : m.walk ? 1.85 : 0) * Math.PI * 2) / FPS;
    pm += ((m.run ? 4.1 : m.walk ? 2.7 : 0) * Math.PI * 2) / FPS;
    scrollArr[f] = scroll;
    phaseRafi[f] = pr;
    phaseMinu[f] = pm;
  }
}

const lineAmt = (t: number, idx: number, edge = 0.35) =>
  LINES[idx] ? windowAmt(t, LINES[idx].start, LINES[idx].end, edge) : 0;

export const Cartoon: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const scroll = scrollArr[Math.min(frame, FRAMES)];

  const currentIdx = LINES.findIndex((l) => t >= l.start - 0.06 && t <= l.end + 0.3);
  const current = currentIdx >= 0 ? LINES[currentIdx] : null;
  const mouthFor = (speaker: string) => {
    if (!current || current.speaker !== speaker) return 0;
    const f = Math.floor((t - current.start) * FPS);
    return current.envelope[Math.max(0, Math.min(current.envelope.length - 1, f))] || 0;
  };

  const mode = modeAt(t);
  const walkAmt = smooth(t, 0, 0.4) * mode.walk;
  const runAmt = mode.run * smooth(t, LINES[11].start - 0.2, LINES[11].start + 0.45);

  // character screen positions
  const enter = smooth(t, 0.1, timeline.leadIn);
  const drift = smooth(t, LINES[0].start, LINES[5].end) * 36;
  const runShift = smooth(t, LINES[11].start, TOTAL - 0.6) * 95;
  const rafiX = -140 + enter * 520 + drift + runShift; // -> ~380..566
  const minuX = -300 + enter * 500 + drift + runShift; // -> ~200..386
  const groundY = 1088;

  // jumps
  const hop = (start: number, dur: number, height: number) => {
    const x = (t - start) / dur;
    return x >= 0 && x <= 1 ? Math.sin(x * Math.PI) * height : 0;
  };
  const minuJump =
    hop(LINES[2].start + 0.15, 0.55, 42) +
    hop(LINES[6].start + 0.1, 0.6, 66) +
    hop(LINES[6].start + 1.15, 0.6, 58) +
    hop(LINES[10].start + 0.55, 0.75, 92);
  const rafiJump = hop(LINES[10].start + 1.5, 0.6, 40);

  const sitAmt =
    smooth(t, LINES[8].start - 0.55, LINES[8].start + 0.25) *
    (1 - smooth(t, LINES[10].start - 0.45, LINES[10].start + 0.3));

  const fireflyAmt = smooth(t, LINES[6].start - 1.6, LINES[6].start + 0.6);
  const houseAmt = smooth(t, LINES[11].start + 0.4, TOTAL - 1.1);
  const catchAmt = lineAmt(t, 7, 0.45);
  const patPulse =
    lineAmt(t, 9, 0.4) * (0.72 + 0.28 * Math.sin((t - LINES[9].start) * 5.2));

  const blinkR = frame % 108 < 4 ? 1 : 0;
  const blinkM = (frame + 47) % 96 < 4 ? 1 : 0;

  const lookMoon = lineAmt(t, 3) + lineAmt(t, 4) * 0.8;
  const lookRiver = lineAmt(t, 1) * 0.7 + lineAmt(t, 2);

  const titleIn = spring({frame, fps, config: {damping: 15, stiffness: 80}});
  const titleOut = 1 - smooth(t, timeline.leadIn - 0.55, timeline.leadIn + 0.15);
  const endIn = smooth(t, timeline.tailStart + 0.25, timeline.tailStart + 1.0);

  return (
    <AbsoluteFill style={{backgroundColor: '#0a1230'}}>
      <Background
        time={t}
        total={TOTAL}
        scroll={scroll}
        fireflyAmount={fireflyAmt}
        houseAmount={houseAmt}
      />

      <svg
        width={720}
        height={1280}
        viewBox="0 0 720 1280"
        style={{position: 'absolute', inset: 0}}
      >
        {/* Minu behind-left */}
        <g transform={`translate(${minuX} ${groundY + 16 - minuJump})`}>
          <Minu
            pose={{
              walkPhase: phaseMinu[Math.min(frame, FRAMES)],
              walkAmount: walkAmt,
              runAmount: runAmt,
              sitAmount: sitAmt,
              jumpAmount: clamp01(minuJump / 80),
              scaredAmount: lineAmt(t, 0, 0.5) * (1 - lineAmt(t, 10)),
              braveAmount: smooth(t, LINES[10].start + 0.3, LINES[10].start + 1.1),
              mouth: mouthFor('minu'),
              blink: blinkM,
              lookX: current?.speaker === 'rafi' ? 0.8 : 0.35,
              lookY: -lookMoon * 0.9 + lookRiver * 0.55,
              happy:
                lineAmt(t, 2) * 0.7 +
                lineAmt(t, 6) * 0.8 +
                smooth(t, LINES[9].end - 0.9, LINES[9].end) * (1 - smooth(t, LINES[10].start, LINES[10].start + 0.6)) +
                lineAmt(t, 10) * 0.6,
              tailWag: t * (2.2 + lineAmt(t, 6) * 3 + runAmt * 2),
            }}
          />
        </g>

        {/* Rafi */}
        <g transform={`translate(${rafiX} ${groundY - rafiJump})`}>
          <Rafi
            pose={{
              walkPhase: phaseRafi[Math.min(frame, FRAMES)],
              walkAmount: walkAmt,
              runAmount: runAmt,
              sitAmount: sitAmt,
              pointAmount: Math.max(lineAmt(t, 1, 0.45), lineAmt(t, 3, 0.45)),
              pointUp: lineAmt(t, 3, 0.45),
              catchAmount: catchAmt,
              patAmount: patPulse,
              laughAmount: windowAmt(t, LINES[5].start, LINES[5].start + 1.5, 0.3),
              mouth: mouthFor('rafi'),
              blink: blinkR,
              lookX: current?.speaker === 'minu' ? -0.75 : 0.4,
              lookY: -lookMoon * 0.85 + lookRiver * 0.4,
              happy: lineAmt(t, 5) * 0.5 + lineAmt(t, 10) * 0.6 + lineAmt(t, 11) * 0.5,
            }}
          />
        </g>

        {/* caught firefly glow in Rafi's hands */}
        {catchAmt > 0.05 && (
          <g opacity={catchAmt}>
            <circle
              cx={rafiX + 96}
              cy={groundY - 318 + Math.sin(t * 3.1) * 6}
              r={34}
              fill="#fde047"
              opacity={0.28}
            />
            <circle
              cx={rafiX + 96}
              cy={groundY - 318 + Math.sin(t * 3.1) * 6}
              r={7}
              fill="#fef08a"
            />
          </g>
        )}
      </svg>

      {/* vignette */}
      <AbsoluteFill
        style={{
          background:
            'radial-gradient(ellipse at center, transparent 56%, rgba(0,0,0,0.42) 100%)',
          pointerEvents: 'none',
        }}
      />

      {/* title card */}
      {titleOut > 0.01 && (
        <AbsoluteFill
          style={{
            justifyContent: 'flex-start',
            alignItems: 'center',
            paddingTop: 168,
            opacity: titleOut,
          }}
        >
          <div
            style={{
              fontFamily: FONT,
              fontSize: 88,
              fontWeight: 800,
              color: '#ffffff',
              textShadow: '0 5px 34px rgba(0,0,0,0.75)',
              transform: `translateY(${(1 - titleIn) * -54}px) scale(${0.9 + titleIn * 0.1})`,
            }}
          >
            {timeline.title}
          </div>
          <div
            style={{
              fontFamily: FONT,
              fontSize: 34,
              fontWeight: 600,
              color: '#fde68a',
              marginTop: 12,
              textShadow: '0 2px 16px rgba(0,0,0,0.8)',
              opacity: titleIn,
            }}
          >
            একটি ছোট্ট গল্প
          </div>
        </AbsoluteFill>
      )}

      {/* subtitles */}
      {current && (
        <AbsoluteFill
          style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 42}}
        >
          <div
            style={{
              maxWidth: 648,
              textAlign: 'center',
              backgroundColor: 'rgba(5,8,24,0.58)',
              borderRadius: 24,
              padding: '18px 28px 20px',
            }}
          >
            <div
              style={{
                display: 'inline-block',
                fontFamily: FONT,
                fontSize: 27,
                fontWeight: 800,
                color: '#0b1026',
                backgroundColor: current.speaker === 'rafi' ? '#2dd4bf' : '#fb923c',
                borderRadius: 999,
                padding: '2px 20px 4px',
                marginBottom: 8,
              }}
            >
              {current.speaker === 'rafi' ? 'রাফি' : 'মিনু'}
            </div>
            <div>
              {current.text.split(' ').map((w, i, arr) => {
                const frac = clamp01((t - current.start) / current.duration);
                const active = frac >= i / arr.length && frac < (i + 1) / arr.length;
                const spoken = frac >= (i + 1) / arr.length;
                return (
                  <span
                    key={i}
                    style={{
                      fontFamily: FONT,
                      fontSize: 38,
                      fontWeight: 700,
                      lineHeight: 1.42,
                      color: active
                        ? '#fde047'
                        : spoken
                          ? '#ffffff'
                          : 'rgba(255,255,255,0.55)',
                      textShadow: '0 2px 12px rgba(0,0,0,0.85)',
                    }}
                  >
                    {w}{' '}
                  </span>
                );
              })}
            </div>
          </div>
        </AbsoluteFill>
      )}

      {/* end card */}
      {endIn > 0.01 && (
        <AbsoluteFill
          style={{
            justifyContent: 'flex-start',
            alignItems: 'center',
            paddingTop: 190,
            opacity: endIn,
          }}
        >
          <div
            style={{
              fontFamily: FONT,
              fontSize: 58,
              fontWeight: 800,
              color: '#ffffff',
              textAlign: 'center',
              lineHeight: 1.4,
              padding: '0 60px',
              textShadow: '0 4px 30px rgba(0,0,0,0.85)',
              transform: `translateY(${(1 - endIn) * 36}px)`,
            }}
          >
            {timeline.moral}
            <span style={{color: '#fde047'}}> ✨</span>
          </div>
          <div
            style={{
              fontFamily: FONT,
              fontSize: 32,
              fontWeight: 600,
              color: '#cfe0ff',
              marginTop: 22,
              textShadow: '0 2px 14px rgba(0,0,0,0.85)',
            }}
          >
            {timeline.title}
          </div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};
