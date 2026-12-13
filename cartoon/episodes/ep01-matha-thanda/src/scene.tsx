import React from 'react';

// deterministic pseudo-random
const rnd = (seed: number) => {
  const x = Math.sin(seed * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

const Cloud: React.FC<{x: number; y: number; s: number; warm: string}> = ({x, y, s, warm}) => (
  <g transform={`translate(${x} ${y}) scale(${s})`} opacity={0.94}>
    <circle cx={-52} cy={8} r={34} fill={warm} />
    <circle cx={-18} cy={-12} r={44} fill={warm} />
    <circle cx={24} cy={-6} r={40} fill={warm} />
    <circle cx={58} cy={10} r={30} fill={warm} />
    <ellipse cx={2} cy={16} rx={78} ry={22} fill={warm} />
    <circle cx={-22} cy={-22} r={30} fill="#fff1dc" />
    <circle cx={18} cy={-18} r={26} fill="#fff1dc" />
    <ellipse cx={4} cy={24} rx={66} ry={13} fill="#e8907c" opacity={0.4} />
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
      <path d="M -6 -8 Q -2 -60 -10 -104" fill="none" stroke="#7d5236" strokeWidth={6} strokeLinecap="round" />
      {blobs.map(([cx, cy, r], i) => (
        <circle key={i} cx={cx} cy={cy} r={r} fill={greens[(i + tone) % 4]} />
      ))}
      {blobs.slice(0, 6).map(([cx, cy, r], i) => (
        <path key={'h' + i} d={`M ${cx + r * 0.25} ${cy - r * 0.72} Q ${cx + r * 0.85} ${cy - r * 0.3} ${cx + r * 0.8} ${cy + r * 0.25}`}
          fill="none" stroke="#ffb37e" strokeWidth={7} strokeLinecap="round" opacity={0.55} />
      ))}
      {Array.from({length: 14}).map((_, i) => (
        <circle key={'d' + i} cx={-80 + rnd(x + i * 3) * 160} cy={-215 + rnd(x + i * 7) * 130}
          r={4 + rnd(i + x) * 5} fill={i % 3 ? '#6fbf7d' : '#ffd166'} opacity={0.8} />
      ))}
    </g>
  );
};

const GrassTuft: React.FC<{x: number; y: number; s: number; c: string}> = ({x, y, s, c}) => (
  <path transform={`translate(${x} ${y}) scale(${s})`}
    d="M0 0 Q-4 -26 -14 -38 M0 0 Q0 -30 4 -46 M0 0 Q6 -24 16 -34 M0 0 Q-8 -18 -20 -24 M0 0 Q10 -16 22 -20"
    fill="none" stroke={c} strokeWidth={5} strokeLinecap="round" />
);

export const Background: React.FC<{t: number; cam: number; day?: number}> = ({t, cam, day = 0}) => {
  // cam 0..1 walk progress; layers shift at different rates (parallax)
  const L = (f: number) => -cam * 190 * f;
  return (
    <g>
      <defs>
        <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={day > 0.5 ? '#4a90d9' : '#3d4a8f'} /><stop offset="34%" stopColor={day > 0.5 ? '#7ec3ee' : '#7a5aa8'} />
          <stop offset="58%" stopColor={day > 0.5 ? '#bfe6f7' : '#e2707a'} /><stop offset="78%" stopColor={day > 0.5 ? '#ffe3a3' : '#ff9e5e'} />
          <stop offset="100%" stopColor="#ffd166" />
        </linearGradient>
        <radialGradient id="sunGlow">
          <stop offset="0%" stopColor="#fff3c4" stopOpacity={0.95} />
          <stop offset="35%" stopColor="#ffd166" stopOpacity={0.55} />
          <stop offset="100%" stopColor="#ff9e5e" stopOpacity={0} />
        </radialGradient>
        <linearGradient id="pond" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#f7a56b" /><stop offset="45%" stopColor="#8a6bb8" /><stop offset="100%" stopColor="#46539b" />
        </linearGradient>
        <linearGradient id="ground" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#4d8f57" /><stop offset="55%" stopColor="#35704a" /><stop offset="100%" stopColor="#1f4d36" />
        </linearGradient>
        <linearGradient id="pathG" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#e8b07d" /><stop offset="100%" stopColor="#c47f4e" />
        </linearGradient>
      </defs>

      <rect x={-220} y={-160} width={1160} height={1100} fill="url(#sky)" />
      {/* early stars */}
      {Array.from({length: 42}).map((_, i) => (
        <circle key={'s' + i} cx={-100 + rnd(i * 3.1) * 940} cy={-60 + rnd(i * 5.7) * 330}
          r={1.4 + rnd(i) * 1.8} fill="#fff" opacity={(1 - day) * (0.25 + 0.45 * Math.abs(Math.sin(t * 1.4 + i)))} />
      ))}

      {/* sun + clouds (slowest layer) */}
      <g transform={`translate(${L(0.12)} 0)`}>
        <circle cx={545} cy={655} r={265} fill="url(#sunGlow)" />
        <circle cx={545} cy={655} r={74} fill="#ffe9a8" />
        <circle cx={545} cy={655} r={62} fill="#fff6d8" />
        <Cloud x={150 + Math.sin(t * 0.11) * 9} y={215} s={1.05} warm="#f6c6c0" />
        <Cloud x={520 + Math.sin(t * 0.09 + 2) * 11} y={140} s={0.8} warm="#e8b8d4" />
        <Cloud x={700} y={330} s={0.65} warm="#ffc9a3" />
        <Cloud x={-40} y={400} s={0.7} warm="#f2a9a0" />
        {/* distant birds */}
        {[0, 1, 2].map((i) => {
          const bx = 90 + i * 64 + t * 13, by = 300 + i * 34 + Math.sin(t * 2 + i * 2) * 6;
          const flap = Math.sin(t * 9 + i * 1.7) * 7;
          return <path key={'b' + i} d={`M ${bx - 15} ${by + flap} Q ${bx} ${by - 8} ${bx + 2} ${by} Q ${bx + 6} ${by - 8} ${bx + 20} ${by + flap}`}
            fill="none" stroke="#3a2b4d" strokeWidth={3.6} strokeLinecap="round" opacity={0.8} />;
        })}
      </g>

      {/* hills */}
      <g transform={`translate(${L(0.3)} 0)`}>
        <path d="M -260 800 Q -60 600 170 690 Q 360 560 560 675 Q 760 575 980 700 L 980 830 L -260 830 Z" fill="#5b5aa0" opacity={0.85} />
        <path d="M -260 825 Q 40 665 300 745 Q 540 650 800 750 Q 920 705 1000 745 L 1000 850 L -260 850 Z" fill="#3f6b63" />
        <path d="M 120 700 Q 300 640 470 700" fill="none" stroke="#ffb37e" strokeWidth={6} opacity={0.5} strokeLinecap="round" />
      </g>

      {/* far trees + pond */}
      <g transform={`translate(${L(0.5)} 0)`}>
        <Tree x={-30} y={845} s={0.85} tone={1} />
        <Tree x={770} y={850} s={0.95} tone={2} />
        <Tree x={640} y={838} s={0.62} tone={0} />
        <ellipse cx={330} cy={892} rx={430} ry={62} fill="url(#pond)" />
        {Array.from({length: 26}).map((_, i) => {
          const y = 852 + rnd(i * 2.3) * 72;
          const x = -40 + rnd(i * 4.1) * 720 + Math.sin(t * 1.8 + i * 2.4) * 9;
          const w = 22 + rnd(i * 6) * 58 * (1 - Math.abs(y - 892) / 90);
          return <path key={'w' + i} d={`M ${x} ${y} h ${Math.max(12, w)}`} stroke={i % 3 ? '#ffd9a8' : '#fff3c4'}
            strokeWidth={4.5} strokeLinecap="round" opacity={0.35 + 0.4 * Math.abs(Math.sin(t * 2.2 + i))} />;
        })}
        <path d="M 470 848 Q 545 838 620 850" fill="none" stroke="#ffe9a8" strokeWidth={9} strokeLinecap="round" opacity={0.75} />
      </g>

      {/* ground + village path */}
      <g transform={`translate(${L(0.72)} 0)`}>
        <path d="M -280 918 Q 360 862 1000 918 L 1000 1460 L -280 1460 Z" fill="url(#ground)" />
        <path d="M -280 1092 Q 220 1006 620 1032 Q 880 1048 1000 1075 L 1000 1215 Q 560 1140 120 1168 Q -160 1180 -280 1205 Z" fill="url(#pathG)" />
        <path d="M -280 1092 Q 220 1006 620 1032 Q 880 1048 1000 1075" fill="none" stroke="#ffd9a8" strokeWidth={7} opacity={0.7} />
        {Array.from({length: 30}).map((_, i) => (
          <ellipse key={'p' + i} cx={-200 + rnd(i * 3.7) * 1120} cy={1060 + rnd(i * 5.3) * 120}
            rx={9 + rnd(i) * 20} ry={4 + rnd(i * 2) * 5} fill="#a86a3e" opacity={0.4} />
        ))}
        <Tree x={30} y={1015} s={1.02} tone={0} />
        <Tree x={905} y={1030} s={1.12} tone={3} />
        {/* fence posts */}
        {[0, 1, 2, 3].map((i) => (
          <g key={'f' + i} transform={`translate(${600 + i * 78} ${962 - i * 4})`}>
            <rect x={-6} y={-52} width={13} height={58} rx={5} fill="#7d5236" />
            <rect x={-6} y={-52} width={5} height={58} rx={2} fill="#9a6b47" />
          </g>
        ))}
        <path d="M 596 928 Q 720 912 842 920 M 596 952 Q 720 938 842 944" fill="none" stroke="#8a5f3d" strokeWidth={8} strokeLinecap="round" />
        {/* grass + flowers mid layer */}
        {Array.from({length: 46}).map((_, i) => (
          <GrassTuft key={'g' + i} x={-220 + rnd(i * 4.7) * 1160} y={950 + rnd(i * 6.1) * 300}
            s={0.65 + rnd(i * 2) * 0.8} c={i % 2 ? '#57a367' : '#3f8a52'} />
        ))}
        {Array.from({length: 30}).map((_, i) => (
          <g key={'fl' + i} transform={`translate(${-180 + rnd(i * 5.9) * 1080} ${980 + rnd(i * 3.3) * 250})`}>
            {[0, 72, 144, 216, 288].map((a) => (
              <circle key={a} cx={Math.cos(a * Math.PI / 180) * 6} cy={Math.sin(a * Math.PI / 180) * 6} r={5}
                fill={['#ff8fab', '#ffd166', '#fff3e2', '#c39bd3'][i % 4]} />
            ))}
            <circle r={3.6} fill="#ff9e5e" />
          </g>
        ))}
      </g>
    </g>
  );
};

export const Foreground: React.FC<{t: number; cam: number}> = ({t, cam}) => (
  <g transform={`translate(${-cam * 300} 0)`} opacity={0.96}>
    <path d="M -320 1280 L -320 1218 Q 60 1162 420 1206 Q 760 1168 1060 1224 L 1060 1280 Z" fill="#173d2a" />
    {Array.from({length: 60}).map((_, i) => {
      const x = -300 + rnd(i * 4.3) * 1360;
      const sway = Math.sin(t * 1.7 + i * 1.3) * 5;
      return (
        <path key={i} d={`M ${x} 1290 Q ${x + sway} ${1218 - rnd(i) * 46} ${x + 14 + sway * 1.6} ${1172 - rnd(i * 3) * 62}`}
          fill="none" stroke={i % 2 ? '#1f5238' : '#2a6b47'} strokeWidth={11} strokeLinecap="round" />
      );
    })}
    {Array.from({length: 16}).map((_, i) => (
      <circle key={'ff' + i} cx={-160 + rnd(i * 7.7) * 1040} cy={1130 + rnd(i * 3.9) * 110}
        r={4.5} fill={['#ff8fab', '#ffd166'][i % 2]} opacity={0.9} />
    ))}
  </g>
);

// Foreground pond the characters interact with + bank stone with hidden paw-print
export const PondFront: React.FC<{t: number}> = ({t}) => (
  <g>
    <defs>
      <linearGradient id="pondFront" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stopColor="#a8dcf0" /><stop offset="35%" stopColor="#5fb6d9" /><stop offset="100%" stopColor="#2e7fa8" />
      </linearGradient>
    </defs>
    <ellipse cx={360} cy={1046} rx={392} ry={104} fill="#c98d54" />
    <ellipse cx={360} cy={1036} rx={372} ry={96} fill="url(#pondFront)" />
    <ellipse cx={360} cy={1014} rx={330} ry={72} fill="#cdeefb" opacity={0.45} />
    {/* sandy bank strip the characters stand on */}
    <path d="M -32 1006 Q 360 962 752 1006 L 752 1046 Q 360 1002 -32 1046 Z" fill="#e8b07d" />
    <path d="M -32 1006 Q 360 962 752 1006" fill="none" stroke="#ffd9a8" strokeWidth={6} opacity={0.8} />
    <path d="M -32 1046 Q 360 1002 752 1046" fill="none" stroke="#c47f4e" strokeWidth={5} opacity={0.65} />
    {Array.from({length: 22}).map((_, i) => {
      const y = 982 + rnd(i * 2.9) * 104;
      const x = 30 + rnd(i * 4.7) * 620 + Math.sin(t * 1.9 + i * 2.2) * 8;
      return <path key={'pw' + i} d={`M ${x} ${y} h ${26 + rnd(i * 6) * 52}`} stroke="#eaf9ff"
        strokeWidth={4.5} strokeLinecap="round" opacity={0.3 + 0.42 * Math.abs(Math.sin(t * 2.3 + i * 1.4))} />;
    })}
    {/* lily pads + lotus */}
    {[[150, 1006], [560, 1078], [452, 972]].map(([x, y], i) => (
      <g key={'lp' + i} transform={`translate(${x + Math.sin(t * 1.3 + i * 2) * 4} ${y})`}>
        <path d="M 0 0 L 34 -10 A 36 15 0 1 0 34 10 Z" fill="#3f9e5f" stroke="#2a6b47" strokeWidth={3.5} />
        {i === 0 && (
          <g transform="translate(2 -12)">
            <path d="M 0 6 Q -14 -8 -6 -20 Q 0 -10 0 6 Q 0 -12 7 -21 Q 14 -8 0 6" fill="#ff9ec4" stroke="#d65f92" strokeWidth={3} />
            <circle cy={-4} r={4.5} fill="#ffd166" />
          </g>
        )}
      </g>
    ))}
    {/* reeds */}
    {[36, 66, 648, 684].map((x, i) => (
      <g key={'rd' + i}>
        <path d={`M ${x} 1040 Q ${x + Math.sin(t * 1.6 + i) * 6} 950 ${x + 8} 884`} fill="none" stroke="#2a6b47" strokeWidth={8} strokeLinecap="round" />
        <rect x={x + 1} y={852} width={13} height={44} rx={6.5} fill="#8a5a33" stroke="#5d3a26" strokeWidth={3} />
      </g>
    ))}
    {/* bank stone with HIDDEN paw-print (find-it game) */}
    <g transform="translate(648 936)">
      <path d="M -58 26 Q -64 -22 -18 -34 Q 34 -44 56 -8 Q 66 22 34 30 Q -24 38 -58 26 Z"
        fill="#9aa3ad" stroke="#5f6873" strokeWidth={5} strokeLinejoin="round" />
      <path d="M -44 -12 Q -10 -30 30 -22" fill="none" stroke="#c7ced6" strokeWidth={7} strokeLinecap="round" />
      <g fill="#6d7681" opacity={0.92} transform="rotate(-14)">
        <ellipse cx={2} cy={8} rx={13} ry={10} />
        <circle cx={-15} cy={-6} r={5.5} /><circle cx={-5} cy={-11} r={5.8} />
        <circle cx={6} cy={-11} r={5.8} /><circle cx={16} cy={-6} r={5.5} />
      </g>
    </g>
    <g transform="translate(96 986)">
      <path d="M -40 18 Q -44 -14 -8 -22 Q 30 -26 40 2 Q 44 20 14 24 Q -26 28 -40 18 Z"
        fill="#8b949e" stroke="#5f6873" strokeWidth={5} strokeLinejoin="round" />
      <path d="M -28 -8 Q 0 -20 26 -12" fill="none" stroke="#bcc4cd" strokeWidth={6} strokeLinecap="round" />
    </g>
  </g>
);
