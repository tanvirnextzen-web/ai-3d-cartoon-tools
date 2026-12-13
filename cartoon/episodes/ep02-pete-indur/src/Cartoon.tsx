import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate, Easing} from 'remotion';
import {Boy, Cat, Mini, Ma} from './characters';
import {Background, Foreground, WaterPot} from './scene';
import timeline from './timeline.json';

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const seg = (t: number, a: number, b: number) => clamp01((t - a) / (b - a));
const ease = (v: number) => Easing.inOut(Easing.cubic)(clamp01(v));
const easeOut = (v: number) => Easing.out(Easing.cubic)(clamp01(v));
const backOut = (v: number) => Easing.out(Easing.back(1.9))(clamp01(v));
const E = timeline.events;
const L = timeline.lines;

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
// linear travel track: constant speed so leg cycle matches ground movement
const travel = (t: number, keys: [number, number][]) => {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (t <= keys[i][0]) {
      const [t0, v0] = keys[i - 1], [t1, v1] = keys[i];
      const p = (t - t0) / Math.max(0.001, t1 - t0);
      const e = p < 0.18 ? (p / 0.18) * (p / 0.18) * 0.18 : p > 0.85 ? 1 - (1 - p) * (1 - p) / 0.15 : p;
      return v0 + (v1 - v0) * clamp01(e);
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

const Fish: React.FC<{flop: number; s?: number}> = ({flop, s = 1}) => (
  <g transform={`rotate(${flop}) scale(${s})`}>
    <path d="M -46 0 Q -18 -26 22 -20 Q 52 -12 58 0 Q 52 12 22 20 Q -18 26 -46 0 Z"
      fill="#7fd4e8" stroke="#38222e" strokeWidth={4.5} strokeLinejoin="round" />
    <path d="M -44 0 L -72 -24 Q -64 0 -72 24 Z" fill="#4aa8c9" stroke="#38222e" strokeWidth={4.5} strokeLinejoin="round" />
    <circle cx={40} cy={-5} r={6} fill="#241318" /><circle cx={42} cy={-7} r={2.2} fill="#fff" />
    <ellipse cx={28} cy={7} rx={7} ry={4.5} fill="#ffb3c4" opacity={0.85} />
  </g>
);

const Splash: React.FC<{t: number; at: number; x: number; y: number; s?: number; dir?: number}> =
({t, at, x, y, s = 1, dir = 1}) => {
  const p = seg(t, at, at + 0.9);
  if (p <= 0 || p >= 1) return null;
  return (
    <g transform={`translate(${x} ${y}) scale(${s * dir} ${s})`} opacity={1 - p * 0.8}>
      {Array.from({length: 30}).map((_, i) => {
        const ang = (-175 + i * 6.4) * Math.PI / 180;
        const dist = (64 + (i % 6) * 34) * easeOut(p);
        const dx = Math.cos(ang) * dist + p * 60;
        const dy = Math.sin(ang) * dist * 0.95 + p * p * 210;
        return <circle key={i} cx={dx} cy={dy} r={9.5 - p * 3.5 - (i % 3)} fill={i % 3 ? '#bfeaff' : '#ffffff'} />;
      })}
      <path d={`M 0 0 Q ${70 + p * 60} ${-90 - p * 30} ${130 + p * 70} ${60 + p * 90}`}
        fill="none" stroke="#bfeaff" strokeWidth={13 - p * 7} strokeLinecap="round" opacity={0.75 - p * 0.5} />
    </g>
  );
};

// belly rumble arcs
const Rumble: React.FC<{t: number; at: number; x: number; y: number; s?: number}> = ({t, at, x, y, s = 1}) => {
  const p = seg(t, at, at + 0.95);
  if (p <= 0 || p >= 1) return null;
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`} opacity={(1 - p) * 0.95}
      fill="none" stroke="#ff9e5e" strokeWidth={7} strokeLinecap="round">
      {[0, 1, 2].map((i) => {
        const r = 26 + p * 74 + i * 26;
        return <path key={i} d={`M ${r * 0.72} ${-r * 0.72} A ${r} ${r} 0 0 1 ${r * 0.72} ${r * 0.72}`} opacity={1 - i * 0.28} />;
      })}
      <text x={52} y={-84} fontSize={46} fontWeight={900} fill="#b9331d" stroke="none"
        transform={`rotate(-8 66 -58) scale(${0.7 + backOut(p) * 0.45})`}>গুড়গুড়!</text>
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

// basket trap with fish bait + prop stick
const Trap: React.FC<{t: number; fallen: number}> = ({t, fallen}) => (
  <g>
    <ellipse cx={0} cy={6} rx={72} ry={12} fill="#7d4a26" opacity={0.35} />
    <g transform={`translate(6 -8) rotate(${Math.sin(t * 9) * 6})`}><Fish flop={0} s={0.62} /></g>
    <g transform={`rotate(${-13 * (1 - fallen) - fallen * 3} 58 0)`}>
      <path d="M -64 0 Q -58 -76 0 -86 Q 58 -76 64 0 Z" fill="#d9a45b" stroke="#8a5a1e" strokeWidth={5.5} strokeLinejoin="round" />
      {[-44, -22, 0, 22, 44].map((x) => (
        <path key={x} d={`M ${x} -4 Q ${x * 0.8} -48 ${x * 0.55} ${-80 + Math.abs(x) * 0.35}`}
          fill="none" stroke="#a8742c" strokeWidth={5} opacity={0.8} />
      ))}
      {[-58, -38, -18].map((y) => (
        <path key={y} d={`M ${-62 + (y + 58) * 0.35} ${y} Q 0 ${y - 16} ${62 - (y + 58) * 0.35} ${y}`}
          fill="none" stroke="#a8742c" strokeWidth={5} opacity={0.8} />
      ))}
      <path d="M -64 0 Q 0 12 64 0" fill="none" stroke="#8a5a1e" strokeWidth={7} strokeLinecap="round" />
    </g>
    {fallen < 0.5 && (
      <path d="M 52 -34 L 78 2" stroke="#7d5236" strokeWidth={8} strokeLinecap="round" />
    )}
  </g>
);

export const Cartoon: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const total = timeline.totalDuration;
  const fb = E.flashback, out = E.outroStart;
  const day = 1 - seg(t, out - 0.4, out + 0.9);

  // ---------- ARIF ----------
  const arifX = travel(t, [
    [0, 296], [E.maEnter, 296], [E.maArrive, 352], [out, 352], [out + 1.0, 176], [total, 176],
  ]);
  const arifMoving = seg(t, E.maEnter, E.maEnter + 0.25) * (1 - seg(t, E.maArrive - 0.2, E.maArrive + 0.1))
    + seg(t, out, out + 0.25) * (1 - seg(t, out + 0.85, out + 1.05));
  const holdBelly = Math.max(
    seg(t, 0, 0.4) * (1 - seg(t, fb, fb + 0.4)),
    seg(t, L[1].start - 0.3, L[1].start + 0.4) * (1 - seg(t, L[7].start, L[7].start + 0.8)),
  );
  const arifLaugh = Math.max(
    seg(t, E.splash + 0.25, L[6].start) * (1 - seg(t, L[6].end, L[7].start)),
    seg(t, L[9].start, L[9].start + 0.5) * (1 - seg(t, L[10].start - 0.4, L[10].start)),
    seg(t, E.puchuRumble + 0.5, L[10].start + 0.4) * (1 - seg(t, E.moral, out)),
  );
  const arifPoint = backOut(seg(t, L[8].start + 0.5, L[8].start + 1.0)) * (1 - seg(t, L[8].end - 0.4, L[8].end + 0.2));
  const arifWave = t > out + 0.7 ? Math.sin(t * 7.5) : undefined;
  const bellyShake = Math.max(
    seg(t, E.hookRumble, E.hookRumble + 0.2) * (1 - seg(t, E.hookRumble + 0.8, E.hookRumble + 1.1)),
    seg(t, E.rumble2, E.rumble2 + 0.2) * (1 - seg(t, E.rumble2 + 0.8, E.rumble2 + 1.1)),
  ) * Math.sin(t * 34) * 4;

  // ---------- PUCHU: real travel everywhere ----------
  // hook ear-press at 462 -> story 496 -> circle front 392 -> left 196 -> back right 462 (listen)
  // -> run right fetch fish 636 -> run left place trap 452 -> run right hide behind pot 624
  // -> jump/splash -> wet 508 -> explain 470 -> outro 372
  const puchuX = travel(t, [
    [0, 446], [fb, 446], [fb + 0.8, 468],
    [E.circleStart, 468], [E.circleStart + 0.85, 386], [L[3].start + 0.2, 208],
    [L[4].start + 0.5, 446], [E.trapStart, 446],
    [E.trapStart + 0.95, 638], [E.baitPlaced - 0.15, 452], [E.hideReady, 650],
    [E.splash + 0.55, 650], [L[5].end, 508], [L[8].start, 470],
    [out, 470], [out + 1.0, 372], [total, 372],
  ]);
  const moveWindows: [number, number][] = [
    [fb, fb + 0.8], [E.circleStart, L[3].start + 0.2], [L[3].end, L[4].start + 0.5],
    [E.trapStart, E.baitPlaced - 0.15], [E.baitPlaced + 0.35, E.hideReady],
    [E.splash + 0.55, L[5].end], [L[7].end, L[8].start], [out, out + 1.0],
  ];
  const puchuMoving = Math.min(1, moveWindows.reduce((a, [a0, b0]) =>
    a + seg(t, a0, a0 + 0.22) * (1 - seg(t, b0 - 0.18, b0 + 0.08)), 0));
  // facing: flip -1 = head toward left (ear press / moving left), +1 = head right
  const puchuFlip = track(t, [
    [0, -1], [fb, -1], [fb + 0.35, 1], [E.circleStart, 1], [E.circleStart + 0.3, -1],
    [L[3].end, -1], [L[4].start - 0.2, -1], [E.trapStart, -1], [E.trapStart + 0.3, 1],
    [E.baitPlaced - 1.15, 1], [E.baitPlaced - 0.85, -1], [E.baitPlaced + 0.3, -1],
    [E.baitPlaced + 0.62, 1], [E.hideReady, 1], [E.hideReady + 0.3, -1],
    [out, -1], [out + 0.4, 1], [total, 1],
  ]);
  const earPress = Math.max(
    seg(t, 0.15, 0.6) * (1 - seg(t, fb - 0.3, fb + 0.2)),
    seg(t, L[4].start + 0.35, L[4].start + 0.8) * (1 - seg(t, E.trapStart, E.trapStart + 0.4)),
  );
  const crouch = seg(t, E.hideReady, E.hideReady + 0.35) * (1 - seg(t, E.rumble2, E.rumble2 + 0.18));
  const jumpP = seg(t, E.rumble2 + 0.05, E.splash + 0.45);
  const jumpY = jumpP > 0 && jumpP < 1 ? Math.sin(jumpP * Math.PI) * 118 : 0;
  const outroJump = t > out + 0.55 && t < out + 1.5
    ? Math.sin(seg(t, out + 0.55, out + 1.5) * Math.PI) * 74 : 0;
  const puchuY = 1018 - earPress * 128 - jumpY - outroJump
    - Math.abs(Math.sin(t * 13)) * 12 * puchuMoving + crouch * 26;
  const puchuSquash = (1 - crouch * 0.24)
    * (1 - seg(t, out + 0.3, out + 0.55) * (1 - seg(t, out + 0.55, out + 0.8)) * 0.22)
    * (1 - (t > out + 1.5 && t < out + 1.95 ? Math.sin(seg(t, out + 1.5, out + 1.95) * Math.PI) * 0.18 : 0));
  const wet = seg(t, E.splash + 0.15, E.splash + 0.55) * (1 - seg(t, out, out + 0.6));
  const shake = wet > 0.1 && t < L[7].start ? Math.sin(t * 26) * 3.4 * wet : 0;
  const puchuSurprise = Math.max(
    seg(t, L[2].start, L[2].start + 0.35) * (1 - seg(t, L[2].end, L[3].start)),
    seg(t, E.rumble2, E.rumble2 + 0.25) * (1 - seg(t, L[5].end, L[6].start)),
    earPress * seg(t, E.hookRumble, E.hookRumble + 0.3),
  );
  const carryFish = seg(t, E.trapStart + 0.95, E.trapStart + 1.15) * (1 - seg(t, E.baitPlaced - 0.3, E.baitPlaced));
  const trapIn = seg(t, E.baitPlaced - 0.25, E.baitPlaced + 0.15) * (1 - seg(t, out - 0.5, out));
  const trapFallen = seg(t, E.splash + 0.1, E.splash + 0.45);
  const potWobble = t > E.splash - 0.08 && t < E.splash + 1.5
    ? Math.sin((t - E.splash) * 17) * 7.5 * Math.exp(-(t - E.splash) * 2.6) : 0;
  const puchuBellyShake = seg(t, E.puchuRumble, E.puchuRumble + 0.2)
    * (1 - seg(t, E.puchuRumble + 0.85, E.puchuRumble + 1.15)) * Math.sin(t * 34) * 3.5;

  // ---------- MA: walks in from door carrying plate ----------
  const maX = travel(t, [
    [0, 116], [E.maEnter, 116], [E.maArrive, 212], [E.moral + 0.4, 212],
    [out + 0.2, 116], [total, 116],
  ]);
  const maMoving = seg(t, E.maEnter, E.maEnter + 0.25) * (1 - seg(t, E.maArrive - 0.2, E.maArrive + 0.1))
    + seg(t, E.moral + 0.4, E.moral + 0.65) * (1 - seg(t, out, out + 0.25));
  const maIn = seg(t, E.maEnter - 0.15, E.maEnter + 0.3) * (1 - seg(t, out - 0.1, out + 0.3));
  const maLaugh = seg(t, L[9].start + 0.3, L[9].start + 0.9) * (1 - seg(t, E.moral, out));

  // ---------- MINI: outro branding only ----------
  const miniIn = seg(t, out + 0.25, out + 0.85);
  const miniX = travel(t, [[0, 700], [out, 700], [out + 1.05, 606], [total, 562]]);
  const miniHop = miniIn * Math.abs(Math.sin((t - out) * 5.2)) * 34 + Math.abs(Math.sin(t * 2.2)) * 4;
  const miniY = 1024 - miniHop;

  // ---------- camera ----------
  const camScale = track(t, [
    [0, 1.14], [fb, 1.14], [fb + 0.9, 1.0], [E.trapStart, 1.03],
    [E.splash + 0.3, 1.14], [L[7].start, 1.05], [E.moral, 1.03], [out + 0.8, 1.0], [total, 1.02],
  ]);
  const camX = track(t, [[0, -24], [fb + 0.9, 0], [E.splash, -16], [L[7].start, 8], [out, 0], [total, 0]]);
  const camY = track(t, [[0, 58], [fb + 0.9, 6], [E.splash, 44], [L[7].start, 22], [out, 0], [total, 0]]);

  const activeLine = L.find((l) => t >= l.start - 0.06 && t <= l.end + 0.22 && !l.outro);
  const hookText = seg(t, 0.8, 1.2) * (1 - seg(t, fb - 0.45, fb));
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
    ma: {label: 'মা', color: '#0f7d8c'},
  };

  return (
    <AbsoluteFill style={{background: '#8fd0f5', fontFamily: "'Noto Sans Bengali','Hind Siliguri',sans-serif"}}>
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
          <Background t={t} day={day} />

          {/* shadows */}
          <ellipse cx={arifX + 6} cy={1042} rx={80} ry={15} fill="#5d4028" opacity={0.34} />
          <ellipse cx={puchuX + 4} cy={1024} rx={88 - jumpY * 0.3} ry={14} fill="#5d4028" opacity={0.34 - jumpY * 0.0012} />
          {maIn > 0 && <ellipse cx={maX + 4} cy={1042} rx={74} ry={14} fill="#5d4028" opacity={0.34 * maIn} />}
          {miniIn > 0 && <ellipse cx={miniX} cy={1030} rx={58} ry={12} fill="#5d4028" opacity={0.32 * miniIn} />}

          {/* trap on ground in front of Arif */}
          {trapIn > 0 && (
            <g transform="translate(428 1026)" opacity={trapIn}>
              <Trap t={t} fallen={trapFallen} />
              {/* string from trap stick toward hiding Puchu */}
              {trapFallen < 0.5 && (
                <path d="M 78 -30 Q 150 -6 196 22" fill="none" stroke="#fff7ec" strokeWidth={3.2}
                  strokeDasharray="7 6" opacity={0.9} />
              )}
            </g>
          )}

          {/* Ma (behind Arif layer order by x, drawn before Arif) */}
          {maIn > 0 && (
            <g opacity={maIn} transform={`translate(${maX} ${1036 - maLaugh * Math.abs(Math.sin(t * 8)) * 7}) scale(0.94)`}>
              <Ma
                swing={Math.sin(t * 9.2) * maMoving}
                bob={-Math.abs(Math.cos(t * 9.2)) * 7 * maMoving}
                mouth={Math.max(mouthAt(t, 'ma'), maLaugh * (0.45 + 0.35 * Math.abs(Math.sin(t * 8))))}
                blink={blinkAt(t, 1.9)}
                lookX={0.65} lookY={0.12}
                smile={Math.max(seg(t, L[7].start, L[7].end), maLaugh, 0.45)}
                plate={1}
                sway={Math.sin(t * 9.2) * 6 * maMoving + Math.sin(t * 1.8) * 2}
              />
            </g>
          )}

          {/* Arif */}
          <g transform={`translate(${arifX + bellyShake} ${1036 - arifLaugh * Math.abs(Math.sin(t * 8)) * 9}) scale(0.93)`}>
            <Boy
              swing={Math.sin(t * 10.5) * arifMoving}
              bob={-Math.abs(Math.cos(t * 10.5)) * 8 * arifMoving + holdBelly * Math.sin(t * 2.6) * 2.5}
              point={arifPoint}
              surprise={Math.max(
                seg(t, E.rumble2, E.rumble2 + 0.25) * (1 - seg(t, L[6].start, L[6].start + 0.6)),
                arifLaugh * 0.35,
              )}
              mouth={Math.max(mouthAt(t, 'arif'), arifLaugh * (0.5 + 0.35 * Math.abs(Math.sin(t * 8))))}
              blink={blinkAt(t, 0.4)}
              lookX={t > out ? 0 : speaking(t, 'ma') ? -0.75 : 0.72}
              lookY={holdBelly > 0.5 ? 0.45 : -0.05}
              hairBounce={Math.sin(t * 21) * 3 * arifMoving}
              smile={Math.max(arifLaugh, seg(t, L[8].start, L[8].end) * 0.8, seg(t, out, out + 1))}
              angry={holdBelly * 0.35}
              wave={arifWave}
              holdBelly={holdBelly}
            />
          </g>

          {/* Puchu (pot drawn after = hides behind it) */}
          <g transform={`translate(${puchuX + shake + puchuBellyShake} ${puchuY}) rotate(${-earPress * 24 * (puchuFlip < 0 ? 1 : -1)} 0 -40) scale(${puchuFlip * 0.96 / Math.sqrt(puchuSquash)} ${0.96 * puchuSquash})`}>
            <Cat
              swing={Math.sin(t * 13) * puchuMoving}
              bob={-Math.abs(Math.cos(t * 13)) * 6 * puchuMoving + Math.sin(t * 2.4) * 2.2 - crouch * 8}
              mouth={Math.max(mouthAt(t, 'puchu'), puchuSurprise * 0.55, carryFish * 0.35)}
              blink={blinkAt(t, 1.35)}
              lookX={t > out ? 0 : -0.55}
              lookY={earPress * -0.4 + puchuSurprise * -0.4}
              tailSway={Math.sin(t * 3.1) * 9 + puchuMoving * Math.sin(t * 11) * 13 + crouch * Math.sin(t * 6.5) * 16
                + seg(t, out, out + 1) * Math.sin(t * 8) * 10}
              earPerk={Math.max(puchuSurprise, earPress)}
              happy={Math.max(seg(t, L[9].start, L[9].end) * 0.7, seg(t, out, out + 1))}
              pawReach={Math.max(earPress * 0.85, crouch * 0.55)}
            />
            {carryFish > 0 && (
              <g transform="translate(96 -78) rotate(24)" opacity={carryFish}>
                <Fish flop={Math.sin(t * 10) * 10} s={0.66} />
              </g>
            )}
            {wet > 0.05 && Array.from({length: 12}).map((_, i) => {
              const dx = -70 + (i * 37) % 190, dy = -190 + ((t * 260 + i * 53) % 170);
              return <circle key={'wd' + i} cx={dx} cy={dy} r={4.6} fill="#bfeaff" opacity={wet * 0.9} />;
            })}
          </g>

          {/* water pot in front of hiding spot */}
          <g transform="translate(590 1032)" opacity={1 - seg(t, out, out + 0.55)}>
            <WaterPot t={t} wobble={potWobble} />
          </g>

          {/* Mini outro only */}
          {miniIn > 0 && (
            <g opacity={miniIn} transform={`translate(${miniX} ${miniY}) scale(0.8)`}>
              <Mini
                mouth={0.35 + 0.3 * Math.abs(Math.sin(t * 6))}
                blink={blinkAt(t, 2.1)}
                lookX={-0.3} lookY={-0.15}
                earFlop={0.45}
                happy={1}
              />
            </g>
          )}

          <Rumble t={t} at={E.hookRumble} x={arifX + 58} y={806} />
          <Rumble t={t} at={E.rumble2} x={arifX + 58} y={806} />
          <Rumble t={t} at={E.puchuRumble} x={puchuX + 66} y={936} s={0.85} />
          <Splash t={t} at={E.splash} x={596} y={852} s={1.45} dir={1} />

          {/* outro paw-prints + fireflies */}
          {t > out && Array.from({length: 7}).map((_, i) => {
            const p = seg(t, out + 0.12 + i * 0.16, out + 0.5 + i * 0.16);
            const x = 66 + i * 96;
            const y = 1092 - Math.sin(p * Math.PI) * 42 + (i % 2) * 26;
            return <PawPrint key={'pp' + i} x={x} y={y} s={0.75 + p * 0.35} o={p * 0.95} rot={-18 + i * 6} />;
          })}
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

          <Foreground t={t} />
        </g>
        <rect x={0} y={0} width={720} height={1280} fill="url(#vig)" />
        {whiteFlash > 0.01 && <rect x={0} y={0} width={720} height={1280} fill="#fff8ec" opacity={whiteFlash} />}
      </svg>

      <div style={{
        position: 'absolute', top: 74, left: 0, right: 0, textAlign: 'center',
        opacity: hookText, transform: `scale(${0.8 + backOut(hookText) * 0.2}) rotate(-2deg)`,
        color: '#fff', fontSize: 56, padding: '0 24px', fontWeight: 900, lineHeight: 1.25,
        textShadow: '0 4px 0 #b9331d, 0 8px 30px rgba(0,0,0,0.55)',
      }}>
        পেটে ইঁদুর?!
      </div>

      <div style={{
        position: 'absolute', top: 52, left: 40, opacity: flashTag,
        background: 'rgba(24,14,38,0.62)', color: '#ffe9a8', borderRadius: 999,
        padding: '8px 24px', fontSize: 29, fontWeight: 800,
        border: '2px solid rgba(255,233,168,0.55)',
      }}>
        কিছুক্ষণ আগে...
      </div>

      <div style={{
        position: 'absolute', left: 0, right: 0, bottom: 150, textAlign: 'center',
        opacity: moralIn, transform: `translateY(${(1 - easeOut(moralIn)) * 22}px)`,
      }}>
        <span style={{
          background: 'rgba(24,14,38,0.72)', color: '#ffe9a8', borderRadius: 999,
          padding: '12px 34px', fontSize: 34, fontWeight: 800,
          border: '2px solid rgba(255,233,168,0.6)', boxShadow: '0 10px 34px rgba(0,0,0,0.35)',
        }}>
          খিদা পেলে বলো, খেয়ে নাও।
        </span>
      </div>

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
