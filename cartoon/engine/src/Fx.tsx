import React from 'react';

/**
 * Cartoon effects ported from yt02 v3. Spec strings come from the
 * shot-list fx array: dust | speed | stars | sparkle | mud | thought |
 * steam:X | birds:X | question:X | mudface:X | tears:X | paw:X,Y
 * (X/Y are stage px). Motion is time-based: f30 = tSec*30 reproduces the
 * v3 30fps speeds at any render fps; `local` is seconds into the shot.
 */
export const Fx: React.FC<{fx: string[]; tSec: number; local: number}> = ({fx, tSec, local}) => {
  const frame = tSec * 30;
  return (
    <>
      {fx.map((f, i) => {
        if (f === 'dust')
          return (
            <div key={i}>
              {[0, 1, 2, 3, 4].map((j) => (
                <div
                  key={j}
                  style={{
                    position: 'absolute',
                    left: 420 + j * 110 + Math.sin(frame / 6 + j) * 14,
                    top: 612 - Math.abs(Math.sin(frame / 9 + j * 2)) * 26,
                    width: 90 + j * 16,
                    height: 52,
                    borderRadius: '50%',
                    background: 'radial-gradient(ellipse, rgba(232,213,176,0.8), rgba(232,213,176,0) 70%)',
                  }}
                />
              ))}
            </div>
          );
        if (f === 'speed')
          return (
            <div key={i}>
              {[0, 1, 2, 3, 4, 5].map((j) => (
                <div
                  key={j}
                  style={{
                    position: 'absolute',
                    // v6: faint thin lines only — thick white wedges
                    // read as streak/smear artifacts (Gemini v5)
                    left: ((frame * 22 + j * 260) % 1500) - 160,
                    top: 150 + j * 78,
                    width: 120,
                    height: 5,
                    borderRadius: 3,
                    background: 'linear-gradient(to right, rgba(255,255,255,0), rgba(255,255,255,0.35))',
                  }}
                />
              ))}
            </div>
          );
        if (f === 'stars')
          return (
            <div key={i}>
              {[0, 1, 2, 3, 4, 5].map((j) => {
                const ang = frame / 9 + (j * Math.PI) / 3;
                return (
                  <div
                    key={j}
                    style={{
                      position: 'absolute',
                      left: 850 + Math.cos(ang) * 130,
                      top: 300 + Math.sin(ang) * 80,
                      fontSize: 44,
                      color: '#ffd23e',
                      textShadow: '2px 2px 0 #b35c00',
                      transform: `rotate(${frame * 4 + j * 40}deg)`,
                    }}
                  >
                    ★
                  </div>
                );
              })}
            </div>
          );
        if (f === 'sparkle')
          return (
            <div key={i}>
              {[0, 1, 2, 3, 4, 5, 6].map((j) => (
                <div
                  key={j}
                  style={{
                    position: 'absolute',
                    left: 180 + j * 150,
                    top: 120 + ((j * 67) % 260) + Math.sin(frame / 8 + j) * 10,
                    fontSize: 30 + ((Math.floor(frame) + j * 7) % 3) * 8,
                    color: '#ffe66d',
                    textShadow: '1px 1px 0 #b35c00',
                    opacity: 0.65 + 0.35 * Math.sin(frame / 5 + j),
                  }}
                >
                  ✦
                </div>
              ))}
            </div>
          );
        if (f.startsWith('steam:')) {
          const x = parseFloat(f.split(':')[1]);
          return (
            <div key={i}>
              {[0, 1].map((j) => (
                <div
                  key={j}
                  style={{
                    position: 'absolute',
                    left: x - 70 + j * 95,
                    top: 150 - ((frame * 2 + j * 30) % 60),
                    width: 64,
                    height: 64,
                    borderRadius: '50%',
                    background: 'radial-gradient(circle, rgba(255,255,255,0.9), rgba(255,255,255,0) 70%)',
                    opacity: 0.9 - ((frame * 2 + j * 30) % 60) / 80,
                  }}
                />
              ))}
              <div style={{position: 'absolute', left: x - 26, top: 196, fontSize: 44, color: '#e33', fontWeight: 900}}>
                💢
              </div>
            </div>
          );
        }
        if (f.startsWith('birds:')) {
          const x = parseFloat(f.split(':')[1]);
          return (
            <div key={i}>
              {[0, 1, 2].map((j) => {
                const ang = frame / 13 + j * 2.1;
                return (
                  <div
                    key={j}
                    style={{
                      position: 'absolute',
                      left: x + Math.cos(ang) * 105 - 24,
                      top: 168 + Math.sin(ang) * 30,
                      fontSize: 40,
                    }}
                  >
                    🐦
                  </div>
                );
              })}
              <div
                style={{
                  position: 'absolute',
                  left: x + 118,
                  top: 150,
                  fontSize: 52,
                  color: '#ffb703',
                  fontWeight: 900,
                  textShadow: '2px 2px 0 #7a3b00',
                }}
              >
                ?
              </div>
            </div>
          );
        }
        if (f.startsWith('question:')) {
          const x = parseFloat(f.split(':')[1]);
          return (
            <div
              key={i}
              style={{
                position: 'absolute',
                left: x + 70,
                top: 170 + Math.sin(frame / 7) * 8,
                fontSize: 64,
                color: '#ffb703',
                fontWeight: 900,
                textShadow: '3px 3px 0 #7a3b00',
              }}
            >
              ?
            </div>
          );
        }
        if (f === 'mud')
          return (
            <div key={i}>
              {[0, 1, 2, 3, 4, 5, 6, 7].map((j) => {
                const p = Math.min(1, local / (26 / 30));
                return (
                  <div
                    key={j}
                    style={{
                      position: 'absolute',
                      left: 700 + Math.cos(j * 0.9) * p * 260,
                      top: 640 - Math.sin(p * Math.PI) * (90 + j * 16),
                      width: 26 + j * 4,
                      height: 20 + j * 3,
                      borderRadius: '50%',
                      background: '#6b4a2a',
                      opacity: 1 - p * 0.35,
                    }}
                  />
                );
              })}
              <div
                style={{
                  position: 'absolute',
                  left: 560,
                  top: 628,
                  width: 340,
                  height: 44,
                  borderRadius: '50%',
                  background: 'rgba(107,74,42,0.85)',
                  filter: 'blur(3px)',
                }}
              />
            </div>
          );
        if (f.startsWith('mudface:')) {
          const x = parseFloat(f.split(':')[1]);
          return (
            <div key={i}>
              {[0, 1, 2].map((j) => (
                <div
                  key={j}
                  style={{
                    position: 'absolute',
                    left: x - 46 + j * 38,
                    top: 238 + j * 26,
                    width: 44,
                    height: 30,
                    borderRadius: '50%',
                    background: 'rgba(107,74,42,0.9)',
                  }}
                />
              ))}
            </div>
          );
        }
        if (f.startsWith('tears:')) {
          const x = parseFloat(f.split(':')[1]);
          return (
            <div key={i}>
              {[0, 1].map((j) => (
                <div
                  key={j}
                  style={{
                    position: 'absolute',
                    left: x - 58 + j * 100,
                    top: 300 + ((frame * 4 + j * 40) % 90),
                    fontSize: 34,
                  }}
                >
                  💧
                </div>
              ))}
            </div>
          );
        }
        if (f.startsWith('flower:')) {
          // FlowerBurst (Ep4): petals + sparkles bursting from (x,y) —
          // Puchu's mouth fuljhuri. Deterministic particles, loop ~1.4s.
          const [fx0, fy0, fs] = f.split(':')[1].split(',').map(Number);
          const sc = fs || 1;
          return (
            <div key={i}>
              {Array.from({length: 26}, (_, j) => {
                const cyc = ((local * 0.72 + (j % 7) / 7) % 1);
                const ang = (j * 2.399) % (Math.PI * 2);
                const dist = (46 + (j % 5) * 40) * cyc * sc;
                const px = fx0 + Math.cos(ang) * dist;
                const py = fy0 + Math.sin(ang) * dist * 0.72 - cyc * 46 * sc + cyc * cyc * 90 * sc;
                const petal = j % 3 !== 2;
                return (
                  <div key={j} style={{position: 'absolute', left: px, top: py,
                    fontSize: (petal ? 44 + (j % 4) * 12 : 36) * sc,
                    opacity: 1 - cyc * 0.85,
                    transform: `rotate(${frame * 3 + j * 47}deg)`}}>
                    {petal ? ['🌸', '🌼', '🌺'][j % 3] : '✦'}
                  </div>
                );
              })}
            </div>
          );
        }
        if (f.startsWith('paw:')) {
          const [x, y] = f.split(':')[1].split(',').map(Number);
          return (
            <div
              key={i}
              style={{position: 'absolute', left: x, top: y, fontSize: 30, opacity: 0.55, transform: 'rotate(-18deg)'}}
            >
              🐾
            </div>
          );
        }
        if (f === 'thought')
          return (
            <div
              key={i}
              style={{
                position: 'absolute',
                left: 800,
                top: 170,
                width: 230,
                height: 170,
                borderRadius: '50%',
                background: 'rgba(255,255,255,0.92)',
                border: '4px solid #d9c8a9',
              }}
            />
          );
        return null;
      })}
    </>
  );
};
