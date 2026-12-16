import React from 'react';
import {Composition} from 'remotion';
import {Sample} from './Sample';
import {Sample2} from './Sample2';
import {Part2} from './Part2';

// Narration is 20.61s; add ~2.4s end card => 23s at 30fps
export const FPS = 30;
export const DURATION_FRAMES = 23 * FPS;

export const Root: React.FC = () => {
  return (
    <>
      <Composition
        id="Sample"
        component={Sample}
        durationInFrames={DURATION_FRAMES}
        fps={FPS}
        width={720}
        height={1280}
      />
      <Composition
        id="Sample2"
        component={Sample2}
        durationInFrames={DURATION_FRAMES}
        fps={FPS}
        width={720}
        height={1280}
      />
    <Composition id="Part2" component={Part2} durationInFrames={1585} fps={30} width={720} height={1280}/></>
  );
};
