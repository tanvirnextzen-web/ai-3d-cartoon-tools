import React from 'react';

export const OUT = '#38222e';
const sw = {stroke: OUT, strokeWidth: 5, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const};

export type BoyProps = {
  swing: number;      // -1..1 walk swing
  bob: number;        // px
  point: number;      // 0..1 right arm pointing up-right
  surprise: number;   // 0..1
  mouth: number;      // 0..1 open
  blink: number;      // 0..1 closed
  lookX: number; lookY: number; // -1..1
  hairBounce: number; // px
  smile: number;      // 0..1
  angry?: number;     // 0..1 slanted brows
  wave?: number;      // -1..1 wave oscillation (arm up)
  holdBelly?: number; // 0..1 both hands on belly (hungry)
};

const Eye: React.FC<{cx: number; cy: number; blink: number; lookX: number; lookY: number; widen: number; iris: string}> =
({cx, cy, blink, lookX, lookY, widen, iris}) => {
  const sy = Math.max(0.06, (1 - blink) * (1 + widen * 0.18));
  return (
    <g transform={`translate(${cx} ${cy}) scale(1 ${sy})`}>
      <ellipse cx={0} cy={0} rx={16.5} ry={21} fill="#fffdf8" {...sw} strokeWidth={4} />
      <g transform={`translate(${lookX * 5} ${lookY * 5})`}>
        <circle cx={0} cy={1} r={9.5} fill={iris} />
        <circle cx={0} cy={1} r={5} fill="#241318" />
        <circle cx={-3.2} cy={-3} r={3.1} fill="#fff" />
        <circle cx={3.6} cy={4.4} r={1.7} fill="#fff" opacity={0.9} />
      </g>
      <path d="M -16 -8 Q 0 -24 16 -8" fill="none" {...sw} strokeWidth={4.5} />
    </g>
  );
};

