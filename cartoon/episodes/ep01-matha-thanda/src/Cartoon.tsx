import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, Easing} from 'remotion';
import {Boy, Cat, Mini} from './characters';
import {Background, Foreground, PondFront} from './scene';
import timeline from './timeline.json';

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const seg = (t: number, a: number, b: number) => clamp01((t - a) / (b - a));
const ease = (v: number) => Easing.inOut(Easing.cubic)(clamp01(v));
const easeOut = (v: number) => Easing.out(Easing.cubic)(clamp01(v));
const backOut = (v: number) => Easing.out(Easing.back(1.9))(clamp01(v));
const E = timeline.events;
const L = timeline.lines;

// keyframe track with eased segments
const track = (t: number, keys: [number, number][]) => {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (t <= keys[i][0]) {
      const [t0, v0] = keys[i - 1], [t1, v1] = keys[i];
      return v0 + (v1 - v0) * ease((t - t0) / Math.max(0.001, t1 - t0));
    }
  }
  return keys[keys.length - 1][1];
};

const blinkAt = (t: number, offset: number) => {
  const c = (t + offset) % 2.9;
  return c < 0.16 ? Math.sin((c / 0.16) * Math.PI) : 0;
};
const mouthAt = (t: number, speaker: string) => {
  const line = L.find((l) => l.speaker === speaker && t >= l.start && t <= l.end);
  if (!line) return 0;
  const f = Math.floor((t - line.start) * timeline.fps);
  const env = line.envelope as number[];
  const v = (env[f - 1] ?? 0) * 0.25 + (env[f] ?? 0) * 0.5 + (env[f + 1] ?? 0) * 0.25;
  return clamp01(v * 1.3);
};
const speaking = (t: number, speaker: string) =>
  L.some((l) => l.speaker === speaker && t >= l.start && t <= l.end) ? 1 : 0;

const Fish: React.FC<{flop: number}> = ({flop}) => (
  <g transform={`rotate(${flop})`}>
    <path d="M -46 0 Q -18 -26 22 -20 Q 52 -12 58 0 Q 52 12 22 20 Q -18 26 -46 0 Z"
      fill="#7fd4e8" stroke="#38222e" strokeWidth={4.5} strokeLinejoin="round" />
    <path d="M -44 0 L -72 -24 Q -64 0 -72 24 Z" fill="#4aa8c9" stroke="#38222e" strokeWidth={4.5} strokeLinejoin="round" />
    <path d="M -6 -19 Q 6 -36 24 -30 Q 18 -18 8 -14 Z" fill="#4aa8c9" stroke="#38222e" strokeWidth={4} strokeLinejoin="round" />
    <path d="M 18 -18 Q 10 0 18 18 M 34 -14 Q 28 0 34 14" fill="none" stroke="#4aa8c9" strokeWidth={4} strokeLinecap="round" />
    <circle cx={40} cy={-5} r={6} fill="#241318" />
    <circle cx={42} cy={-7} r={2.2} fill="#fff" />
    <path d="M 50 8 Q 44 13 38 10" fill="none" stroke="#38222e" strokeWidth={3.5} strokeLinecap="round" />
    <ellipse cx={28} cy={7} rx={7} ry={4.5} fill="#ffb3c4" opacity={0.85} />
  </g>
);

