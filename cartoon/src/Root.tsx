import React from 'react';
import {Composition} from 'remotion';
import {Cartoon} from './Cartoon';
import timeline from './timeline.json';

export const Root: React.FC = () => (
  <Composition
    id="Cartoon"
    component={Cartoon}
    durationInFrames={timeline.totalFrames}
    fps={timeline.fps}
    width={720}
    height={1280}
  />
);