export const Boy: React.FC<BoyProps> = (p) => {
  const legSwing = p.swing * 26;
  const armSwing = p.swing * 24;
  const browY = -p.surprise * 11;
  const mouthH = 3 + p.mouth * 17 + p.surprise * 4;
  const pointAngle = -128 * p.point - (p.wave !== undefined ? 148 + p.wave * 22 : 0);
  return (
    <g>
      <defs>
        <linearGradient id="skin" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#f7c08a" /><stop offset="55%" stopColor="#eda96e" /><stop offset="100%" stopColor="#dd8f52" />
        </linearGradient>
        <linearGradient id="shirt" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#ff8a5c" /><stop offset="55%" stopColor="#f2603e" /><stop offset="100%" stopColor="#d63f26" />
        </linearGradient>
        <linearGradient id="shorts" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#2e5f8a" /><stop offset="100%" stopColor="#1d4066" />
        </linearGradient>
        <linearGradient id="hairG" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#4a2c20" /><stop offset="100%" stopColor="#2b1810" />
        </linearGradient>
      </defs>

      {/* far arm (left) */}
      <g transform={`rotate(${-armSwing - (p.holdBelly ?? 0) * 60} -58 -322)`}>
        <path d="M -58 -330 Q -82 -280 -76 -228" fill="none" stroke={OUT} strokeWidth={35} strokeLinecap="round" />
        <path d="M -58 -330 Q -82 -280 -76 -228" fill="none" stroke="#e8a065" strokeWidth={26} strokeLinecap="round" />
        <path d="M -58 -330 Q -82 -280 -76 -228" fill="none" {...sw} strokeWidth={27} opacity={0} />
        <circle cx={-76} cy={-220} r={16} fill="url(#skin)" {...sw} strokeWidth={4} />
        <path d="M -86 -214 q 4 7 10 8 M -76 -210 q 1 8 7 11" fill="none" {...sw} strokeWidth={3} />
        <path d="M -84 -336 Q -66 -352 -46 -340 L -40 -298 Q -66 -288 -86 -300 Z" fill="url(#shirt)" {...sw} />
      </g>

      {/* legs */}
      {[{hip: -27, ang: legSwing, far: true}, {hip: 27, ang: -legSwing, far: false}].map((l, i) => (
        <g key={i} transform={`rotate(${l.ang} ${l.hip} -198)`} opacity={l.far ? 0.92 : 1}>
          <path d={`M ${l.hip} -205 L ${l.hip} -52`} stroke={OUT} strokeWidth={38} strokeLinecap="round" fill="none" />
          <path d={`M ${l.hip} -205 L ${l.hip} -52`} stroke="#eda96e" strokeWidth={29} strokeLinecap="round" fill="none" />
          {/* shoe */}
          <g transform={`translate(${l.hip} -34)`}>
            <path d="M -17 -16 Q -20 8 -8 12 L 34 12 Q 46 10 43 -2 Q 40 -14 22 -16 L 4 -20 Q -12 -22 -17 -16 Z"
              fill={l.far ? '#e8e2d8' : '#fff7ec'} {...sw} strokeWidth={4.5} />
            <path d="M -18 6 L 44 6 L 44 14 Q 12 19 -14 14 Z" fill="#c93b2e" {...sw} strokeWidth={4} />
            <path d="M -2 -14 l 10 8 M 8 -15 l 10 8" {...sw} strokeWidth={3.2} fill="none" />
            <path d="M -16 -4 Q 6 -10 30 -6" fill="none" stroke="#f2603e" strokeWidth={6} strokeLinecap="round" />
          </g>
          {/* shorts leg */}
          <path d={`M ${l.hip - 27} -232 L ${l.hip + 27} -232 L ${l.hip + 24} -158 Q ${l.hip} -148 ${l.hip - 24} -158 Z`}
            fill="url(#shorts)" {...sw} />
          <path d={`M ${l.hip - 22} -168 Q ${l.hip} -160 ${l.hip + 22} -168`} fill="none" stroke="#7fb2d9" strokeWidth={4} opacity={0.65} />
        </g>
      ))}

      <g transform={`translate(0 ${p.bob})`}>
        {/* torso / t-shirt */}
        <path d="M -62 -338 Q 0 -358 62 -338 L 70 -226 Q 68 -202 40 -198 L -40 -198 Q -68 -202 -70 -226 Z"
          fill="url(#shirt)" {...sw} />
        <path d="M -68 -262 Q 0 -246 68 -262 L 70 -232 Q 0 -216 -70 -232 Z" fill="#ffd166" opacity={0.95} />
        <path d="M -46 -330 Q -38 -280 -44 -238 M 48 -326 Q 42 -282 50 -240" fill="none" stroke="#b9331d" strokeWidth={4.5} opacity={0.55} strokeLinecap="round" />
        <path d="M 62 -336 Q 70 -280 66 -228" fill="none" stroke="#ffb37e" strokeWidth={7} opacity={0.8} strokeLinecap="round" />
        {/* collar */}
        <path d="M -30 -350 Q 0 -326 30 -350 Q 26 -366 0 -368 Q -26 -366 -30 -350 Z" fill="#c93b2e" {...sw} strokeWidth={4} />
        {/* neck */}
        <path d="M -16 -378 L -16 -348 Q 0 -338 16 -348 L 16 -378 Z" fill="#e09a5f" {...sw} strokeWidth={4} />

        {/* near arm (right) — points */}
        <g transform={`rotate(${armSwing + pointAngle + (p.holdBelly ?? 0) * 60} 58 -322)`}>
          <path d="M 58 -330 Q 84 -282 78 -226" fill="none" stroke={OUT} strokeWidth={36} strokeLinecap="round" />
          <path d="M 58 -330 Q 84 -282 78 -226" fill="none" stroke="#eda96e" strokeWidth={27} strokeLinecap="round" />
          <circle cx={78} cy={-218} r={16.5} fill="url(#skin)" {...sw} strokeWidth={4} />
          {p.point > 0.5
            ? <path d="M 80 -206 L 90 -178" {...sw} strokeWidth={9} fill="none" />
            : <path d="M 68 -210 q 5 8 12 8 M 79 -208 q 2 8 8 10" fill="none" {...sw} strokeWidth={3} />}
          <path d="M 44 -342 Q 66 -354 86 -338 L 88 -296 Q 64 -286 42 -298 Z" fill="url(#shirt)" {...sw} />
          <path d="M 84 -334 Q 88 -314 86 -298" fill="none" stroke="#ffb37e" strokeWidth={6} opacity={0.85} strokeLinecap="round" />
        </g>

        {/* ears */}
        <circle cx={-74} cy={-402} r={17} fill="url(#skin)" {...sw} strokeWidth={4.5} />
        <circle cx={74} cy={-402} r={17} fill="url(#skin)" {...sw} strokeWidth={4.5} />
        <path d="M -78 -408 q 8 4 6 13 M 78 -408 q -8 4 -6 13" fill="none" stroke="#c97c42" strokeWidth={3.5} strokeLinecap="round" />

        {/* head */}
        <ellipse cx={0} cy={-404} rx={76} ry={70} fill="url(#skin)" {...sw} />
        <path d="M 58 -458 Q 78 -420 70 -376" fill="none" stroke="#ffd9a8" strokeWidth={8} opacity={0.75} strokeLinecap="round" />
        <ellipse cx={-46} cy={-372} rx={15} ry={9} fill="#f49b7a" opacity={0.75} />
        <ellipse cx={46} cy={-372} rx={15} ry={9} fill="#f49b7a" opacity={0.75} />

        {/* curly hair */}
        <g transform={`translate(0 ${p.hairBounce})`}>
          {[
            [-62, -448, 27], [-38, -468, 31], [-8, -476, 33], [24, -472, 32], [52, -458, 29],
            [70, -434, 24], [-74, -426, 23], [-48, -440, 26], [40, -442, 27], [4, -452, 30],
          ].map(([cx, cy, r], i) => (
            <circle key={i} cx={cx} cy={cy} r={r} fill="url(#hairG)" />
          ))}
          <path d="M -76 -430 Q -80 -486 -20 -500 Q 48 -512 76 -462 Q 84 -436 72 -420 Q 58 -448 30 -440 Q 6 -462 -22 -444 Q -52 -456 -64 -430 Q -72 -418 -76 -430 Z"
            fill="url(#hairG)" {...sw} strokeWidth={4.5} />
          <path d="M -52 -472 q 14 -12 30 -8 M -6 -486 q 16 -8 30 0 M 34 -470 q 14 -4 22 6"
            fill="none" stroke="#8a5a3b" strokeWidth={5} strokeLinecap="round" opacity={0.9} />
          <path d="M 56 -486 Q 76 -464 78 -438" fill="none" stroke="#ffb37e" strokeWidth={6} opacity={0.7} strokeLinecap="round" />
        </g>

        {/* brows */}
        <path d={`M -48 ${-442 + browY - (p.angry ?? 0) * 8} Q -30 ${-452 + browY - p.surprise * 4 + (p.angry ?? 0) * 6} -13 ${-443 + browY + (p.angry ?? 0) * 11}`} fill="none" {...sw} strokeWidth={6} />
        <path d={`M 13 ${-443 + browY + (p.angry ?? 0) * 11} Q 30 ${-452 + browY - p.surprise * 4 + (p.angry ?? 0) * 6} 48 ${-442 + browY - (p.angry ?? 0) * 8}`} fill="none" {...sw} strokeWidth={6} />

        <Eye cx={-30} cy={-412} blink={p.blink} lookX={p.lookX} lookY={p.lookY} widen={p.surprise} iris="#5a3421" />
        <Eye cx={30} cy={-412} blink={p.blink} lookX={p.lookX} lookY={p.lookY} widen={p.surprise} iris="#5a3421" />

        {/* nose + mouth */}
        <path d="M 2 -396 Q 9 -388 1 -383" fill="none" stroke="#c97c42" strokeWidth={4} strokeLinecap="round" />
        {p.mouth > 0.12 || p.surprise > 0.6 ? (
          <g>
            <ellipse cx={0} cy={-362} rx={13 + p.smile * 5} ry={mouthH} fill="#7c2d2d" {...sw} strokeWidth={4} />
            <ellipse cx={0} cy={-362 + mouthH * 0.45} rx={8} ry={mouthH * 0.38} fill="#e56b6b" />
            <path d={`M ${-13 - p.smile * 5} ${-362 - mouthH * 0.55} Q 0 ${-362 - mouthH - 2} ${13 + p.smile * 5} ${-362 - mouthH * 0.55} L ${11 + p.smile * 4} ${-358 - mouthH * 0.4} Q 0 ${-356 - mouthH * 0.75} ${-11 - p.smile * 4} ${-358 - mouthH * 0.4} Z`} fill="#fff" />
          </g>
        ) : (
          <path d={`M -16 -366 Q 0 ${-352 + p.smile * 4} 16 -366`} fill="none" {...sw} strokeWidth={5} />
        )}
      </g>
    </g>
  );
};

