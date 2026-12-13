import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, Easing} from 'remotion';
import {Boy, Cat} from './characters';
import {Background, Foreground} from './scene';
import timeline from './timeline.json';

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const seg = (t: number, a: number, b: number) => clamp01((t - a) / (b - a));
const ease = (v: number) => Easing.inOut(Easing.cubic)(clamp01(v));
const easeOut = (v: number) => Easing.out(Easing.cubic)(clamp01(v));
const backOut = (v: number) => Easing.out(Easing.back(1.9))(clamp01(v));

const blinkAt = (t: number, offset: number) => {
  const c = (t + offset) % 2.9;
  return c < 0.16 ? Math.sin((c / 0.16) * Math.PI) : 0;
};

const mouthAt = (t: number, speaker: string) => {
  const line = timeline.lines.find((l) => l.speaker === speaker && t >= l.start && t <= l.end);
  if (!line) return 0;
  const f = Math.floor((t - line.start) * timeline.fps);
  const env = line.envelope as number[];
  const v = (env[f - 1] ?? 0) * 0.25 + (env[f] ?? 0) * 0.5 + (env[f + 1] ?? 0) * 0.25;
  return clamp01(v * 1.25);
};

const Firefly: React.FC<{t: number; appear: number}> = ({t, appear}) => {
  if (appear <= 0) return null;
  const flyIn = easeOut(seg(t, 2.15, 3.1));
  const cx = interpolate(flyIn, [0, 1], [700, 566]) + Math.sin(t * 1.9) * 34 * flyIn;
  const cy = interpolate(flyIn, [0, 1], [560, 438]) + Math.sin(t * 2.6 + 1) * 26 * flyIn - seg(t, 8.6, 10.4) * 60;
  const pulse = 0.72 + 0.28 * Math.sin(t * 6.2);
  const flap = Math.sin(t * 42) * 26;
  return (
    <g opacity={appear} transform={`translate(${cx} ${cy}) scale(1.45) translate(${-cx} ${-cy})`}>
      {[1, 2, 3, 4].map((i) => (
        <circle key={i} cx={cx - i * 17 - Math.sin((t - i * 0.14) * 1.9) * 10}
          cy={cy + i * 9 + Math.sin((t - i * 0.14) * 2.6) * 8}
          r={5.5 - i} fill="#ffe98a" opacity={0.4 - i * 0.085} />
      ))}
      <circle cx={cx} cy={cy} r={52 * pulse} fill="url(#ffGlow)" />
      <ellipse cx={cx - 13} cy={cy - 13} rx={19} ry={8} fill="#fff" opacity={0.75}
        transform={`rotate(${-32 - flap} ${cx - 13} ${cy - 13})`} />
      <ellipse cx={cx + 13} cy={cy - 13} rx={19} ry={8} fill="#fff" opacity={0.75}
        transform={`rotate(${32 + flap} ${cx + 13} ${cy - 13})`} />
      <ellipse cx={cx} cy={cy + 3} rx={13} ry={17} fill="#5d4a26" stroke="#38222e" strokeWidth={3.5} />
      <circle cx={cx} cy={cy + 9} r={9.5 * pulse + 2} fill="#fff3a0" />
      <circle cx={cx - 4.5} cy={cy - 8} r={2.6} fill="#241318" />
      <circle cx={cx + 4.5} cy={cy - 8} r={2.6} fill="#241318" />
      <path d={`M ${cx - 5} ${cy - 2} Q ${cx} ${cy + 2} ${cx + 5} ${cy - 2}`} fill="none" stroke="#241318" strokeWidth={2.6} strokeLinecap="round" />
    </g>
  );
};

