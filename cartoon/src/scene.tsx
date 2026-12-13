import React from 'react';

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

function hexLerp(c1: string, c2: string, t: number): string {
  const p = (c: string) => [
    parseInt(c.slice(1, 3), 16),
    parseInt(c.slice(3, 5), 16),
    parseInt(c.slice(5, 7), 16),
  ];
  const a = p(c1);
  const b = p(c2);
  return `rgb(${a.map((v, i) => Math.round(lerp(v, b[i], t))).join(',')})`;
}

// deterministic pseudo-random from seed
const rnd = (seed: number) => {
  const x = Math.sin(seed * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

export const Background: React.FC<{
  time: number;
  total: number;
  scroll: number;
  fireflyAmount: number;
  houseAmount: number; // 0 hidden .. 1 arrived
}> = ({time, total, scroll, fireflyAmount, houseAmount}) => {
  const night = clamp01(time / (total * 0.62)); // dusk -> night
  const skyTop = hexLerp('#3b4a7d', '#070f2b', night);
  const skyMid = hexLerp('#8a5a8e', '#16224d', night);
  const skyLow = hexLerp('#ff9a5c', '#2c3a66', night);
  const sunY = lerp(600, 940, clamp01(time / (total * 0.34)));
  const sunOpacity = 1 - clamp01((time / (total * 0.34) - 0.82) / 0.18);
  const moonT = clamp01((time - total * 0.16) / (total * 0.5));
  const moonX = lerp(560, 520, moonT);
  const moonY = lerp(560, 215, moonT);
  const starOpacity = clamp01((night - 0.25) / 0.6);

  const hillsFar = hexLerp('#4a4470', '#101a3d', night);
  const hillsNear = hexLerp('#37503f', '#0d2130', night);
  const ground = hexLerp('#2f5d3a', '#12301f', night);
  const groundDark = hexLerp('#24482d', '#0b2417', night);
  const riverTop = hexLerp('#7a6aa8', '#1b2c5e', night);
  const riverBot = hexLerp('#4a4a86', '#101d42', night);

  const layer = (factor: number, width: number) =>
    -(((scroll * factor) % width) + width) % width;

  const stars = Array.from({length: 90}, (_, i) => ({
    x: rnd(i + 1) * 720,
    y: rnd(i + 101) * 560 + 20,
    r: 1 + rnd(i + 201) * 2.1,
    tw: 0.55 + 0.45 * Math.sin(time * 2.4 + i * 1.7),
  }));

  const tree = (x: number, y: number, s: number, color: string, key: number) => (
    <g key={key} transform={`translate(${x} ${y}) scale(${s})`}>
      <rect x={-7} y={-70} width={14} height={74} rx={6} fill="#241a20" />
      <circle cx={0} cy={-118} r={52} fill={color} />
      <circle cx={-42} cy={-88} r={36} fill={color} />
      <circle cx={42} cy={-88} r={38} fill={color} />
      <circle cx={0} cy={-150} r={34} fill={color} />
    </g>
  );

  const grassTufts = Array.from({length: 26}, (_, i) => i);
  const fireflies = Array.from({length: 30}, (_, i) => {
    const bx = rnd(i + 301) * 760 - 20;
    const by = 700 + rnd(i + 401) * 330;
    const x = bx + Math.sin(time * (0.5 + rnd(i) * 0.7) + i * 2.3) * 46;
    const y = by + Math.cos(time * (0.7 + rnd(i + 9) * 0.6) + i * 1.9) * 30;
    const glow = 0.35 + 0.65 * Math.abs(Math.sin(time * 1.8 + i * 2.7));
    return {x, y, glow};
  });

  return (
    <svg width={720} height={1280} viewBox="0 0 720 1280">
      <defs>
        <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={skyTop} />
          <stop offset="52%" stopColor={skyMid} />
          <stop offset="82%" stopColor={skyLow} />
        </linearGradient>
        <linearGradient id="river" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={riverTop} />
          <stop offset="100%" stopColor={riverBot} />
        </linearGradient>
        <linearGradient id="ground" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={ground} />
          <stop offset="100%" stopColor={groundDark} />
        </linearGradient>
        <radialGradient id="moonGlow">
          <stop offset="0%" stopColor="#fef9c3" stopOpacity="0.85" />
          <stop offset="45%" stopColor="#fde68a" stopOpacity="0.28" />
          <stop offset="100%" stopColor="#fde68a" stopOpacity="0" />
        </radialGradient>
        <radialGradient id="sunGlow">
          <stop offset="0%" stopColor="#ffedd5" stopOpacity="0.95" />
          <stop offset="50%" stopColor="#fdba74" stopOpacity="0.4" />
          <stop offset="100%" stopColor="#fdba74" stopOpacity="0" />
        </radialGradient>
      </defs>

      <rect width={720} height={1280} fill="url(#sky)" />

      {/* stars */}
      <g opacity={starOpacity}>
        {stars.map((s, i) => (
          <circle key={i} cx={s.x} cy={s.y} r={s.r} fill="#e0eaff" opacity={s.tw} />
        ))}
      </g>

      {/* sun */}
      {sunOpacity > 0 && (
        <g opacity={sunOpacity}>
          <circle cx={185} cy={sunY} r={170} fill="url(#sunGlow)" />
          <circle cx={185} cy={sunY} r={62} fill="#ffdf9e" />
          <circle cx={185} cy={sunY} r={52} fill="#fff3c4" />
        </g>
      )}

      {/* moon */}
      <g opacity={clamp01(moonT * 1.6)}>
        <circle cx={moonX} cy={moonY} r={150} fill="url(#moonGlow)" />
        <circle cx={moonX} cy={moonY} r={56} fill="#fefce8" />
        <circle cx={moonX - 18} cy={moonY - 10} r={10} fill="#e7e5d4" />
        <circle cx={moonX + 16} cy={moonY + 18} r={7} fill="#e7e5d4" />
        <circle cx={moonX + 24} cy={moonY - 22} r={5.5} fill="#e7e5d4" />
      </g>

      {/* far hills */}
      <g transform={`translate(${layer(0.16, 720)} 0)`}>
        {[0, 720].map((off) => (
          <path
            key={off}
            transform={`translate(${off} 0)`}
            d="M 0 860 Q 140 720 300 800 Q 430 660 580 780 Q 660 720 720 770 L 720 1280 L 0 1280 Z"
            fill={hillsFar}
          />
        ))}
      </g>

      {/* near hills + trees */}
      <g transform={`translate(${layer(0.42, 900)} 0)`}>
        {[0, 900].map((off) => (
          <g key={off} transform={`translate(${off} 0)`}>
            <path
              d="M 0 930 Q 200 830 420 895 Q 650 820 900 905 L 900 1280 L 0 1280 Z"
              fill={hillsNear}
            />
            {tree(120, 905, 0.95, hillsNear, 1)}
            {tree(430, 890, 0.7, hillsNear, 2)}
            {tree(700, 900, 1.1, hillsNear, 3)}
          </g>
        ))}
      </g>

      {/* river */}
      <rect x={0} y={905} width={720} height={128} fill="url(#river)" />
      {/* moon reflection */}
      <g opacity={clamp01(moonT * 1.8) * 0.85}>
        {Array.from({length: 9}, (_, i) => {
          const w = 26 + i * 13 + Math.sin(time * 3 + i * 2.1) * 9;
          return (
            <rect
              key={i}
              x={moonX - w / 2 + Math.sin(time * 2.2 + i * 1.6) * 7}
              y={916 + i * 13}
              width={w}
              height={5}
              rx={2.5}
              fill="#fde68a"
              opacity={0.75 - i * 0.07}
            />
          );
        })}
      </g>
      {/* sun reflection */}
      <g opacity={sunOpacity * 0.7}>
        {Array.from({length: 7}, (_, i) => {
          const w = 30 + i * 15 + Math.sin(time * 3.4 + i * 1.8) * 10;
          return (
            <rect
              key={i}
              x={185 - w / 2 + Math.cos(time * 2.6 + i) * 8}
              y={914 + i * 14}
              width={w}
              height={5}
              rx={2.5}
              fill="#fdba74"
              opacity={0.8 - i * 0.1}
            />
          );
        })}
      </g>
      {/* sparkles */}
      {Array.from({length: 22}, (_, i) => {
        const x = (rnd(i + 501) * 720 + time * (14 + rnd(i) * 22)) % 720;
        const y = 918 + rnd(i + 601) * 100;
        return (
          <rect
            key={i}
            x={x}
            y={y}
            width={16 + rnd(i + 7) * 26}
            height={3.4}
            rx={1.7}
            fill="#dbeafe"
            opacity={0.16 + 0.3 * Math.abs(Math.sin(time * 2 + i * 2.4))}
          />
        );
      })}

      {/* ground / bank */}
      <path d="M 0 1024 Q 360 1002 720 1024 L 720 1280 L 0 1280 Z" fill="url(#ground)" />
      {/* dirt path */}
      <path
        d="M 0 1092 Q 360 1068 720 1092 L 720 1168 Q 360 1144 0 1168 Z"
        fill={hexLerp('#8a6b4a', '#3d2f22', night)}
        opacity={0.85}
      />

      {/* house at the end */}
      {houseAmount > 0 && (
        <g transform={`translate(${lerp(900, 552, houseAmount)} 1032)`}>
          <rect x={-86} y={-118} width={172} height={118} rx={8} fill="#3b2d4a" />
          <path d="M -104 -112 L 0 -188 L 104 -112 Z" fill="#2a1f38" />
          <rect x={-58} y={-84} width={42} height={42} rx={5} fill="#fbbf24" />
          <path d="M -37 -84 L -37 -42 M -58 -63 L -16 -63" stroke="#92400e" strokeWidth={4} />
          <rect x={22} y={-78} width={44} height={78} rx={6} fill="#241a30" />
          <circle cx={56} cy={-40} r={4} fill="#fbbf24" />
          <circle cx={-37} cy={-63} r={58} fill="url(#sunGlow)" opacity={0.55} />
        </g>
      )}

      {/* grass tufts + stones (foreground scroll) */}
      <g transform={`translate(${layer(1, 720)} 0)`}>
        {[0, 720].map((off) => (
          <g key={off} transform={`translate(${off} 0)`}>
            {grassTufts.map((i) => {
              const x = rnd(i + 701) * 720;
              const y = 1046 + rnd(i + 801) * 196;
              const s = 0.7 + rnd(i + 901) * 0.9;
              const sway = Math.sin(time * 1.7 + i * 1.3) * 3;
              return (
                <path
                  key={i}
                  d={`M ${x} ${y} Q ${x - 7 + sway} ${y - 26 * s} ${x - 12 + sway} ${y - 34 * s} M ${x} ${y} Q ${x + sway} ${y - 30 * s} ${x + 2 + sway} ${y - 42 * s} M ${x} ${y} Q ${x + 8 + sway} ${y - 24 * s} ${x + 14 + sway} ${y - 32 * s}`}
                  stroke={hexLerp('#3f7d4c', '#1c4630', night)}
                  strokeWidth={4.4}
                  fill="none"
                  strokeLinecap="round"
                />
              );
            })}
            {Array.from({length: 7}, (_, i) => (
              <ellipse
                key={`s${i}`}
                cx={rnd(i + 1001) * 720}
                cy={1078 + rnd(i + 1101) * 150}
                rx={13 + rnd(i) * 16}
                ry={7 + rnd(i + 3) * 6}
                fill={hexLerp('#6b7280', '#374151', night)}
                opacity={0.8}
              />
            ))}
          </g>
        ))}
      </g>

      {/* fireflies */}
      {fireflyAmount > 0 && (
        <g opacity={fireflyAmount}>
          {fireflies.map((f, i) => (
            <g key={i}>
              <circle cx={f.x} cy={f.y} r={13} fill="#fde047" opacity={f.glow * 0.22} />
              <circle cx={f.x} cy={f.y} r={3.6} fill="#fef08a" opacity={f.glow} />
            </g>
          ))}
        </g>
      )}
    </svg>
  );
};