export type CatProps = {
  swing: number; bob: number; mouth: number; blink: number;
  lookX: number; lookY: number; tailSway: number; earPerk: number; happy: number;
  pawReach?: number; // 0..1 front paw reaching forward/up
};

export const Cat: React.FC<CatProps> = (p) => {
  const legSwing = p.swing * 22;
  return (
    <g>
      <defs>
        <linearGradient id="fur" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#ffb35c" /><stop offset="55%" stopColor="#f68b2e" /><stop offset="100%" stopColor="#e06f16" />
        </linearGradient>
        <linearGradient id="furHead" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#ffc078" /><stop offset="100%" stopColor="#f07f1d" />
        </linearGradient>
      </defs>

      {/* tail */}
      <g transform={`rotate(${p.tailSway} -88 -92)`}>
        <path d="M -88 -92 Q -150 -110 -146 -176 Q -144 -208 -118 -214" fill="none" stroke={OUT} strokeWidth={39} strokeLinecap="round" />
        <path d="M -88 -92 Q -150 -110 -146 -176 Q -144 -208 -118 -214" fill="none" stroke="#f68b2e" strokeWidth={30} strokeLinecap="round" />
        <circle cx={-116} cy={-214} r={17} fill="#fff3e2" {...sw} strokeWidth={4} />
        <path d="M -138 -150 q 12 4 24 0 M -146 -118 q 12 5 24 1" fill="none" stroke="#c25a0e" strokeWidth={7} strokeLinecap="round" />
      </g>

      {/* far legs */}
      {[{x: -62, ang: legSwing}, {x: 48, ang: -legSwing}].map((l, i) => (
        <g key={'f' + i} transform={`rotate(${l.ang} ${l.x} -58)`} opacity={0.88}>
          <path d={`M ${l.x} -66 L ${l.x} -14`} stroke={OUT} strokeWidth={33} strokeLinecap="round" fill="none" />
          <path d={`M ${l.x} -66 L ${l.x} -14`} stroke="#e07c22" strokeWidth={24} strokeLinecap="round" fill="none" />
          <ellipse cx={l.x + 5} cy={-9} rx={18} ry={11} fill="#fff3e2" {...sw} strokeWidth={4} />
        </g>
      ))}

      <g transform={`translate(0 ${p.bob})`}>
        {/* body */}
        <ellipse cx={-8} cy={-88} rx={98} ry={63} fill="url(#fur)" {...sw} />
        <ellipse cx={22} cy={-58} rx={58} ry={34} fill="#fff3e2" opacity={0.95} />
        <path d="M -70 -138 q 8 22 2 42 M -34 -148 q 9 24 3 46 M 4 -150 q 9 22 4 42" fill="none" stroke="#c25a0e" strokeWidth={9} strokeLinecap="round" opacity={0.8} />
        <path d="M 62 -132 Q 88 -96 74 -58" fill="none" stroke="#ffd9a8" strokeWidth={8} opacity={0.8} strokeLinecap="round" />

        {/* near legs */}
        {[{x: -38, ang: -legSwing}, {x: 70, ang: legSwing - (p.pawReach ?? 0) * 78}].map((l, i) => (
          <g key={'n' + i} transform={`rotate(${l.ang} ${l.x} -52)`}>
            <path d={`M ${l.x} -60 L ${l.x} -14`} stroke={OUT} strokeWidth={35} strokeLinecap="round" fill="none" />
            <path d={`M ${l.x} -60 L ${l.x} -14`} stroke="#f68b2e" strokeWidth={26} strokeLinecap="round" fill="none" />
            <ellipse cx={l.x + 6} cy={-9} rx={19} ry={11.5} fill="#fff3e2" {...sw} strokeWidth={4} />
            <path d={`M ${l.x + 12} -17 v 9 M ${l.x + 20} -15 v 8`} {...sw} strokeWidth={3} fill="none" />
          </g>
        ))}

        {/* ears */}
        <g transform={`rotate(${-p.earPerk * 7} 44 -168)`}>
          <path d="M 30 -158 Q 22 -206 44 -214 Q 66 -202 62 -162 Q 46 -150 30 -158 Z" fill="url(#furHead)" {...sw} />
          <path d="M 40 -168 Q 38 -194 47 -198 Q 56 -190 54 -168 Q 47 -162 40 -168 Z" fill="#ffb3c1" />
        </g>
        <g transform={`rotate(${p.earPerk * 7} 118 -168)`}>
          <path d="M 100 -162 Q 98 -206 122 -212 Q 142 -198 134 -156 Q 116 -148 100 -162 Z" fill="url(#furHead)" {...sw} />
          <path d="M 110 -168 Q 110 -194 121 -196 Q 130 -188 126 -166 Q 118 -160 110 -168 Z" fill="#ffb3c1" />
        </g>

        {/* head */}
        <ellipse cx={82} cy={-126} rx={63} ry={57} fill="url(#furHead)" {...sw} />
        <path d="M 128 -162 Q 146 -128 134 -92" fill="none" stroke="#ffe0b3" strokeWidth={8} opacity={0.85} strokeLinecap="round" />
        <path d="M 58 -178 q 4 14 1 26 M 84 -182 q 4 15 1 27 M 110 -176 q 4 13 1 24" fill="none" stroke="#c25a0e" strokeWidth={7} strokeLinecap="round" opacity={0.85} />
        <ellipse cx={82} cy={-92} rx={34} ry={24} fill="#fff3e2" />
        <ellipse cx={42} cy={-104} rx={12} ry={7.5} fill="#f49b7a" opacity={0.8} />
        <ellipse cx={122} cy={-104} rx={12} ry={7.5} fill="#f49b7a" opacity={0.8} />

        <Eye cx={58} cy={-132} blink={p.blink} lookX={p.lookX} lookY={p.lookY} widen={p.happy} iris="#2e7d4f" />
        <Eye cx={106} cy={-132} blink={p.blink} lookX={p.lookX} lookY={p.lookY} widen={p.happy} iris="#2e7d4f" />
        <path d="M 42 -162 Q 58 -170 72 -163 M 92 -163 Q 106 -170 122 -162" fill="none" {...sw} strokeWidth={4.5} opacity={0.75} />

        {/* nose, mouth, whiskers */}
        <path d="M 74 -106 Q 82 -112 90 -106 Q 88 -97 82 -96 Q 76 -97 74 -106 Z" fill="#e56b8a" {...sw} strokeWidth={3.5} />
        {p.mouth > 0.12 ? (
          <g>
            <ellipse cx={82} cy={-84} rx={11} ry={3 + p.mouth * 11} fill="#7c2d2d" {...sw} strokeWidth={3.5} />
            <ellipse cx={82} cy={-80} rx={6.5} ry={2.5 + p.mouth * 4} fill="#e56b6b" />
          </g>
        ) : (
          <path d="M 82 -96 Q 82 -88 72 -87 M 82 -96 Q 82 -88 92 -87" fill="none" {...sw} strokeWidth={4} />
        )}
        <path d="M 48 -102 L 8 -110 M 48 -94 L 10 -88 M 116 -102 L 154 -110 M 116 -94 L 152 -88"
          fill="none" stroke="#fff7ec" strokeWidth={3.5} strokeLinecap="round" opacity={0.95} />
      </g>
    </g>
  );
};