export const Cartoon: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const total = timeline.totalDuration;

  // --- walk in (0 -> 2.55s), then stop ---
  const walkP = ease(seg(t, 0.05, 2.55));
  const walking = t < 2.62 ? 1 - seg(t, 2.42, 2.62) : 0;
  const stepPhase = walkP * Math.PI * 7; // ~3.5 strides
  const swing = Math.sin(stepPhase) * walking;
  const bob = -Math.abs(Math.cos(stepPhase)) * 9 * walking;
  const boyX = interpolate(walkP, [0, 1], [96, 398]);
  const catX = interpolate(walkP, [0, 1], [-56, 196]);
  const groundY = 1086;

  // --- surprise + point ---
  const surprise = backOut(seg(t, 2.3, 2.75)) * (1 - seg(t, 5.6, 6.4) * 0.75);
  const point = backOut(seg(t, 2.55, 3.05)) * (1 - ease(seg(t, 9.0, 9.7)));
  const lookUp = seg(t, 2.3, 2.9);
  const boyLookX = interpolate(lookUp, [0, 1], [0.25, 0.85]);
  const boyLookY = interpolate(lookUp, [0, 1], [0.1, -0.9]);

  // --- cat jump at timeline.jumpAt ---
  const J = timeline.jumpAt;
  const anticip = seg(t, J - 0.3, J) * (1 - seg(t, J, J + 0.12));
  const airP = seg(t, J, J + 0.78);
  const airH = airP > 0 && airP < 1 ? Math.sin(airP * Math.PI) * 168 : 0;
  const land = seg(t, J + 0.78, J + 0.95) * (1 - seg(t, J + 0.95, J + 1.3));
  const catSquashY = 1 - anticip * 0.24 - land * 0.2 + (airP > 0 && airP < 1 ? Math.sin(airP * Math.PI) * 0.14 : 0);
  const catSquashX = 1 + anticip * 0.17 + land * 0.15 - (airP > 0 && airP < 1 ? Math.sin(airP * Math.PI) * 0.09 : 0);
  const catHappy = seg(t, 5.7, 6.3);
  const endHop = t > 9.25 && t < 9.95 ? Math.sin(seg(t, 9.25, 9.95) * Math.PI) * 26 : 0;
  const boyHop = t > 9.35 && t < 10.0 ? Math.sin(seg(t, 9.35, 10.0) * Math.PI) * 14 : 0;

  // --- camera: follow + push-in, punch-in at surprise ---
  const camScale = 1.02 + ease(seg(t, 0, 3)) * 0.09 + ease(seg(t, 2.45, 3.3)) * 0.07 - ease(seg(t, 8.8, 10.3)) * 0.04;
  const camX = interpolate(walkP, [0, 1], [46, -14]);
  const camY = interpolate(seg(t, 2.45, 3.4), [0, 1], [6, 34]);

  const activeLine = timeline.lines.find((l) => t >= l.start - 0.06 && t <= l.end + 0.22);
  const tagOpacity = seg(t, 0.25, 0.7) * (1 - seg(t, 2.2, 2.7));

  return (
    <AbsoluteFill style={{background: '#3d4a8f', fontFamily: "'Noto Sans Bengali','Hind Siliguri',sans-serif"}}>
      <svg width={720} height={1280} viewBox="0 0 720 1280">
        <defs>
          <radialGradient id="ffGlow">
            <stop offset="0%" stopColor="#fff3a0" stopOpacity={0.9} />
            <stop offset="45%" stopColor="#ffe98a" stopOpacity={0.38} />
            <stop offset="100%" stopColor="#ffe98a" stopOpacity={0} />
          </radialGradient>
          <radialGradient id="vig" cx="50%" cy="44%" r="78%">
            <stop offset="62%" stopColor="#000" stopOpacity={0} />
            <stop offset="100%" stopColor="#1d1030" stopOpacity={0.34} />
          </radialGradient>
        </defs>
        <g transform={`translate(${360 + camX} ${720 + camY}) scale(${camScale}) translate(-360 -720)`}>
          <Background t={t} cam={walkP} />

          {/* contact shadows */}
          <ellipse cx={boyX + 6} cy={groundY + 8} rx={86 - boyHop * 0.5} ry={17} fill="#14301f" opacity={0.42 - boyHop * 0.008} />
          <ellipse cx={catX + 4} cy={groundY + 8} rx={Math.max(44, 96 - airH * 0.3)} ry={15}
            fill="#14301f" opacity={Math.max(0.14, 0.42 - airH * 0.0016)} />

          {/* cat */}
          <g transform={`translate(${catX} ${groundY - airH - endHop}) scale(${catSquashX} ${catSquashY})`}>
            <Cat
              swing={Math.sin(stepPhase * 1.35 + 0.7) * walking + (airP > 0 && airP < 1 ? 0.55 : 0)}
              bob={-Math.abs(Math.cos(stepPhase * 1.35)) * 6 * walking}
              mouth={mouthAt(t, 'cat')}
              blink={blinkAt(t, 1.35)}
              lookX={interpolate(lookUp, [0, 1], [0.3, 0.9])}
              lookY={interpolate(lookUp, [0, 1], [0, -0.95])}
              tailSway={Math.sin(t * 3.1) * 9 + catHappy * Math.sin(t * 7) * 7}
              earPerk={surprise}
              happy={catHappy}
            />
          </g>

          {/* boy */}
          <g transform={`translate(${boyX} ${groundY - boyHop}) scale(1 ${1 + Math.sin(seg(t, 9.35, 10) * Math.PI) * 0.03})`}>
            <Boy
              swing={swing}
              bob={bob - surprise * 4}
              point={point}
              surprise={surprise}
              mouth={mouthAt(t, 'boy')}
              blink={blinkAt(t, 0.4)}
              lookX={boyLookX}
              lookY={boyLookY}
              hairBounce={Math.sin(stepPhase * 2 - 0.9) * 3.4 * walking}
              smile={seg(t, 5.8, 6.6)}
            />
          </g>

          <Firefly t={t} appear={seg(t, 2.15, 2.5)} />
          <Foreground t={t} cam={walkP} />
        </g>
        <rect x={0} y={0} width={720} height={1280} fill="url(#vig)" />
      </svg>

      {/* style-test tag */}
      <div style={{
        position: 'absolute', top: 44, left: 40, opacity: tagOpacity,
        background: 'rgba(29,16,48,0.55)', color: '#ffe9a8', borderRadius: 999,
        padding: '8px 22px', fontSize: 27, fontWeight: 700, letterSpacing: 0.4,
        border: '2px solid rgba(255,233,168,0.55)',
      }}>
        স্টাইল টেস্ট
      </div>

      {/* karaoke subtitle */}
      {activeLine && (() => {
        const words = activeLine.text.split(' ');
        const weights = words.map((w) => Math.max(2, w.length));
        const totalW = weights.reduce((a, b) => a + b, 0);
        const prog = clamp01((t - activeLine.start) / activeLine.duration);
        let acc = 0;
        const pop = backOut(seg(t, activeLine.start, activeLine.start + 0.28));
        return (
          <div style={{
            position: 'absolute', left: 0, right: 0, bottom: 52,
            display: 'flex', justifyContent: 'center',
            transform: `scale(${0.92 + pop * 0.08})`, opacity: pop,
          }}>
            <div style={{
              background: 'rgba(24,14,38,0.72)', borderRadius: 26, padding: '11px 24px 13px',
              maxWidth: 664, textAlign: 'center', boxShadow: '0 10px 34px rgba(0,0,0,0.35)',
              border: '2px solid rgba(255,255,255,0.16)',
            }}>
              <span style={{
                display: 'inline-block', verticalAlign: 'middle', marginRight: 12,
                background: activeLine.speaker === 'boy' ? '#f2603e' : '#f68b2e', color: '#fff',
                borderRadius: 999, padding: '2px 15px 4px', fontSize: 23, fontWeight: 800,
              }}>
                {activeLine.speaker === 'boy' ? 'ছেলেটি' : 'বিড়ালটি'}
              </span>
              {words.map((w, i) => {
                const startW = acc / totalW; acc += weights[i];
                const on = prog >= startW;
                return (
                  <span key={i} style={{
                    fontSize: 35, fontWeight: 800, lineHeight: 1.35,
                    color: on ? '#ffd166' : 'rgba(255,255,255,0.88)',
                    textShadow: on ? '0 2px 14px rgba(255,209,102,0.55)' : 'none',
                  }}>{w}{i < words.length - 1 ? ' ' : ''}</span>
                );
              })}
            </div>
          </div>
        );
      })()}

      {/* end beat */}
      <div style={{
        position: 'absolute', left: 0, right: 0, bottom: 56, textAlign: 'center',
        opacity: seg(t, total - 1.15, total - 0.75),
        transform: `translateY(${(1 - easeOut(seg(t, total - 1.15, total - 0.7))) * 16}px)`,
        color: '#fff', fontSize: 36, fontWeight: 800,
        textShadow: '0 3px 18px rgba(0,0,0,0.6)',
      }}>
        কেমন লাগলো নতুন স্টাইল? ✨
      </div>
    </AbsoluteFill>
  );
};