const Splash: React.FC<{t: number; at: number; x: number; y: number; s?: number}> = ({t, at, x, y, s = 1}) => {
  const p = seg(t, at, at + 0.85);
  if (p <= 0 || p >= 1) return null;
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`} opacity={1 - p * 0.85}>
      {Array.from({length: 18}).map((_, i) => {
        const ang = (-165 + i * 10.5) * Math.PI / 180;
        const dist = (46 + (i % 5) * 26) * easeOut(p);
        const dx = Math.cos(ang) * dist;
        const dy = Math.sin(ang) * dist * 0.92 + p * p * 130;
        return <circle key={i} cx={dx} cy={dy} r={7.5 - p * 3.5 - (i % 3)} fill={i % 3 ? '#bfeaff' : '#ffffff'} />;
      })}
      <ellipse cx={0} cy={6} rx={34 + p * 88} ry={9 + p * 7} fill="none" stroke="#eaf9ff" strokeWidth={5} opacity={0.85 - p * 0.6} />
      <ellipse cx={0} cy={8} rx={16 + p * 52} ry={6 + p * 5} fill="none" stroke="#ffffff" strokeWidth={4} opacity={0.8 - p * 0.55} />
    </g>
  );
};

const Kite: React.FC<{t: number; tangled: number; fly: number}> = ({t, tangled, fly}) => {
  const x = 545 + Math.sin(t * 1.7) * 16 + fly * 60;
  const y = 330 + Math.sin(t * 2.3) * 13 - fly * 150;
  const rot = Math.sin(t * 2.1) * 9 + tangled * Math.sin(t * 7) * 5;
  return (
    <g>
      {/* string to Arif's spool (approx 300,760) with tangled loops */}
      <path d={`M 302 762 Q ${380 + tangled * 30} ${600 + tangled * 40} ${x - 60} ${y + 150} Q ${x - 20} ${y + 80} ${x} ${y + 34}`}
        fill="none" stroke="#fff7ec" strokeWidth={3.4} opacity={0.95} />
      {tangled > 0.1 && (
        <g opacity={tangled} fill="none" stroke="#ffe9a8" strokeWidth={3.6}>
          <circle cx={392} cy={612} r={26} />
          <circle cx={418} cy={592} r={19} />
          <path d="M 368 630 Q 404 566 442 618 Q 404 648 376 606" />
        </g>
      )}
      <g transform={`translate(${x} ${y}) rotate(${rot})`}>
        <path d="M 0 -72 L 52 0 L 0 86 L -52 0 Z" fill="#ff5d73" stroke="#38222e" strokeWidth={5} strokeLinejoin="round" />
        <path d="M 0 -72 L 52 0 L 0 0 Z" fill="#ffd166" />
        <path d="M 0 86 L -52 0 L 0 0 Z" fill="#4ecdc4" />
        <path d="M 0 -72 L 0 86 M -52 0 L 52 0" stroke="#38222e" strokeWidth={3.5} />
        <circle r={9} fill="#fff" stroke="#38222e" strokeWidth={3.5} />
        <path d={`M 0 86 Q ${Math.sin(t * 3.4) * 22} 140 ${Math.sin(t * 3.4 + 1) * 30} 196`}
          fill="none" stroke="#38222e" strokeWidth={3.4} />
        {[0, 1, 2].map((i) => (
          <g key={i} transform={`translate(${Math.sin(t * 3.4 + i * 0.55) * (16 + i * 7)} ${118 + i * 34}) rotate(${Math.sin(t * 4 + i) * 24})`}>
            <path d="M 0 0 L -17 -10 L -15 10 Z M 0 0 L 17 -10 L 15 10 Z" fill={['#ffd166', '#4ecdc4', '#ff8fab'][i]}
              stroke="#38222e" strokeWidth={3} strokeLinejoin="round" />
          </g>
        ))}
      </g>
    </g>
  );
};

const PawPrint: React.FC<{x: number; y: number; s: number; o: number; rot: number}> = ({x, y, s, o, rot}) => (
  <g transform={`translate(${x} ${y}) rotate(${rot}) scale(${s})`} opacity={o} fill="#fff3e2">
    <ellipse cx={0} cy={8} rx={15} ry={11.5} />
    <circle cx={-17} cy={-6} r={6.2} /><circle cx={-6} cy={-12} r={6.5} />
    <circle cx={6} cy={-12} r={6.5} /><circle cx={17} cy={-6} r={6.2} />
  </g>
);

export const Cartoon: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const total = timeline.totalDuration;
  const fb = E.flashback, out = E.outroStart;

  // day (afternoon) during story, sunset for hook flash + outro
  const day = seg(t, fb, fb + 0.8) * (1 - seg(t, out - 0.4, out + 0.9));

  // --- Puchu staging ---
  const puchuX = track(t, [
    [0, 292], [fb, 292], [fb + 0.7, 478], [E.runStart, 478],
    [L[6].end, 322], [E.arifEnter, 322], [L[9].start, 428],
    [out, 428], [out + 0.9, 372], [total, 372],
  ]);
  const emerge = easeOut(seg(t, E.hookSplash, E.hookSplash + 0.55));
  const dunkTilt = track(t, [
    [0, 0], [E.dunkStart, 0], [E.dunkSplash + 0.15, -34],
    [E.emerge, -34], [E.emerge + 0.45, 6], [E.emerge + 0.8, 0], [total, 0],
  ]);
  const dunkDip = track(t, [
    [0, 0], [E.dunkStart, 0], [E.dunkSplash + 0.15, 46],
    [E.emerge, 46], [E.emerge + 0.45, -16], [E.emerge + 0.85, 0], [total, 0],
  ]);
  const running = seg(t, E.runStart, E.runStart + 0.3) * (1 - seg(t, L[6].end - 0.25, L[6].end + 0.15));
  const runPhase = t * 13;
  const outroJump = t > out + 0.55 && t < out + 1.5
    ? Math.sin(seg(t, out + 0.55, out + 1.5) * Math.PI) * 74 : 0;
  const puchuY = 1012 + (1 - emerge) * 86 * (t < fb ? 1 : 0) + dunkDip
    - Math.abs(Math.sin(runPhase)) * 13 * running - outroJump;
  const puchuSquash = 1 - seg(t, out + 0.3, out + 0.55) * (1 - seg(t, out + 0.55, out + 0.8)) * 0.22
    - (t > out + 1.5 && t < out + 1.95 ? Math.sin(seg(t, out + 1.5, out + 1.95) * Math.PI) * 0.18 : 0);
  const wet = seg(t, E.emerge, E.emerge + 0.4) * (1 - seg(t, out, out + 0.6));
  const shake = wet > 0 && t < L[9].start ? Math.sin(t * 26) * 3.2 * wet : 0;
  const puchuSurprise = Math.max(
    seg(t, L[4].start, L[4].start + 0.4) * (1 - seg(t, L[4].end, L[5].start)),
    seg(t, E.emerge, E.emerge + 0.3) * (1 - seg(t, L[8].start, L[8].end)),
  );

  // fish on head: hook + after dunk until it jumps back
  const fishOn = (t < fb ? emerge : 0) + seg(t, E.emerge + 0.18, E.emerge + 0.4) * (1 - seg(t, E.fishJump, E.fishJump + 0.12));
  const fishJumpP = seg(t, E.fishJump, E.fishJump + 0.85);
  const fishX = puchuX + 88 + fishJumpP * 150;
  const fishY = puchuY - 208 - Math.sin(fishJumpP * Math.PI) * 150 + fishJumpP * 196;
  const fishRot = Math.sin(t * 9) * 13 * (fishOn > 0 ? 1 : 0) + fishJumpP * 320;

  // --- Arif staging ---
  const arifIn = seg(t, fb + 0.25, fb + 0.75);
  const arifX = track(t, [
    [0, 238], [E.arifEnter, 238], [L[9].start, 212], [out, 212], [out + 0.9, 176], [total, 176],
  ]);
  const arifWalk = seg(t, E.arifEnter, E.arifEnter + 0.25) * (1 - seg(t, L[9].start - 0.2, L[9].start + 0.15));
  const arifAngry = seg(t, L[1].start, L[1].start + 0.5) * (1 - seg(t, L[3].start, L[3].start + 0.9));
  const arifLaugh = Math.max(
    seg(t, L[8].end, L[9].start + 0.6) * (1 - seg(t, L[9].start + 1.6, L[9].start + 2.4)),
    seg(t, L[10].start, L[10].start + 0.5) * (1 - seg(t, L[11].start, L[11].start + 0.6)),
  );
  const arifPoint = Math.max(
    backOut(seg(t, L[9].start + 0.4, L[9].start + 0.9)) * (1 - seg(t, L[10].start, L[10].start + 0.5)),
    backOut(seg(t, E.kiteFly, E.kiteFly + 0.5)) * (1 - seg(t, out - 0.5, out)),
  );
  const arifWave = t > out + 0.7 ? Math.sin(t * 7.5) : undefined;

  // --- Mini staging ---
  const miniX = track(t, [
    [0, 566], [fb, 566], [fb + 0.7, 626], [E.runStart + 0.5, 626],
    [L[6].end + 0.5, 602], [out, 602], [out + 0.9, 562], [total, 562],
  ]);
  const miniHopRun = running * Math.abs(Math.sin(t * 8.6)) * 44;
  const miniLaugh = Math.max(
    seg(t, L[0].start + 0.7, L[0].start + 1.2) * (1 - seg(t, fb - 0.3, fb)),
    seg(t, L[8].start - 0.4, L[8].start + 0.2) * (1 - seg(t, L[9].start + 0.8, L[9].start + 1.8)),
  );
  const miniHop = miniHopRun + miniLaugh * Math.abs(Math.sin(t * 9.5)) * 30
    + (t > out + 0.8 ? Math.abs(Math.sin((t - out) * 5.2)) * 34 * seg(t, out + 0.8, out + 1.3) : 0)
    + Math.abs(Math.sin(t * 2.2)) * 5;
  const miniY = 1024 - miniHop;
  const miniSquash = 1 - miniLaugh * Math.abs(Math.cos(t * 9.5)) * 0.1 - running * Math.abs(Math.cos(t * 8.6)) * 0.08;

  // --- kite ---
  const kiteIn = seg(t, fb + 0.3, fb + 0.9) * (1 - seg(t, out - 0.6, out));
  const tangled = seg(t, fb + 0.6, fb + 1.2) * (1 - seg(t, E.kiteFly, E.kiteFly + 0.8));
  const kiteFly = ease(seg(t, E.kiteFly, E.kiteFly + 2.2));

  // --- camera ---
  const camScale = track(t, [
    [0, 1.13], [fb, 1.13], [fb + 0.9, 1.0], [E.dunkStart, 1.04],
    [E.emerge + 0.4, 1.15], [L[9].start, 1.06], [E.moral, 1.03], [out + 0.8, 1.0], [total, 1.02],
  ]);
  const camX = track(t, [[0, -18], [fb + 0.9, 0], [E.emerge, -10], [L[9].start, 6], [out, 0], [total, 0]]);
  const camY = track(t, [[0, 46], [fb + 0.9, 8], [E.emerge, 52], [L[9].start, 26], [out, 0], [total, 0]]);

  const activeLine = L.find((l) => t >= l.start - 0.06 && t <= l.end + 0.22 && !l.outro);
  const hookText = seg(t, 0.65, 1.05) * (1 - seg(t, fb - 0.45, fb));
  const flashTag = seg(t, fb + 0.15, fb + 0.6) * (1 - seg(t, fb + 2.1, fb + 2.7));
  const whiteFlash = Math.max(
    seg(t, fb - 0.12, fb + 0.05) * (1 - seg(t, fb + 0.05, fb + 0.5)),
    seg(t, out - 0.12, out + 0.05) * (1 - seg(t, out + 0.05, out + 0.55)),
  ) * 0.85;
  const moralIn = seg(t, E.moral, E.moral + 0.5) * (1 - seg(t, out - 0.25, out + 0.2));
  const titlePop = backOut(seg(t, E.titleIn, E.titleIn + 0.75));
  const tagIn = easeOut(seg(t, E.titleIn + 0.55, E.titleIn + 1.15));

  const names: Record<string, {label: string; color: string}> = {
    arif: {label: 'আরিফ', color: '#f2603e'},
    puchu: {label: 'পুচু', color: '#f68b2e'},
    mini: {label: 'মিনি', color: '#f27d98'},
  };

  return (
    <AbsoluteFill style={{background: '#3d4a8f', fontFamily: "'Noto Sans Bengali','Hind Siliguri',sans-serif"}}>
      <svg width={720} height={1280} viewBox="0 0 720 1280">
        <defs>
          <radialGradient id="vig" cx="50%" cy="44%" r="78%">
            <stop offset="62%" stopColor="#000" stopOpacity={0} />
            <stop offset="100%" stopColor="#1d1030" stopOpacity={0.3} />
          </radialGradient>
          <radialGradient id="ffGlow2">
            <stop offset="0%" stopColor="#fff3a0" stopOpacity={0.95} />
            <stop offset="45%" stopColor="#ffe98a" stopOpacity={0.4} />
            <stop offset="100%" stopColor="#ffe98a" stopOpacity={0} />
          </radialGradient>
        </defs>
        <g transform={`translate(${360 + camX} ${700 + camY}) scale(${camScale}) translate(-360 -700)`}>
          <Background t={t} cam={0.35} day={day} />
          <PondFront t={t} />

          {kiteIn > 0 && <g opacity={kiteIn}><Kite t={t} tangled={tangled} fly={kiteFly} /></g>}

          {/* shadows */}
          <ellipse cx={puchuX + 6} cy={1018} rx={92} ry={15} fill="#14301f" opacity={0.34} />
          {arifIn > 0 && <ellipse cx={arifX + 6} cy={1042} rx={80} ry={15} fill="#14301f" opacity={0.36 * arifIn} />}
          <ellipse cx={miniX} cy={1030} rx={58} ry={12} fill="#14301f" opacity={0.32} />

          {/* Mini */}
          <g transform={`translate(${miniX} ${miniY}) scale(0.8 ${0.8 * miniSquash})`}>
            <Mini
              mouth={Math.max(mouthAt(t, 'mini'), miniLaugh * (0.45 + 0.4 * Math.abs(Math.sin(t * 9.5))))}
              blink={blinkAt(t, 2.1)}
              lookX={t < fb ? -0.8 : speaking(t, 'mini') ? -0.5 : -0.35}
              lookY={-0.15}
              earFlop={running * 0.8 + miniLaugh * 0.35}
              happy={Math.max(miniLaugh, seg(t, out, out + 1))}
            />
          </g>

          {/* Arif */}
          {arifIn > 0 && (
            <g opacity={arifIn} transform={`translate(${arifX} ${1036 - arifLaugh * Math.abs(Math.sin(t * 8)) * 9}) scale(0.93)`}>
              <Boy
                swing={Math.sin(t * 10.5) * arifWalk}
                bob={-Math.abs(Math.cos(t * 10.5)) * 8 * arifWalk - arifLaugh * 3}
                point={arifPoint}
                surprise={Math.max(seg(t, E.emerge, E.emerge + 0.35) * (1 - seg(t, L[9].start, L[9].start + 0.7)), arifLaugh * 0.35)}
                mouth={Math.max(mouthAt(t, 'arif'), arifLaugh * (0.5 + 0.35 * Math.abs(Math.sin(t * 8))))}
                blink={blinkAt(t, 0.4)}
                lookX={t > out ? 0 : 0.72}
                lookY={kiteFly > 0.3 && t < out ? -0.85 : -0.1}
                hairBounce={Math.sin(t * 10.5 * 2) * 3 * arifWalk + shake * 0.4}
                smile={Math.max(seg(t, L[3].start, L[3].end) * (1 - seg(t, L[4].start, L[4].end)), arifLaugh, seg(t, L[11].start, L[11].end))}
                angry={arifAngry}
                wave={arifWave}
              />
              {/* kite spool in left hand */}
              {t < out && (
                <g transform="translate(-80 -208) rotate(18)">
                  <rect x={-9} y={-34} width={18} height={68} rx={7} fill="#c98d54" stroke="#38222e" strokeWidth={4} />
                  {[-22, -11, 0, 11, 22].map((y) => (
                    <path key={y} d={`M -9 ${y} Q 0 ${y + 5} 9 ${y}`} fill="none" stroke="#fff7ec" strokeWidth={4} />
                  ))}
                  <circle cy={-38} r={11} fill="#8a5a33" stroke="#38222e" strokeWidth={4} />
                  <circle cy={38} r={11} fill="#8a5a33" stroke="#38222e" strokeWidth={4} />
                </g>
              )}
            </g>
          )}

          {/* Puchu */}
          <g transform={`translate(${puchuX + shake} ${puchuY}) rotate(${dunkTilt} 0 -40) scale(${2 - puchuSquash > 1.12 ? 1.06 : 1 / Math.sqrt(puchuSquash)} ${puchuSquash}) scale(0.96)`}>
            <Cat
              swing={Math.sin(runPhase) * running}
              bob={-Math.abs(Math.cos(runPhase)) * 6 * running + Math.sin(t * 2.4) * 2.2}
              mouth={Math.max(mouthAt(t, 'puchu'), puchuSurprise * 0.55)}
              blink={blinkAt(t, 1.35)}
              lookX={t < fb ? 0.15 : speaking(t, 'arif') ? -0.8 : t > out ? 0 : -0.3}
              lookY={puchuSurprise * -0.5 + (fishOn > 0.4 ? -0.75 : 0)}
              tailSway={Math.sin(t * 3.1) * 9 + running * Math.sin(t * 11) * 12 + seg(t, out, out + 1) * Math.sin(t * 8) * 10}
              earPerk={puchuSurprise}
              happy={Math.max(seg(t, L[10].start, L[10].end) * 0.7, seg(t, out, out + 1))}
            />
            {/* wet droplets */}
            {wet > 0.05 && Array.from({length: 12}).map((_, i) => {
              const dx = -70 + (i * 37) % 190, dy = -190 + ((t * 260 + i * 53) % 170);
              return <circle key={'wd' + i} cx={dx} cy={dy} r={4.6} fill="#bfeaff" opacity={wet * 0.9} />;
            })}
          </g>

          {/* fish */}
          {(fishOn > 0.03 || (fishJumpP > 0 && fishJumpP < 1)) && (
            <g transform={`translate(${fishX} ${fishY})`} opacity={Math.max(fishOn, fishJumpP > 0 && fishJumpP < 1 ? 1 : 0)}>
              <Fish flop={fishRot} />
            </g>
          )}

          <Splash t={t} at={E.hookSplash} x={392} y={972} s={1.15} />
          <Splash t={t} at={E.dunkSplash} x={428} y={976} s={1.25} />
          <Splash t={t} at={E.emerge} x={420} y={970} s={1.1} />
          <Splash t={t} at={E.fishJump + 0.8} x={566} y={1006} s={0.95} />

          {/* outro paw-prints hopping across */}
          {t > out && Array.from({length: 7}).map((_, i) => {
            const p = seg(t, out + 0.12 + i * 0.16, out + 0.5 + i * 0.16);
            const x = 66 + i * 96;
            const y = 1092 - Math.sin(p * Math.PI) * 42 + (i % 2) * 26;
            return <PawPrint key={'pp' + i} x={x} y={y} s={0.75 + p * 0.35} o={p * 0.95} rot={-18 + i * 6} />;
          })}

          {/* outro fireflies + sparkles */}
          {t > out && Array.from({length: 26}).map((_, i) => {
            const x = 40 + ((i * 173) % 640) + Math.sin(t * 1.6 + i * 2.1) * 22;
            const y = 240 + ((i * 211) % 720) + Math.cos(t * 2.1 + i * 1.7) * 18;
            const tw = 0.35 + 0.65 * Math.abs(Math.sin(t * 3.2 + i * 1.9));
            return (
              <g key={'ff' + i} opacity={seg(t, out + 0.3, out + 1.2) * tw}>
                <circle cx={x} cy={y} r={17} fill="url(#ffGlow2)" />
                <circle cx={x} cy={y} r={3.6} fill="#fff3a0" />
              </g>
            );
          })}

          <Foreground t={t} cam={0.35} />
        </g>
        <rect x={0} y={0} width={720} height={1280} fill="url(#vig)" />
        {whiteFlash > 0.01 && <rect x={0} y={0} width={720} height={1280} fill="#fff8ec" opacity={whiteFlash} />}
      </svg>

      {/* hook question */}
      <div style={{
        position: 'absolute', top: 74, left: 0, right: 0, textAlign: 'center',
        opacity: hookText, transform: `scale(${0.8 + backOut(hookText) * 0.2}) rotate(-2deg)`,
        color: '#fff', fontSize: 50, padding: '0 24px', fontWeight: 900, lineHeight: 1.25,
        textShadow: '0 4px 0 #b9331d, 0 8px 30px rgba(0,0,0,0.55)',
      }}>
        মাথা ঠান্ডা মানে কী?!
      </div>

      {/* flashback tag */}
      <div style={{
        position: 'absolute', top: 52, left: 40, opacity: flashTag,
        background: 'rgba(24,14,38,0.62)', color: '#ffe9a8', borderRadius: 999,
        padding: '8px 24px', fontSize: 29, fontWeight: 800,
        border: '2px solid rgba(255,233,168,0.55)',
      }}>
        কিছুক্ষণ আগে...
      </div>

      {/* moral */}
      <div style={{
        position: 'absolute', left: 0, right: 0, bottom: 150, textAlign: 'center',
        opacity: moralIn, transform: `translateY(${(1 - easeOut(moralIn)) * 22}px)`,
      }}>
        <span style={{
          background: 'rgba(24,14,38,0.72)', color: '#ffe9a8', borderRadius: 999,
          padding: '12px 34px', fontSize: 35, fontWeight: 800,
          border: '2px solid rgba(255,233,168,0.6)', boxShadow: '0 10px 34px rgba(0,0,0,0.35)',
        }}>
          🌿 রাগ উঠলে শান্ত থাকো, কাজ সহজ হবে।
        </span>
      </div>

      {/* outro title */}
      {t > out && (
        <div style={{position: 'absolute', top: 118, left: 0, right: 0, textAlign: 'center'}}>
          <div style={{
            opacity: Math.min(1, titlePop * 1.6),
            transform: `scale(${0.55 + titlePop * 0.45}) rotate(${(1 - titlePop) * -4}deg)`,
            color: '#fff', fontSize: 84, fontWeight: 900, lineHeight: 1.3,
            textShadow: '0 5px 0 #b9331d, 0 10px 38px rgba(0,0,0,0.6)',
          }}>
            পুচুর উল্টা বুঝ
          </div>
          <div style={{
            opacity: tagIn, transform: `translateY(${(1 - tagIn) * 18}px)`,
            color: '#ffe9a8', fontSize: 36, fontWeight: 800, marginTop: 10,
            textShadow: '0 3px 18px rgba(0,0,0,0.65)',
          }}>
            প্রতিদিন হাসির কার্টুন গল্প, সব বাংলায়!
          </div>
        </div>
      )}

      {/* karaoke subtitle */}
      {activeLine && (() => {
        const words = activeLine.text.split(' ');
        const weights = words.map((w) => Math.max(2, w.length));
        const totalW = weights.reduce((a, b) => a + b, 0);
        const prog = clamp01((t - activeLine.start) / activeLine.duration);
        let acc = 0;
        const pop = backOut(seg(t, activeLine.start, activeLine.start + 0.28));
        const nm = names[activeLine.speaker];
        return (
          <div style={{
            position: 'absolute', left: 0, right: 0, bottom: 52,
            display: 'flex', justifyContent: 'center',
            transform: `scale(${0.92 + pop * 0.08})`, opacity: pop,
          }}>
            <div style={{
              background: 'rgba(24,14,38,0.74)', borderRadius: 26, padding: '11px 24px 13px',
              maxWidth: 664, textAlign: 'center', boxShadow: '0 10px 34px rgba(0,0,0,0.35)',
              border: '2px solid rgba(255,255,255,0.16)',
            }}>
              <span style={{
                display: 'inline-block', verticalAlign: 'middle', marginRight: 12,
                background: nm.color, color: '#fff',
                borderRadius: 999, padding: '2px 16px 4px', fontSize: 24, fontWeight: 800,
              }}>
                {nm.label}
              </span>
              {words.map((w, i) => {
                const startW = acc / totalW; acc += weights[i];
                const on = prog >= startW;
                return (
                  <span key={i} style={{
                    fontSize: 35, fontWeight: 800, lineHeight: 1.38,
                    color: on ? '#ffd166' : 'rgba(255,255,255,0.88)',
                    textShadow: on ? '0 2px 14px rgba(255,209,102,0.55)' : 'none',
                  }}>{w}{i < words.length - 1 ? ' ' : ''}</span>
                );
              })}
            </div>
          </div>
        );
      })()}
    </AbsoluteFill>
  );
};
