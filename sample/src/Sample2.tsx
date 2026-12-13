import React from 'react';
import {
  AbsoluteFill,
  Img,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {EndCard, Scene, Subtitles, Title} from './Sample';

// Karim character cutout composited into the 3D night-station scene:
// slow push-in, breathing sway, ground shadow, fog blend at the feet.
const Character: React.FC = () => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const t = frame / durationInFrames;
  const scale = interpolate(t, [0, 1], [1.0, 1.09]);
  const sway = Math.sin(frame / 46) * 5;
  const breathe = Math.sin(frame / 30) * 3;
  const fadeIn = interpolate(frame, [0, 24], [0, 1], {
    extrapolateRight: 'clamp',
  });
  return (
    <AbsoluteFill style={{opacity: fadeIn}}>
      {/* ground shadow */}
      <div
        style={{
          position: 'absolute',
          right: 6,
          bottom: 118,
          width: 430,
          height: 64,
          borderRadius: '50%',
          background:
            'radial-gradient(ellipse at center, rgba(0,0,0,0.72) 0%, rgba(0,0,0,0) 70%)',
          transform: `translateX(${sway * 0.4}px)`,
        }}
      />
      <Img
        src={staticFile('karim.png')}
        style={{
          position: 'absolute',
          right: -34,
          bottom: 96 + breathe,
          height: 1010,
          transform: `translateX(${sway}px) scale(${scale})`,
          transformOrigin: 'bottom center',
          filter:
            'drop-shadow(-14px 0 26px rgba(120,160,255,0.28)) brightness(0.96) contrast(1.04)',
        }}
      />
      {/* fog blend over feet */}
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          bottom: 0,
          height: 300,
          background:
            'linear-gradient(to top, rgba(7,13,31,0.92) 0%, rgba(7,13,31,0.45) 45%, rgba(7,13,31,0) 100%)',
        }}
      />
    </AbsoluteFill>
  );
};

export const Sample2: React.FC = () => {
  return (
    <AbsoluteFill style={{backgroundColor: '#070d1f'}}>
      <Scene showFigure={false} />
      <Character />
      <AbsoluteFill
        style={{
          background:
            'radial-gradient(ellipse at center, transparent 52%, rgba(0,0,0,0.55) 100%)',
        }}
      />
      <Title title="তালাবদ্ধ ঘর" />
      <Subtitles />
      <EndCard />
    </AbsoluteFill>
  );
};
