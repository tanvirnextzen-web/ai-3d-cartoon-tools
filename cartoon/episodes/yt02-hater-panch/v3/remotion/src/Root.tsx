import React from 'react';
import {Composition} from 'remotion';
import {Yt02V3} from './Yt02V3';
import shotData from '../../shot-list.json';
export const Root: React.FC = () => (
  <Composition id="Yt02V3" component={Yt02V3}
    durationInFrames={Math.ceil((shotData as any).totalDur * 30)} fps={30} width={1280} height={720} />
);