export type MiniProps = {
  mouth: number; blink: number; lookX: number; lookY: number;
  earFlop: number; // 0..1 ears flop outward
  happy: number;   // 0..1
};

// মিনি — chubby white rabbit, light red eyes, light pink inner ears (locked design)
export const Mini: React.FC<MiniProps> = (p) => {
  const flop = p.earFlop * 26;
  return (
    <g>
      <defs>
        <linearGradient id="miniFur" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#ffffff" /><stop offset="60%" stopColor="#fdf3ee" /><stop offset="100%" stopColor="#f3ddd4" />
        </linearGradient>
        <linearGradient id="miniEar" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#ffd3dd" /><stop offset="100%" stopColor="#ffb3c4" />
        </linearGradient>
      </defs>

      {/* tail puff */}
      <circle cx={72} cy={-52} r={27} fill="url(#miniFur)" {...sw} strokeWidth={4.5} />
      <circle cx={62} cy={-66} r={16} fill="#fff" />

      {/* feet */}
      <ellipse cx={-42} cy={-12} rx={34} ry={15} fill="url(#miniFur)" {...sw} strokeWidth={4.5} />
      <ellipse cx={42} cy={-12} rx={34} ry={15} fill="url(#miniFur)" {...sw} strokeWidth={4.5} />
      <ellipse cx={-42} cy={-13} rx={15} ry={8} fill="#ffc9d4" />
      <ellipse cx={42} cy={-13} rx={15} ry={8} fill="#ffc9d4" />
      <path d="M -58 -20 v 10 M 58 -20 v 10" {...sw} strokeWidth={3} fill="none" opacity={0.6} />

      {/* chubby body */}
      <ellipse cx={0} cy={-78} rx={76} ry={66} fill="url(#miniFur)" {...sw} />
      <ellipse cx={0} cy={-58} rx={44} ry={40} fill="#fff" opacity={0.9} />
      <path d="M 58 -118 Q 76 -82 62 -44" fill="none" stroke="#ffd9c9" strokeWidth={8} opacity={0.85} strokeLinecap="round" />

      {/* little arms */}
      <g transform={`rotate(${-p.happy * 34} -58 -96)`}>
        <path d="M -58 -100 Q -82 -78 -74 -52" fill="none" stroke={OUT} strokeWidth={31} strokeLinecap="round" />
        <path d="M -58 -100 Q -82 -78 -74 -52" fill="none" stroke="#fdf3ee" strokeWidth={22} strokeLinecap="round" />
        <circle cx={-73} cy={-46} r={14} fill="url(#miniFur)" {...sw} strokeWidth={4} />
      </g>
      <g transform={`rotate(${p.happy * 34} 58 -96)`}>
        <path d="M 58 -100 Q 82 -78 74 -52" fill="none" stroke={OUT} strokeWidth={31} strokeLinecap="round" />
        <path d="M 58 -100 Q 82 -78 74 -52" fill="none" stroke="#fdf3ee" strokeWidth={22} strokeLinecap="round" />
        <circle cx={73} cy={-46} r={14} fill="url(#miniFur)" {...sw} strokeWidth={4} />
      </g>

      {/* long ears */}
      <g transform={`rotate(${-9 - flop} -30 -196)`}>
        <path d="M -52 -182 Q -62 -292 -34 -308 Q -6 -296 -12 -186 Q -32 -172 -52 -182 Z" fill="url(#miniFur)" {...sw} />
        <path d="M -42 -196 Q -48 -278 -33 -290 Q -18 -280 -22 -198 Q -32 -188 -42 -196 Z" fill="url(#miniEar)" />
      </g>
      <g transform={`rotate(${9 + flop} 30 -196)`}>
        <path d="M 12 -186 Q 6 -296 34 -308 Q 62 -292 52 -182 Q 32 -172 12 -186 Z" fill="url(#miniFur)" {...sw} />
        <path d="M 22 -198 Q 18 -280 33 -290 Q 48 -278 42 -196 Q 32 -188 22 -198 Z" fill="url(#miniEar)" />
      </g>

      {/* head */}
      <ellipse cx={0} cy={-168} rx={66} ry={58} fill="url(#miniFur)" {...sw} />
      <path d="M 50 -202 Q 66 -168 54 -134" fill="none" stroke="#ffe3d3" strokeWidth={8} opacity={0.9} strokeLinecap="round" />
      <ellipse cx={-42} cy={-142} rx={15} ry={9.5} fill="#ffb3c4" opacity={0.85} />
      <ellipse cx={42} cy={-142} rx={15} ry={9.5} fill="#ffb3c4" opacity={0.85} />
      <path d="M -14 -222 q 4 -12 14 -14 M 2 -224 q 8 -10 16 -8" fill="none" {...sw} strokeWidth={4} opacity={0.55} />

      <Eye cx={-26} cy={-176} blink={p.blink} lookX={p.lookX} lookY={p.lookY} widen={p.happy} iris="#d6455a" />
      <Eye cx={26} cy={-176} blink={p.blink} lookX={p.lookX} lookY={p.lookY} widen={p.happy} iris="#d6455a" />
      <path d="M -42 -204 Q -26 -211 -11 -205 M 11 -205 Q 26 -211 42 -204" fill="none" {...sw} strokeWidth={4.5} opacity={0.7} />

      {/* nose + mouth + buck teeth */}
      <path d="M -8 -152 Q 0 -158 8 -152 Q 6 -144 0 -143 Q -6 -144 -8 -152 Z" fill="#f27d98" {...sw} strokeWidth={3.5} />
      {p.mouth > 0.12 ? (
        <g>
          <ellipse cx={0} cy={-130} rx={12} ry={3 + p.mouth * 12} fill="#7c2d2d" {...sw} strokeWidth={3.5} />
          <ellipse cx={0} cy={-125} rx={7} ry={2.5 + p.mouth * 4.5} fill="#e56b6b" />
          <rect x={-8} y={-141} width={16} height={11} rx={3} fill="#fff" {...sw} strokeWidth={3} />
          <path d="M 0 -141 v 11" {...sw} strokeWidth={2.5} />
        </g>
      ) : (
        <g>
          <path d="M 0 -143 Q 0 -136 -10 -135 M 0 -143 Q 0 -136 10 -135" fill="none" {...sw} strokeWidth={4} />
          <rect x={-7} y={-136} width={14} height={12} rx={3} fill="#fff" {...sw} strokeWidth={3} />
          <path d="M 0 -136 v 12" {...sw} strokeWidth={2.5} />
        </g>
      )}
      <path d="M -40 -150 L -74 -156 M -40 -142 L -72 -138 M 40 -150 L 74 -156 M 40 -142 L 72 -138"
        fill="none" stroke="#e8d8d2" strokeWidth={3.2} strokeLinecap="round" />
    </g>
  );
};

