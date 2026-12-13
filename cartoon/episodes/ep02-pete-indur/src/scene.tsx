import React from 'react';

const rnd = (seed: number) => {
  const x = Math.sin(seed * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

const Cloud: React.FC<{x: number; y: number; s: number; warm: string}> = ({x, y, s, warm}) => (
  <g transform={`translate(${x} ${y}) scale(${s})`} opacity={0.95}>
    <circle cx={-52} cy={8} r={34} fill={warm} /><circle cx={-18} cy={-12} r={44} fill={warm} />
    <circle cx={24} cy={-6} r={40} fill={warm} /><circle cx={58} cy={10} r={30} fill={warm} />
    <ellipse cx={2} cy={16} rx={78} ry={22} fill={warm} />
    <circle cx={-22} cy={-22} r={30} fill="#ffffff" /><circle cx={18} cy={-18} r={26} fill="#ffffff" />
  </g>
);

const Tree: React.FC<{x: number; y: number; s: number; tone: number}> = ({x, y, s, tone}) => {
  const greens = ['#2f6b46', '#3a7d50', '#478f5a', '#57a367'];
  const blobs: [number, number, number][] = [
    [0, -150, 74], [-58, -112, 54], [58, -112, 56], [-30, -178, 56], [34, -182, 58],
    [0, -205, 52], [-78, -76, 42], [80, -78, 44], [-16, -128, 60], [26, -140, 54],
  ];
  return (
    <g transform={`translate(${x} ${y}) scale(${s})`}>
      <path d="M -13 0 Q -8 -70 -20 -118 L -4 -122 Q 2 -80 4 -40 Q 12 -84 30 -116 L 42 -108 Q 18 -62 16 0 Z" fill="#5d3a26" />
      {blobs.map(([cx, cy, r], i) => <circle key={i} cx={cx} cy={cy} r={r} fill={greens[(i + tone) % 4]} />)}
      {blobs.slice(0, 6).map(([cx, cy, r], i) => (
        <path key={'h' + i} d={`M ${cx + r * 0.25} ${cy - r * 0.72} Q ${cx + r * 0.85} ${cy - r * 0.3} ${cx + r * 0.8} ${cy + r * 0.25}`}
          fill="none" stroke="#ffb37e" strokeWidth={7} strokeLinecap="round" opacity={0.5} />
      ))}
      {Array.from({length: 12}).map((_, i) => (
        <circle key={'d' + i} cx={-80 + rnd(x + i * 3) * 160} cy={-215 + rnd(x + i * 7) * 130}
          r={4 + rnd(i + x) * 5} fill={i % 3 ? '#6fbf7d' : '#ffd166'} opacity={0.8} />
      ))}
    </g>
  );
};

export const Background: React.FC<{t: number; day?: number}> = ({t, day = 1}) => {
  const noon = day > 0.5;
  return (
    <g>
      <defs>
        <linearGradient id="sky2" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={noon ? '#3f8fe0' : '#3d4a8f'} />
          <stop offset="45%" stopColor={noon ? '#8fd0f5' : '#e2707a'} />
          <stop offset="78%" stopColor={noon ? '#d8f2fb' : '#ff9e5e'} />
          <stop offset="100%" stopColor="#ffd166" />
        </linearGradient>
        <radialGradient id="sunGlow2">
          <stop offset="0%" stopColor="#fff3c4" stopOpacity={0.95} />
          <stop offset="35%" stopColor="#ffd166" stopOpacity={0.5} />
          <stop offset="100%" stopColor="#ff9e5e" stopOpacity={0} />
        </radialGradient>
        <linearGradient id="yard" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#e0aa6e" /><stop offset="55%" stopColor="#c98d54" /><stop offset="100%" stopColor="#a86a3e" />
        </linearGradient>
        <linearGradient id="wall" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#fdf0d5" /><stop offset="100%" stopColor="#f2d5a0" />
        </linearGradient>
        <linearGradient id="roof" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#b8c4cc" /><stop offset="100%" stopColor="#7d8b94" />
        </linearGradient>
      </defs>

      <rect x={-220} y={-160} width={1160} height={1120} fill="url(#sky2)" />
      {!noon && Array.from({length: 36}).map((_, i) => (
        <circle key={'s' + i} cx={-80 + rnd(i * 3.1) * 900} cy={-40 + rnd(i * 5.7) * 300}
          r={1.4 + rnd(i) * 1.8} fill="#fff" opacity={0.3 + 0.45 * Math.abs(Math.sin(t * 1.4 + i))} />
      ))}
      <circle cx={noon ? 600 : 545} cy={noon ? 190 : 640} r={noon ? 190 : 265} fill="url(#sunGlow2)" />
      <circle cx={noon ? 600 : 545} cy={noon ? 190 : 640} r={noon ? 56 : 70} fill="#fff6d8" />
      <Cloud x={150 + Math.sin(t * 0.11) * 10} y={180} s={1.0} warm={noon ? '#ffffff' : '#f6c6c0'} />
      <Cloud x={500 + Math.sin(t * 0.09 + 2) * 12} y={110} s={0.75} warm={noon ? '#ffffff' : '#e8b8d4'} />
      <Cloud x={700} y={330} s={0.6} warm={noon ? '#f4fbff' : '#ffc9a3'} />
      {[0, 1, 2].map((i) => {
        const bx = 70 + i * 66 + t * 12, by = 280 + i * 36 + Math.sin(t * 2 + i * 2) * 6;
        const flap = Math.sin(t * 9 + i * 1.7) * 7;
        return <path key={'b' + i} d={`M ${bx - 15} ${by + flap} Q ${bx} ${by - 8} ${bx + 2} ${by} Q ${bx + 6} ${by - 8} ${bx + 20} ${by + flap}`}
          fill="none" stroke="#3a2b4d" strokeWidth={3.6} strokeLinecap="round" opacity={0.75} />;
      })}

      <Tree x={-40} y={860} s={0.9} tone={1} />
      <Tree x={790} y={865} s={1.0} tone={2} />

      {/* house: tin roof, veranda, door, window */}
      <g>
        <rect x={-30} y={520} width={470} height={430} fill="url(#wall)" stroke="#8a6a44" strokeWidth={5} />
        <path d="M -70 540 L 205 400 L 480 540 L 440 575 L 205 462 L -30 575 Z" fill="url(#roof)" stroke="#5f6d75" strokeWidth={5} strokeLinejoin="round" />
        {Array.from({length: 9}).map((_, i) => (
          <path key={'rf' + i} d={`M ${-30 + i * 56} 548 L ${150 + i * 14} 452`} fill="none" stroke="#93a5ae" strokeWidth={4} opacity={0.7} />
        ))}
        <rect x={-30} y={884} width={470} height={66} fill="#c98d54" stroke="#8a6a44" strokeWidth={4} />
        <g>
          <rect x={52} y={628} width={128} height={262} rx={8} fill="#7d4a2a" stroke="#4a2c18" strokeWidth={6} />
          <rect x={68} y={648} width={96} height={100} rx={6} fill="#96603a" stroke="#4a2c18" strokeWidth={4} />
          <rect x={68} y={766} width={96} height={104} rx={6} fill="#96603a" stroke="#4a2c18" strokeWidth={4} />
          <circle cx={162} cy={762} r={9} fill="#ffd166" stroke="#8a6a1e" strokeWidth={3.5} />
          <path d="M 52 628 Q 116 596 180 628" fill="none" stroke="#c9184a" strokeWidth={7} strokeLinecap="round" />
          {[0, 1, 2, 3, 4].map((i) => (
            <circle key={'mg' + i} cx={66 + i * 25} cy={618 - Math.sin(i / 4 * Math.PI) * 12} r={9}
              fill={i % 2 ? '#ffb703' : '#fb8500'} stroke="#c25a0e" strokeWidth={2.5} />
          ))}
        </g>
        <g>
          <rect x={252} y={640} width={140} height={150} rx={8} fill="#a8dcf0" stroke="#4a2c18" strokeWidth={6} />
          <path d="M 252 640 Q 292 700 282 790 L 252 790 Z" fill="#ff8fab" opacity={0.92} />
          <path d="M 392 640 Q 352 700 362 790 L 392 790 Z" fill="#ff8fab" opacity={0.92} />
          <rect x={240} y={788} width={164} height={16} rx={6} fill="#7d4a2a" stroke="#4a2c18" strokeWidth={4} />
          {[0, 1, 2].map((i) => (
            <g key={'wp' + i} transform={`translate(${272 + i * 52} 788)`}>
              <path d="M -14 0 L 14 0 L 10 24 L -10 24 Z" fill="#c25a3a" stroke="#7d3520" strokeWidth={3.5} />
              <circle cy={-10} r={11} fill="#3f9e5f" />
              <circle cx={-6} cy={-16} r={5} fill="#ff8fab" /><circle cx={7} cy={-14} r={5} fill="#ffd166" />
            </g>
          ))}
        </g>
        {[216, 424].map((x) => (
          <g key={'vp' + x}>
            <rect x={x} y={560} width={20} height={330} fill="#96603a" stroke="#4a2c18" strokeWidth={4} />
            <rect x={x - 5} y={548} width={30} height={20} rx={5} fill="#7d4a2a" stroke="#4a2c18" strokeWidth={4} />
          </g>
        ))}
      </g>

      {/* clothesline */}
      <g>
        <path d="M 452 586 Q 590 622 736 578" fill="none" stroke="#5f4a38" strokeWidth={4} />
        <rect x={728} y={520} width={16} height={380} fill="#7d5236" stroke="#4a2c18" strokeWidth={4} />
        {[
          {x: 492, w: 74, h: 104, c: '#ff5d73', d: 0},
          {x: 580, w: 66, h: 88, c: '#4ecdc4', d: 1.4},
          {x: 656, w: 58, h: 96, c: '#ffd166', d: 2.6},
        ].map((cl, i) => {
          const sway = Math.sin(t * 1.9 + cl.d) * 7;
          const topY = 600 + Math.sin((cl.x - 452) / 284 * Math.PI) * 16;
          return (
            <g key={'cl' + i}>
              <path d={`M ${cl.x} ${topY} L ${cl.x + cl.w} ${topY - 4} L ${cl.x + cl.w + sway} ${topY + cl.h} Q ${cl.x + cl.w / 2 + sway * 1.4} ${topY + cl.h + 14} ${cl.x + sway} ${topY + cl.h} Z`}
                fill={cl.c} stroke="#38222e" strokeWidth={4} strokeLinejoin="round" opacity={0.96} />
              <path d={`M ${cl.x + 8} ${topY + 16} Q ${cl.x + cl.w / 2} ${topY + 30} ${cl.x + cl.w - 8} ${topY + 12}`}
                fill="none" stroke="#ffffff" strokeWidth={5} opacity={0.55} />
              <rect x={cl.x + 6} y={topY - 12} width={9} height={20} rx={3} fill="#c98d54" stroke="#7d4a2a" strokeWidth={2.5} />
              <rect x={cl.x + cl.w - 15} y={topY - 15} width={9} height={20} rx={3} fill="#c98d54" stroke="#7d4a2a" strokeWidth={2.5} />
            </g>
          );
        })}
      </g>

      {/* banana plant */}
      <g transform="translate(688 958)">
        <path d="M 0 0 Q -6 -120 4 -210" fill="none" stroke="#3f8a52" strokeWidth={20} strokeLinecap="round" />
        {[-70, -38, -8, 24, 56].map((a, i) => (
          <path key={'bn' + i} transform={`rotate(${a + Math.sin(t * 1.5 + i) * 3} 0 -205)`}
            d="M 0 -205 Q -26 -320 6 -392 Q 34 -316 14 -208 Z" fill={i % 2 ? '#57a367' : '#3f9e5f'}
            stroke="#2a6b47" strokeWidth={4} strokeLinejoin="round" />
        ))}
        <g transform="translate(16 -176)">
          {[0, 1, 2, 3, 4, 5].map((i) => (
            <ellipse key={'bb' + i} cx={(i % 3 - 1) * 17} cy={Math.floor(i / 3) * 26} rx={11} ry={19}
              fill="#ffe066" stroke="#c9a227" strokeWidth={3.5}
              transform={`rotate(${(i % 3 - 1) * 18} ${(i % 3 - 1) * 17} ${Math.floor(i / 3) * 26})`} />
          ))}
        </g>
      </g>

      {/* earthen courtyard */}
      <path d="M -280 946 Q 360 900 1000 946 L 1000 1460 L -280 1460 Z" fill="url(#yard)" />
      <path d="M -280 946 Q 360 900 1000 946" fill="none" stroke="#f2d5a0" strokeWidth={7} opacity={0.8} />
      {Array.from({length: 7}).map((_, i) => (
        <path key={'sw' + i} d={`M ${-60 + i * 30} ${1052 + i * 34} Q 360 ${1002 + i * 34} ${780 - i * 26} ${1052 + i * 34}`}
          fill="none" stroke="#b87f4a" strokeWidth={5} opacity={0.5} />
      ))}
      {Array.from({length: 34}).map((_, i) => (
        <ellipse key={'st' + i} cx={-180 + rnd(i * 3.7) * 1080} cy={980 + rnd(i * 5.3) * 260}
          rx={8 + rnd(i) * 18} ry={3.5 + rnd(i * 2) * 4.5} fill="#9a6538" opacity={0.38} />
      ))}
      {Array.from({length: 40}).map((_, i) => {
        const x = -200 + rnd(i * 4.7) * 1120, y = 952 + rnd(i * 6.1) * 90;
        return <path key={'g' + i} transform={`translate(${x} ${y}) scale(${0.6 + rnd(i * 2) * 0.7})`}
          d="M0 0 Q-4 -26 -14 -38 M0 0 Q0 -30 4 -46 M0 0 Q6 -24 16 -34"
          fill="none" stroke={i % 2 ? '#57a367' : '#3f8a52'} strokeWidth={5} strokeLinecap="round" />;
      })}
      {Array.from({length: 18}).map((_, i) => (
        <g key={'fl' + i} transform={`translate(${-140 + rnd(i * 5.9) * 1000} ${972 + rnd(i * 3.3) * 130})`}>
          {[0, 72, 144, 216, 288].map((a) => (
            <circle key={a} cx={Math.cos(a * Math.PI / 180) * 6} cy={Math.sin(a * Math.PI / 180) * 6} r={5}
              fill={['#ff8fab', '#ffd166', '#fff3e2'][i % 3]} />
          ))}
          <circle r={3.6} fill="#ff9e5e" />
        </g>
      ))}
      <g transform="translate(-6 1006)">
        <path d="M -78 0 Q -70 -128 0 -158 Q 72 -126 80 0 Z" fill="#e8c15a" stroke="#b8912e" strokeWidth={5} strokeLinejoin="round" />
        {Array.from({length: 9}).map((_, i) => (
          <path key={'hs' + i} d={`M ${-64 + i * 16} -6 Q ${-52 + i * 13} ${-90 - Math.sin(i / 8 * Math.PI) * 40} ${-30 + i * 8} ${-128 + Math.abs(i - 4) * 9}`}
            fill="none" stroke="#c9a227" strokeWidth={4.5} opacity={0.75} strokeLinecap="round" />
        ))}
      </g>
    </g>
  );
};

export const Foreground: React.FC<{t: number}> = ({t}) => (
  <g opacity={0.96}>
    <path d="M -320 1280 L -320 1226 Q 60 1174 420 1214 Q 760 1178 1060 1230 L 1060 1280 Z" fill="#5d4028" />
    {Array.from({length: 46}).map((_, i) => {
      const x = -300 + rnd(i * 4.3) * 1360;
      const sway = Math.sin(t * 1.7 + i * 1.3) * 5;
      return (
        <path key={i} d={`M ${x} 1290 Q ${x + sway} ${1228 - rnd(i) * 40} ${x + 14 + sway * 1.6} ${1186 - rnd(i * 3) * 54}`}
          fill="none" stroke={i % 2 ? '#2a6b47' : '#3f8a52'} strokeWidth={11} strokeLinecap="round" />
      );
    })}
  </g>
);

// Earthen water pot (kolshi) with HIDDEN paw-print; wobble in degrees
export const WaterPot: React.FC<{t: number; wobble: number}> = ({t, wobble}) => (
  <g transform={`rotate(${wobble} 0 0)`}>
    <defs>
      <linearGradient id="pot" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stopColor="#d98a56" /><stop offset="55%" stopColor="#b85c33" /><stop offset="100%" stopColor="#8f3f1f" />
      </linearGradient>
    </defs>
    <ellipse cx={0} cy={4} rx={86} ry={14} fill="#7d4a26" opacity={0.4} />
    <path d="M -34 -168 Q -92 -128 -88 -62 Q -84 -8 -34 2 L 34 2 Q 84 -8 88 -62 Q 92 -128 34 -168 Q 20 -182 0 -182 Q -20 -182 -34 -168 Z"
      fill="url(#pot)" stroke="#5f2c14" strokeWidth={6} strokeLinejoin="round" />
    <ellipse cx={0} cy={-178} rx={42} ry={13} fill="#5f2c14" />
    <ellipse cx={0} cy={-180} rx={36} ry={10.5} fill="#5fb6d9" />
    <path d={`M ${-24 + Math.sin(t * 2.2) * 5} -182 h 30 M ${2 + Math.cos(t * 1.9) * 4} -177 h 20`}
      stroke="#eaf9ff" strokeWidth={4} strokeLinecap="round" opacity={0.85} />
    <path d="M -52 -150 Q -84 -104 -72 -44" fill="none" stroke="#ffb37e" strokeWidth={9} opacity={0.65} strokeLinecap="round" />
    <path d="M -86 -96 Q 0 -74 86 -96 M -82 -70 Q 0 -50 82 -70" fill="none" stroke="#7d3a1a" strokeWidth={5} opacity={0.65} />
    <path d="M -88 -84 Q 0 -62 88 -84 L 86 -64 Q 0 -44 -86 -64 Z" fill="#f2d5a0" opacity={0.9} />
    {Array.from({length: 7}).map((_, i) => (
      <path key={'pb' + i} d={`M ${-66 + i * 22} -76 l 8 10 l -16 0 Z`} fill="#c9184a" opacity={0.85} />
    ))}
    <g fill="#6d3418" opacity={0.9} transform="translate(38 -34) rotate(-14) scale(0.92)">
      <ellipse cx={0} cy={8} rx={13} ry={10} />
      <circle cx={-15} cy={-6} r={5.5} /><circle cx={-5} cy={-11} r={5.8} />
      <circle cx={6} cy={-11} r={5.8} /><circle cx={16} cy={-6} r={5.5} />
    </g>
    <g transform="translate(104 -6)">
      <path d="M -22 -52 L 22 -52 L 18 0 L -18 0 Z" fill="#cfd8dc" stroke="#607d8b" strokeWidth={4.5} strokeLinejoin="round" />
      <ellipse cy={-52} rx={22} ry={6.5} fill="#90a4ae" />
      <path d="M 22 -42 Q 42 -34 24 -14" fill="none" stroke="#607d8b" strokeWidth={6} strokeLinecap="round" />
    </g>
  </g>
);
