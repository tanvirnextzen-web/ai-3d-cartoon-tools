import React from 'react';
import {Composition} from 'remotion';
import {Cartoon,Thumbnail} from './Cartoon';
import timeline from './timeline.json';
export const Root:React.FC=()=>(
 <>
  <Composition id="CartoonTV" component={Cartoon} durationInFrames={timeline.totalFrames} fps={timeline.fps} width={1280} height={720}/>
  <Composition id="Thumbnail" component={Thumbnail} durationInFrames={1} fps={30} width={1280} height={720}/>
 </>
);
