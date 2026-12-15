import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, Sequence, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Camera, resolveCamera} from './Camera';
import {CharacterRig} from './CharacterRig';
import {Fx} from './Fx';
import {Stage} from './Stage';
import {animatedHandAnchorPos, dialogueAmp, isSubtitleVisible, propGripTopLeft, subtitleProgress} from './pure';
import {Subtitle} from './Subtitle';
import {SynfigLayer} from './SynfigLayer';
import type {Actor, EpisodeProps, Prop} from './types';

export {dialogueAmp};

const PropView: React.FC<{pr: Prop; tSec: number; fg?: boolean; actors?: Actor[]; local?: number; dur?: number; amp?: number; stageWidth?: number}> =
  ({pr, tSec, fg, actors, local = 0, dur = 0, amp = 0, stageWidth = 1280}) => {
  // Animated hand-anchor (iteration 2): same resolveActorPose as the rig,
  // so the prop tracks walk/jump/hop with zero lag (was static actor x/y).
  const bound = pr.handAnchor && actors?.[pr.handAnchor.actorIndex]
    ? animatedHandAnchorPos(actors[pr.handAnchor.actorIndex], pr.handAnchor, local, dur, tSec, amp, stageWidth) : null;
  const cx = bound ? bound.x : pr.x;
  const cy = bound ? bound.y : pr.y;
  // Bat grip tune: pin the prop's grip point (bat handle) on the hand and
  // rotate about it, instead of centring the whole image on the fist.
  const grip = bound ? propGripTopLeft(cx, cy, pr.h, pr.img, pr.gripX, pr.gripY, pr.aspect) : null;
  return (
    <Img
      src={staticFile(pr.img)}
      style={{
        position: 'absolute',
        left: grip ? grip.left : cx - pr.h * (fg ? 0.45 : 0.4),
        top: (grip ? grip.top : cy - pr.h / 2) + (pr.anim === 'float' && !bound ? Math.sin(tSec * 30 / 8) * 8 : 0),
        height: pr.h,
        width: grip ? grip.width : undefined,
        objectFit: 'contain',
        zIndex: bound ? 5 : undefined,
        transform: bound ? `rotate(${bound.rot}deg)` : undefined,
        transformOrigin: grip ? `${grip.originX}% ${grip.originY}%` : '50% 50%',
      }}
    />
  );
};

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
  // Listener-reaction split: line continues across the cut (acting.py).
  const dlgLocal = local + (dlg?.startOffset ?? 0);
  const synfig = shot.synfig ? (
    <SynfigLayer spec={shot.synfig} local={local} shotStart={shot.start}
      shotDur={shot.dur} width={width} height={height} />
  ) : null;
  const replaceActors = shot.synfig?.mode === 'replace-actors';

  const mid = replaceActors ? (
    <>
      {synfig}
      <Fx fx={shot.fx} tSec={t} local={local} />
    </>
  ) : (
    <>
      {shot.props
        .filter((pr) => pr.layer !== 'fg')
        .map((pr, i) => (
          <PropView key={'m' + i} pr={pr} tSec={t} actors={shot.actors} local={local} dur={shot.dur} amp={amp} stageWidth={width} />
        ))}
      <Fx fx={shot.fx.filter((f) => f !== 'thought' && !f.startsWith('flower:'))} tSec={t} local={local} />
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
          stageWidth={width}
        />
      ))}
      {shot.synfig?.mode !== 'full-frame' && synfig}
      <Fx fx={shot.fx.filter((f) => f.startsWith('flower:'))} tSec={t} local={local} />
    </>
  );
  const fg = (
    <>
      {shot.props
        .filter((pr) => pr.layer === 'fg')
        .map((pr, i) => (
          <PropView key={'f' + i} pr={pr} tSec={t} fg actors={shot.actors} local={local} dur={shot.dur} amp={amp} stageWidth={width} />
        ))}
    </>
  );

  return (
    <AbsoluteFill style={{background: '#87bfe8', fontFamily: 'NotoSansBengali', overflow: 'hidden'}}>
      <style>
        {`@font-face{font-family:'NotoSansBengali';src:url(${staticFile('NotoSansBengali-Bold.ttf')});font-weight:700;}`}
      </style>
      {shot.videoClip ? (
        <>
          <Sequence from={Math.round(shot.start * fps)} durationInFrames={Math.round(shot.dur * fps)}>
            {shot.videoClip.applyCamera ? (
              <Camera cam={cam} width={width} height={height}>
                <OffthreadVideo
                  src={staticFile(shot.videoClip.src)}
                  startFrom={Math.round((shot.videoClip.startFrom ?? 0) * fps)}
                  volume={shot.videoClip.volume ?? 0}
                  style={{width, height, objectFit: 'cover'}}
                />
              </Camera>
            ) : (
              <OffthreadVideo
                src={staticFile(shot.videoClip.src)}
                startFrom={Math.round((shot.videoClip.startFrom ?? 0) * fps)}
                volume={shot.videoClip.volume ?? 0}
                style={{width, height, objectFit: 'cover'}}
              />
            )}
          </Sequence>
          {/* FX over the clip; hook/subtitles below render over both. */}
          <Fx fx={shot.fx} tSec={t} local={local} />
        </>
      ) : shot.synfig?.mode === 'full-frame' ? (
        <Camera cam={cam} width={width} height={height}>
          {synfig}
          <Fx fx={shot.fx} tSec={t} local={local} />
        </Camera>
      ) : (
        <Stage bg={shot.bg} cam={cam} width={width} height={height} mid={mid} fg={fg} />
      )}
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
      {dlg && isSubtitleVisible(dlgLocal, dlg.dur) && (
        <Subtitle
          text={dlg.text}
          progress={subtitleProgress(dlgLocal, dlg.dur)}
          width={width}
          height={height}
        />
      )}
    </AbsoluteFill>
  );
};
