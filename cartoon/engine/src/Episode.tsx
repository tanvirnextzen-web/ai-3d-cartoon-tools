import React from 'react';
import {AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {resolveCamera} from './Camera';
import {CharacterRig} from './CharacterRig';
import {Fx} from './Fx';
import {Stage} from './Stage';
import {Subtitle} from './Subtitle';
import type {Dialogue, EnvelopeData, EpisodeProps, Prop} from './types';

/**
 * Dialogue envelope amplitude at shot-local time `local` (seconds).
 * Envelopes are RMS arrays sampled at envelopes.fps (yt02: 30fps);
 * indexing by time — floor(t * envFps) — makes them render-fps
 * independent, so 24fps rendering needs no resampled data. Multiple
 * dialogue files are sequenced back-to-back using each array's length
 * as its duration (the v3 monolith only ever read files[0]).
 */
export function dialogueAmp(env: EnvelopeData, dlg: Dialogue, local: number): number {
  const envFps = env.fps || 30;
  let t = local;
  for (const file of dlg.files) {
    const arr = env.envelopes[file] || [];
    const dur = arr.length / envFps;
    if (t < dur) return arr[Math.min(arr.length - 1, Math.floor(t * envFps))] || 0;
    t -= dur;
  }
  return 0;
}

const PropView: React.FC<{pr: Prop; tSec: number; fg?: boolean}> = ({pr, tSec, fg}) => (
  <Img
    src={staticFile(pr.img)}
    style={{
      position: 'absolute',
      left: pr.x - pr.h * (fg ? 0.45 : 0.4),
      top: pr.y - pr.h + (pr.anim === 'float' ? Math.sin(tSec * 30 / 8) * 8 : 0),
      height: pr.h,
      objectFit: 'contain',
    }}
  />
);

/**
 * Generic episode composition: renders any shot-list. All episode data
 * arrives via props (shotData + envelopes), so a new episode needs no
 * React code — just episodes/<name>/shot-list.json + envelopes.json.
 */
export const Episode: React.FC<EpisodeProps> = ({shotData, envelopes}) => {
  const frame = useCurrentFrame();
  const {fps, width, height} = useVideoConfig();
  const t = frame / fps;
  const shots = shotData.shots;
  const shot = shots.find((s) => t >= s.start && t < s.start + s.dur) || shots[shots.length - 1];
  const local = Math.max(0, t - shot.start);
  // Legacy impact shake on mud/stars shots, plus any camera-preset shake.
  const impactShake = shot.fx.includes('mud') || shot.fx.includes('stars') ? 5 : 0;
  const cam = resolveCamera(shot.camera, local, shot.dur, width, height, impactShake);
  const dlg = shot.dialogue;
  const amp = dlg ? dialogueAmp(envelopes, dlg, local) : 0;

  const mid = (
    <>
      {shot.props
        .filter((pr) => pr.layer !== 'fg')
        .map((pr, i) => (
          <PropView key={'m' + i} pr={pr} tSec={t} />
        ))}
      <Fx fx={shot.fx.filter((f) => f !== 'thought')} tSec={t} local={local} />
      {shot.fx.includes('thought') && <Fx fx={['thought']} tSec={t} local={local} />}
      {shot.actors.map((a, i) => (
        <CharacterRig
          key={i}
          a={a}
          local={local}
          dur={shot.dur}
          tSec={t}
          amp={amp}
          seed={i + shot.start}
        />
      ))}
    </>
  );
  const fg = (
    <>
      {shot.props
        .filter((pr) => pr.layer === 'fg')
        .map((pr, i) => (
          <PropView key={'f' + i} pr={pr} tSec={t} fg />
        ))}
    </>
  );

  return (
    <AbsoluteFill style={{background: '#87bfe8', fontFamily: 'NotoSansBengali', overflow: 'hidden'}}>
      <style>
        {`@font-face{font-family:'NotoSansBengali';src:url(${staticFile('NotoSansBengali-Bold.ttf')});font-weight:700;}`}
      </style>
      <Stage bg={shot.bg} cam={cam} width={width} height={height} mid={mid} fg={fg} />
      {shot.hook && (
        <div
          style={{
            position: 'absolute',
            top: 26,
            left: 0,
            right: 0,
            textAlign: 'center',
            fontSize: shot.hook.length > 14 ? 54 : 64,
            fontWeight: 900,
            color: '#ffd23e',
            WebkitTextStroke: '2px #5d3200',
            textShadow: '3px 4px 0 #5d3200, 0 6px 14px rgba(0,0,0,0.4)',
            transform: `scale(${interpolate(Math.min(1, local * 3), [0, 0.6, 1], [0.6, 1.12, 1])})`,
          }}
        >
          {shot.hook}
        </div>
      )}
      {dlg && local < dlg.dur + 0.2 && (
        <Subtitle
          text={dlg.text}
          progress={dlg.dur > 0 ? Math.min(1, local / dlg.dur) : 1}
          width={width}
          height={height}
        />
      )}
    </AbsoluteFill>
  );
};
