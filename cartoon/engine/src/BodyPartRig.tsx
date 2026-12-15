import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {BODY_RIGS} from './bodyParts';
import {bodyPoseForAnim, type BodyPose} from './pure';

// Full body-part FK rig: locked front art split into masked layers
// (tools/make-body-parts.py -> assets-library/parts/<char>/<part>.png,
// full-canvas so stacking is trivial). Each part is a nested div rotated
// about its joint pivot; children inherit ancestor rotation = true FK
// (shoulder carries elbow carries wrist). Neutral pose (all angles 0)
// reproduces the locked sprite (verified MAE < 0.5 arif; puchu diff is
// the baked ground shadow, which the engine draws itself).
// Limits: no occluded art exists behind limbs, so bends >~50deg can tear
// gaps at joints; front pose only (side/back still use sprite swaps).

export const hasBodyRig = (char: string) => char in BODY_RIGS;

const Part: React.FC<{
  char: string; name: string; pose: BodyPose; mouthless?: boolean;
}> = ({char, name, pose, mouthless}) => {
  const rig = BODY_RIGS[char];
  const part = rig.parts[name];
  const children = Object.keys(rig.parts).filter((n) => rig.parts[n].parent === name);
  const dir = mouthless ? `parts/${char}-mouthless` : `parts/${char}`;
  return (
    <div style={{
      position: 'absolute', left: 0, top: 0, width: '100%', height: '100%',
      transform: `rotate(${pose[name] ?? 0}deg)`,
      transformOrigin: `${part.pivot[0] * 100}% ${part.pivot[1] * 100}%`,
      zIndex: part.z,
    }}>
      <Img src={staticFile(`${dir}/${name}.png`)}
        style={{position: 'absolute', left: 0, top: 0, width: '100%', height: '100%',
          objectFit: 'contain'}} />
      {children.map((c) => (
        <Part key={c} char={char} name={c} pose={pose} mouthless={mouthless} />
      ))}
    </div>
  );
};

/** Renders inside the actor box (w x h, feet-centre origin handled by caller). */
export const BodyPartRig: React.FC<{
  char: string; pose: BodyPose; mouthless?: boolean;
}> = ({char, pose, mouthless}) => {
  const rig = BODY_RIGS[char];
  if (!rig) return null;
  const roots = Object.keys(rig.parts).filter((n) => rig.parts[n].parent === null);
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: '100%', height: '100%'}}>
      {roots.map((r) => (
        <Part key={r} char={char} name={r} pose={pose} mouthless={mouthless} />
      ))}
    </div>
  );
};

/** Prototype composition: wave -> walk-swing -> talk, Arif + Puchu. */
export const BodyRigTest: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  const anim = t < 1.6 ? 'wave' : t < 3.2 ? 'walk' : 'talk';
  const pose = bodyPoseForAnim(anim, t, anim === 'talk' ? 0.7 : 0);
  const label = anim === 'wave' ? 'WAVE: shoulder+elbow+wrist+head'
    : anim === 'walk' ? 'WALK SWING: hip+knee+ankle, opposite arms'
    : 'TALK: head tilt + hand gesture / ear+tail';
  const actor = (char: string, left: number, h: number) => (
    <div style={{position: 'absolute', left, bottom: 70, width: h * (BODY_RIGS[char].size[0] / BODY_RIGS[char].size[1]), height: h}}>
      <BodyPartRig char={char} pose={pose} />
    </div>
  );
  return (
    <AbsoluteFill style={{background: 'linear-gradient(#bfe3f2 0 78%, #9ccc65 78% 100%)',
      fontFamily: 'sans-serif'}}>
      <div style={{position: 'absolute', top: 28, width: '100%', textAlign: 'center',
        fontSize: 34, fontWeight: 700, color: '#263238'}}>{label}</div>
      {actor('arif', 300, 540)}
      {actor('puchu', 760, 430)}
    </AbsoluteFill>
  );
};
