import React from 'react';
import {Img, staticFile} from 'remotion';
import {Camera, type ResolvedCamera} from './Camera';

/**
 * 3-layer depth stage: background -> midground (props, fx, actors) ->
 * foreground (props in front of actors, e.g. cha-dokan counter, bench).
 *
 * Parallax: the background counter-pans against the camera centre so it
 * drifts less than the actors; the foreground drifts slightly more. The
 * background image is oversized (~10% bleed each side) so zoom + parallax
 * never exposes an edge at the zooms used in shot-lists (<= ~1.7).
 */
export const ParallaxLayer: React.FC<{depth:number;cam:ResolvedCamera;width:number;height:number;children:React.ReactNode}> = ({depth,cam,width,height,children}) => (
  <div style={{position:'absolute',inset:0,transform:`translate(${(cam.cx-width/2)*depth}px, ${(cam.cy-height/2)*depth*0.5}px)`}}>{children}</div>
);
export const Stage: React.FC<{
  bg: string;
  cam: ResolvedCamera;
  width: number;
  height: number;
  mid: React.ReactNode;
  fg?: React.ReactNode;
}> = ({bg, cam, width, height, mid, fg}) => {
  // Background moves at ~72% of camera travel, foreground at ~106%.
  const bgParX = (cam.cx - width / 2) * 0.38; // v14 visible parallax on cuts
  const bgParY = (cam.cy - height / 2) * 0.2;
  const fgParX = -(cam.cx - width / 2) * 0.16; // FG drifts most
  const bleedX = width * 0.09; // v15 closeup 1.86 edge-safe
  const bleedY = height * 0.055;
  return (
    <Camera cam={cam} width={width} height={height}>
      {/* layer 1: background */}
      <Img
        src={staticFile(`backgrounds/${bg}.png`)}
        style={{
          position: 'absolute',
          left: -bleedX + bgParX - (cam.zoom - 1) * 30,
          top: -bleedY + bgParY,
          width: width + bleedX * 2,
          height: height + bleedY * 2,
          objectFit: 'cover',
        }}
      />
      {/* layer 2: midground — props, fx, actors (supplied by Episode) */}
      {mid}
      {/* layer 3: foreground props, in front of actors */}
      {fg ? (
        <div style={{position: 'absolute', inset: 0, transform: `translate(${fgParX}px, ${-(cam.cy - height / 2) * 0.08}px)`}}>
          {fg}
        </div>
      ) : null}
    </Camera>
  );
};