export type MaProps = {
  swing: number; bob: number; mouth: number; blink: number;
  lookX: number; lookY: number; smile: number; plate: number; // 0..1 plate in hands
  sway: number; // saree sway px
};

// মা — teal saree, hair bun, warm mother (locked design)
export const Ma: React.FC<MaProps> = (p) => {
  const legSwing = p.swing * 17;
  return (
    <g>
      <defs>
        <linearGradient id="maSkin" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#f8c491" /><stop offset="100%" stopColor="#e29a5e" />
        </linearGradient>
        <linearGradient id="saree" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#1b9aaa" /><stop offset="55%" stopColor="#0f7d8c" /><stop offset="100%" stopColor="#0a5d6e" />
        </linearGradient>
        <linearGradient id="maHair" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#5a3a28" /><stop offset="100%" stopColor="#33200f" />
        </linearGradient>
      </defs>

      {/* feet peeking under saree hem, walking */}
      {[{hip: -26, ang: legSwing}, {hip: 26, ang: -legSwing}].map((l, i) => (
        <g key={i} transform={`rotate(${l.ang} ${l.hip} -120)`}>
          <path d={`M ${l.hip} -130 L ${l.hip} -26`} stroke={OUT} strokeWidth={34} strokeLinecap="round" fill="none" />
          <path d={`M ${l.hip} -130 L ${l.hip} -26`} stroke="#eda96e" strokeWidth={25} strokeLinecap="round" fill="none" />
          <g transform={`translate(${l.hip} -14)`}>
            <path d="M -15 -10 Q -17 8 -5 11 L 32 11 Q 43 9 40 -1 Q 36 -11 18 -12 L 2 -15 Q -11 -16 -15 -10 Z"
              fill="#b83a5e" {...sw} strokeWidth={4.5} />
            <path d="M -14 4 L 40 4" stroke="#ffd166" strokeWidth={5} strokeLinecap="round" />
          </g>
        </g>
      ))}

      <g transform={`translate(0 ${p.bob})`}>
        {/* saree skirt */}
        <path d={`M -56 -330 Q 0 -348 56 -330 L ${74 + p.sway} -34 Q 40 -16 0 -20 Q -44 -16 ${-74 + p.sway} -34 Z`}
          fill="url(#saree)" {...sw} />
        <path d={`M ${-70 + p.sway} -58 Q 0 -38 ${70 + p.sway} -58 L ${73 + p.sway} -36 Q 0 -18 ${-73 + p.sway} -36 Z`} fill="#ffd166" opacity={0.92} />
        <path d="M -38 -320 Q -30 -200 -44 -70 M 30 -322 Q 38 -210 34 -76" fill="none" stroke="#084a59" strokeWidth={5} opacity={0.55} strokeLinecap="round" />
        <path d="M 56 -326 Q 66 -210 70 -60" fill="none" stroke="#5fd4c4" strokeWidth={7} opacity={0.7} strokeLinecap="round" />
        {/* torso blouse + saree drape diagonal */}
        <path d="M -54 -338 Q 0 -356 54 -338 L 58 -268 Q 0 -250 -58 -268 Z" fill="#0d6e7e" {...sw} />
        <path d="M -56 -344 L 30 -356 L 60 -282 L 44 -262 L -34 -330 Z" fill="url(#saree)" {...sw} strokeWidth={4.5} />
        <path d="M -50 -338 L 48 -272" stroke="#ffd166" strokeWidth={7} strokeLinecap="round" />
        <path d="M -18 -366 L -18 -338 Q 0 -328 18 -338 L 18 -366 Z" fill="#e8a065" {...sw} strokeWidth={4} />
        {/* gold necklace */}
        <path d="M -24 -350 Q 0 -326 24 -350" fill="none" stroke="#ffd166" strokeWidth={5} strokeLinecap="round" />
        <circle cy={-330} r={6} fill="#ffd166" {...sw} strokeWidth={3} />

        {/* arms forward holding plate */}
        {[-1, 1].map((side) => (
          <g key={side}>
            <path d={`M ${side * 52} -330 Q ${side * 84} -286 ${side * 62} -248`}
              fill="none" stroke={OUT} strokeWidth={34} strokeLinecap="round" />
            <path d={`M ${side * 52} -330 Q ${side * 84} -286 ${side * 62} -248`}
              fill="none" stroke="#eda96e" strokeWidth={25} strokeLinecap="round" />
            <path d={`M ${side * 34} -348 Q ${side * 62} -356 ${side * 76} -332 L ${side * 70} -296 Q ${side * 48} -288 ${side * 34} -300 Z`}
              fill="#0d6e7e" {...sw} strokeWidth={4.5} />
            {/* bangles */}
            <path d={`M ${side * 72} -262 q ${side * -8} 8 ${side * -16} 6`} fill="none" stroke="#ffd166" strokeWidth={6} strokeLinecap="round" />
            <circle cx={side * 58} cy={-240} r={15} fill="url(#maSkin)" {...sw} strokeWidth={4} />
          </g>
        ))}
        {/* plate of rice + fish + egg, held in both hands */}
        {p.plate > 0 && (
          <g opacity={p.plate} transform="translate(0 -252)">
            <ellipse cx={0} cy={8} rx={86} ry={20} fill="#e8eef2" {...sw} strokeWidth={4.5} />
            <ellipse cx={0} cy={2} rx={74} ry={16} fill="#ffffff" />
            <ellipse cx={-18} cy={-8} rx={44} ry={17} fill="#fffaf0" {...sw} strokeWidth={3.5} />
            <path d="M -44 -12 q 12 -8 24 -2 M -30 -20 q 14 -7 28 0" fill="none" stroke="#e8dcc4" strokeWidth={4} strokeLinecap="round" />
            {/* fried fish */}
            <g transform="translate(38 -10) rotate(-8)">
              <path d="M -30 0 Q -8 -14 20 -9 Q 34 -4 36 0 Q 30 8 12 10 Q -14 12 -30 0 Z" fill="#e8a13c" {...sw} strokeWidth={3.5} />
              <path d="M -28 0 L -44 -11 Q -40 0 -44 11 Z" fill="#c97c1e" {...sw} strokeWidth={3.5} />
              <circle cx={24} cy={-3} r={3.6} fill="#241318" />
            </g>
            <ellipse cx={-58} cy={-6} rx={13} ry={10} fill="#fff" {...sw} strokeWidth={3} />
            <circle cx={-58} cy={-7} r={5.5} fill="#ffb703" />
            {/* steam */}
            <path d="M -30 -34 q 6 -12 0 -24 M 4 -38 q 7 -13 0 -26 M 34 -32 q 6 -11 0 -22"
              fill="none" stroke="#ffffff" strokeWidth={5} strokeLinecap="round" opacity={0.75} />
          </g>
        )}

        {/* ears + earrings */}
        <circle cx={-66} cy={-398} r={15} fill="url(#maSkin)" {...sw} strokeWidth={4.5} />
        <circle cx={66} cy={-398} r={15} fill="url(#maSkin)" {...sw} strokeWidth={4.5} />
        <circle cx={-68} cy={-376} r={7} fill="#ffd166" {...sw} strokeWidth={3} />
        <circle cx={68} cy={-376} r={7} fill="#ffd166" {...sw} strokeWidth={3} />

        {/* head */}
        <ellipse cx={0} cy={-402} rx={68} ry={64} fill="url(#maSkin)" {...sw} />
        <path d="M 50 -452 Q 68 -416 60 -374" fill="none" stroke="#ffd9a8" strokeWidth={7} opacity={0.75} strokeLinecap="round" />
        <ellipse cx={-42} cy={-368} rx={14} ry={8.5} fill="#f49b7a" opacity={0.8} />
        <ellipse cx={42} cy={-368} rx={14} ry={8.5} fill="#f49b7a" opacity={0.8} />
        {/* hair + bun */}
        <circle cx={0} cy={-478} r={27} fill="url(#maHair)" {...sw} strokeWidth={4.5} />
        <path d="M -18 -492 q 18 -10 36 0" fill="none" stroke="#a97c50" strokeWidth={5} strokeLinecap="round" />
        <path d="M -68 -402 Q -74 -466 -20 -480 Q 44 -492 66 -448 Q 72 -420 62 -398 Q 52 -436 22 -428 Q -6 -448 -34 -430 Q -58 -442 -68 -402 Z"
          fill="url(#maHair)" {...sw} strokeWidth={4.5} />
        <path d="M -46 -458 q 22 -14 48 -10" fill="none" stroke="#a97c50" strokeWidth={5} strokeLinecap="round" />
        {/* bindi */}
        <circle cy={-428} r={5.5} fill="#c9184a" />
        {/* brows, eyes, lashes */}
        <path d="M -44 -436 Q -27 -445 -12 -437 M 12 -437 Q 27 -445 44 -436" fill="none" {...sw} strokeWidth={5.5} />
        <Eye cx={-27} cy={-408} blink={p.blink} lookX={p.lookX} lookY={p.lookY} widen={0} iris="#4a2c20" />
        <Eye cx={27} cy={-408} blink={p.blink} lookX={p.lookX} lookY={p.lookY} widen={0} iris="#4a2c20" />
        <path d="M -44 -420 l -8 -6 M 44 -420 l 8 -6" {...sw} strokeWidth={4} fill="none" />
        <path d="M 2 -392 Q 8 -385 1 -380" fill="none" stroke="#c97c42" strokeWidth={4} strokeLinecap="round" />
        {p.mouth > 0.12 ? (
          <g>
            <ellipse cx={0} cy={-358} rx={12 + p.smile * 4} ry={3 + p.mouth * 14} fill="#7c2d2d" {...sw} strokeWidth={4} />
            <ellipse cx={0} cy={-352} rx={7} ry={2.5 + p.mouth * 4} fill="#e56b6b" />
          </g>
        ) : (
          <path d={`M -15 -362 Q 0 ${-348 + p.smile * 4} 15 -362`} fill="none" stroke="#b83a5e" strokeWidth={5.5} strokeLinecap="round" />
        )}
      </g>
    </g>
  );
};

