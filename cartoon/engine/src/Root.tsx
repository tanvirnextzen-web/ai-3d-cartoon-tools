import React from 'react';
import {Composition} from 'remotion';
import {Episode} from './Episode';
import {BodyRigTest} from './BodyPartRig';
import {SvgRigTest} from './SvgActor';
import {MeshRigTest} from './MeshActor';
import type {EpisodeProps} from './types';
// Default episode so `remotion studio`/preview works out of the box;
// render.mjs overrides both via inputProps for any episodes/<name>/.
import yt02ShotData from '../episodes/yt02/shot-list.json';
import yt02Envelopes from '../episodes/yt02/envelopes.json';

export const DEFAULT_FPS = 24;

export const Root: React.FC = () => (
  <>
  <Composition id="MeshRigTest" component={MeshRigTest} durationInFrames={192} fps={24} width={1280} height={720} />
  <Composition id="SvgRigTest" component={SvgRigTest} durationInFrames={240} fps={24} width={1280} height={720} />
  <Composition id="BodyRigTest" component={BodyRigTest} durationInFrames={115} fps={24} width={1280} height={720} />
  <Composition
    id="Episode"
    component={Episode}
    defaultProps={
      {
        shotData: yt02ShotData,
        envelopes: yt02Envelopes,
      } as unknown as EpisodeProps
    }
    // Duration/fps/size all derive from the shot-list props, so swapping
    // episodes never requires touching this file. fps defaults to 24.
    calculateMetadata={({props}) => {
      const sd = (props as EpisodeProps).shotData;
      const fps = sd.fps ?? DEFAULT_FPS;
      return {
        durationInFrames: Math.max(1, Math.ceil(sd.totalDur * fps)),
        fps,
        width: sd.width ?? 1280,
        height: sd.height ?? 720,
      };
    }}
  />
  </>
);
