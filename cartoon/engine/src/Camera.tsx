import React from 'react';
import {Easing, interpolate} from 'remotion';
import {clampCameraCy} from './pure';
import type {CameraPreset, CameraSpec} from './types';

export interface ResolvedCamera {
  zoom: number;
  cx: number;
  cy: number;
  shakeX: number;
  shakeY: number;
}

const PRESETS: Record<CameraPreset, Required<Pick<CameraSpec, 'zoomFrom' | 'zoomTo'>> & {shakeAmp: number}> = {
  wide: {zoomFrom: 0.98, zoomTo: 1.0, shakeAmp: 0}, // v14 hard-cut staging
  medium: {zoomFrom: 1.42, zoomTo: 1.48, shakeAmp: 0},
  closeup: {zoomFrom: 1.78, zoomTo: 1.86, shakeAmp: 0}, // v14 speaker closeup, cut must READ
  pan: {zoomFrom: 1.35, zoomTo: 1.35, shakeAmp: 0},
  shake: {zoomFrom: 1.5, zoomTo: 1.56, shakeAmp: 7},
};

/**
 * Resolve a shot's camera spec at shot-local time `local` (seconds).
 * Legacy specs ({zoomFrom, zoomTo, cx, cy}, as in yt02 v3) work unchanged;
 * presets fill in any field the shot does not specify. Zoom is a camera
 * move (stage scale), never a character scale.
 */
export function resolveCamera(
  spec: CameraSpec | undefined,
  local: number,
  dur: number,
  width: number,
  height: number,
  extraShakeAmp = 0,
): ResolvedCamera {
  const s = spec ?? {};
  const preset = s.preset ? PRESETS[s.preset] : undefined;
  const p = dur > 0 ? Math.min(1, Math.max(0, local / dur)) : 0;
  const ease = Easing.inOut(Easing.quad);

  const zoom = interpolate(
    p,
    [0, 1],
    [s.zoomFrom ?? preset?.zoomFrom ?? 1, s.zoomTo ?? preset?.zoomTo ?? 1],
    {easing: ease},
  );

  let cx = s.cx ?? width / 2;
  let cy = s.cy ?? height / 2;
  if (s.preset === 'pan' || s.panFromX !== undefined || s.panToX !== undefined) {
    cx = interpolate(p, [0, 1], [s.panFromX ?? cx - 160, s.panToX ?? cx + 160], {easing: ease});
  }
  if (s.panFromY !== undefined || s.panToY !== undefined) {
    cy = interpolate(p, [0, 1], [s.panFromY ?? cy, s.panToY ?? cy], {easing: ease});
  }

  // Decaying impact shake: strongest on the cut, gone in ~1.2s.
  const amp = Math.max(s.shakeAmp ?? preset?.shakeAmp ?? 0, extraShakeAmp);
  const decay = Math.max(0, 1 - local / 1.2);
  const shakeX = amp ? Math.sin(local * 66) * amp * decay : 0;
  const shakeY = amp ? Math.cos(local * 83) * amp * 0.6 * decay : 0;

  // Safe margin: camera centre stays inside 10%-90% stage width.
  cx = Math.min(width * 0.9, Math.max(width * 0.1, cx));
  cy = clampCameraCy(cy, height); // headroom: jump heads stay in frame
  return {zoom, cx, cy, shakeX, shakeY};
}

/** CSS transform placing stage-space (width x height) under the camera. */
export function cameraTransform(cam: ResolvedCamera, width: number, height: number): string {
  const tx = width / 2 - cam.cx * cam.zoom + cam.shakeX;
  const ty = height / 2 - cam.cy * cam.zoom + cam.shakeY;
  return `translate(${tx}px, ${ty}px) scale(${cam.zoom})`;
}

/** Convenience wrapper: renders children inside the camera transform. */
export const Camera: React.FC<{
  cam: ResolvedCamera;
  width: number;
  height: number;
  children: React.ReactNode;
}> = ({cam, width, height, children}) => (
  <div
    style={{
      position: 'absolute',
      inset: 0,
      transform: cameraTransform(cam, width, height),
      transformOrigin: '0 0',
    }}
  >
    {children}
  </div>
);

export const CameraRig = Camera; // Gemini CameraRig naming, validated alias