export type DogProps = {swing:number; bob:number; mouth:number; blink:number; lookX:number; lookY:number; tailSway:number; happy:number};
// ভুলু — brown village dog, red collar (locked design, first rig)
export const Dog: React.FC<DogProps> = (p) => {
  const legSwing = p.swing * 24;
  return (<g>
    <defs><linearGradient id="dogFur" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stopColor="#c98a56"/><stop offset="100%" stopColor="#9a5f30"/></linearGradient></defs>
    <g transform={`rotate(${p.tailSway} -92 -96)`}>
      <path d="M -92 -96 Q -148 -128 -138 -184" fill="none" stroke={OUT} strokeWidth={34} strokeLinecap="round"/>
      <path d="M -92 -96 Q -148 -128 -138 -184" fill="none" stroke="#b57a44" strokeWidth={25} strokeLinecap="round"/>
      <circle cx={-138} cy={-186} r={15} fill="#f3e2cc" {...sw} strokeWidth={4}/></g>
    {[{x:-64,ang:legSwing},{x:52,ang:-legSwing}].map((l,i)=>(
      <g key={'f'+i} transform={`rotate(${l.ang} ${l.x} -56)`} opacity={0.88}>
        <path d={`M ${l.x} -64 L ${l.x} -14`} stroke={OUT} strokeWidth={34} strokeLinecap="round" fill="none"/>
        <path d={`M ${l.x} -64 L ${l.x} -14`} stroke="#9a5f30" strokeWidth={25} strokeLinecap="round" fill="none"/>
        <ellipse cx={l.x+6} cy={-9} rx={19} ry={11} fill="#f3e2cc" {...sw} strokeWidth={4}/></g>))}
    <g transform={`translate(0 ${p.bob})`}>
      <ellipse cx={-6} cy={-90} rx={102} ry={62} fill="url(#dogFur)" {...sw}/>
      <ellipse cx={24} cy={-60} rx={56} ry={32} fill="#f3e2cc" opacity={0.95}/>
      <path d="M -66 -140 q 10 24 4 44 M -28 -150 q 10 24 4 46" fill="none" stroke="#7d4a24" strokeWidth={9} strokeLinecap="round" opacity={0.7}/>
      {[{x:-40,ang:-legSwing},{x:74,ang:legSwing}].map((l,i)=>(
        <g key={'n'+i} transform={`rotate(${l.ang} ${l.x} -52)`}>
          <path d={`M ${l.x} -60 L ${l.x} -14`} stroke={OUT} strokeWidth={36} strokeLinecap="round" fill="none"/>
          <path d={`M ${l.x} -60 L ${l.x} -14`} stroke="#b57a44" strokeWidth={27} strokeLinecap="round" fill="none"/>
          <ellipse cx={l.x+7} cy={-9} rx={20} ry={11.5} fill="#f3e2cc" {...sw} strokeWidth={4}/></g>))}
      {/* floppy ears */}
      <path d="M 34 -170 Q 6 -150 14 -96 Q 20 -66 44 -74 Q 58 -120 52 -162 Z" fill="#7d4a24" {...sw}/>
      <path d="M 122 -172 Q 152 -152 144 -98 Q 138 -68 114 -76 Q 100 -122 108 -164 Z" fill="#7d4a24" {...sw}/>
      <ellipse cx={80} cy={-128} rx={62} ry={57} fill="url(#dogFur)" {...sw}/>
      <ellipse cx={80} cy={-94} rx={36} ry={25} fill="#f3e2cc"/>
      <ellipse cx={40} cy={-106} rx={12} ry={7.5} fill="#e89a7a" opacity={0.8}/>
      <ellipse cx={120} cy={-106} rx={12} ry={7.5} fill="#e89a7a" opacity={0.8}/>
      <Eye cx={56} cy={-134} blink={p.blink} lookX={p.lookX} lookY={p.lookY} widen={p.happy} iris="#4a2c20"/>
      <Eye cx={104} cy={-134} blink={p.blink} lookX={p.lookX} lookY={p.lookY} widen={p.happy} iris="#4a2c20"/>
      <path d="M 40 -164 Q 56 -172 70 -165 M 90 -165 Q 104 -172 120 -164" fill="none" {...sw} strokeWidth={4.5} opacity={0.75}/>
      <ellipse cx={80} cy={-108} rx={13} ry={9} fill="#38222e"/>
      <circle cx={76} cy={-111} r={3.4} fill="#fff" opacity={0.85}/>
      {p.mouth > 0.12 ? (<g>
        <ellipse cx={80} cy={-84} rx={14} ry={4+p.mouth*13} fill="#7c2d2d" {...sw} strokeWidth={3.5}/>
        <path d="M 70 -78 Q 80 -58 92 -78 Q 86 -70 80 -70 Q 74 -70 70 -78 Z" fill="#f27d98" {...sw} strokeWidth={3}/>
      </g>) : <path d="M 80 -99 Q 80 -90 68 -89 M 80 -99 Q 80 -90 92 -89" fill="none" {...sw} strokeWidth={4}/>}
      {/* red collar + bell */}
      <path d="M 34 -76 Q 80 -58 126 -76 L 122 -58 Q 80 -42 38 -58 Z" fill="#d62839" {...sw} strokeWidth={4}/>
      <circle cx={80} cy={-50} r={10} fill="#ffd166" {...sw} strokeWidth={3.5}/>
      <circle cx={80} cy={-47} r={3} fill="#8a6a1e"/>
    </g>
  </g>);
};
