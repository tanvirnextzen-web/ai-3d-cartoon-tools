import React from 'react';
import {Img, OffthreadVideo, Sequence, staticFile, useVideoConfig} from 'remotion';
import {formatFramePattern, pngSequenceFrame} from './pure';
import type {SynfigLayerSpec} from './types';

/**
 * Synfig transparent layer: PNG sequence (frame-exact, true alpha) or
 * transparent video clip, placed in stage coordinates. Episode renders
 * this INSIDE the camera transform, under fg props / FX / hook /
 * subtitles, so a Synfig character moves with the camera while the
 * Remotion overlays stay on top.
 *
 * Sequence timing is shot-local (`local` seconds) + spec.startFrom, so
 * the acting compiler's listener-reaction split can continue the
 * sequence clock across the cut instead of restarting it.
 */
export const SynfigLayer: React.FC<{
  spec: SynfigLayerSpec;
  /** seconds into the shot */
  local: number;
  /** shot start (seconds into episode) — Sequence anchor for videoClip */
  shotStart: number;
  shotDur: number;
  width: number;
  height: number;
}> = ({spec, local, shotStart, shotDur, width, height}) => {
  const {fps} = useVideoConfig();
  const full = spec.mode === 'full-frame';
  const w = full ? width : spec.w ?? width;
  const h = full ? height : spec.h ?? height;
  const cx = full ? width / 2 : spec.x ?? width / 2;
  const cy = full ? height / 2 : spec.y ?? height / 2;
  const box: React.CSSProperties = {
    position: 'absolute',
    left: cx - w / 2,
    top: cy - h / 2,
    width: w,
    height: h,
    objectFit: 'contain',
    opacity: spec.opacity ?? 1,
    transform: spec.flip ? 'scaleX(-1)' : undefined,
    pointerEvents: 'none',
  };
  if (spec.sequence) {
    const frame = pngSequenceFrame(local, spec.sequence, fps,
                                   spec.startFrom ?? 0);
    return (
      <Img
        src={staticFile(formatFramePattern(spec.sequence.pattern, frame))}
        style={box}
      />
    );
  }
  if (spec.videoClip) {
    // OffthreadVideo needs a Sequence so its clock anchors to shot start;
    // startFrom then offsets into the clip (reaction-split continuation).
    return (
      <Sequence
        from={Math.round(shotStart * fps)}
        durationInFrames={Math.max(1, Math.round(shotDur * fps))}
      >
        <OffthreadVideo
          src={staticFile(spec.videoClip.src)}
          startFrom={Math.round((spec.startFrom ?? 0) * fps)}
          volume={spec.videoClip.volume ?? 0}
          style={box}
        />
      </Sequence>
    );
  }
  return null;
};
