// Shared shot-list schema types for the cartoon engine.
// A new episode is just a shot-list.json (+ envelopes.json) in this shape;
// see ../README.md and episodes/yt02/shot-list.json for a full example.

export type CameraPreset = 'wide' | 'medium' | 'closeup' | 'pan' | 'shake';

export interface CameraSpec {
  /** TV framing preset; explicit fields below override preset defaults. */
  preset?: CameraPreset;
  zoomFrom?: number;
  zoomTo?: number;
  /** Stage-space point (px) the camera centres on. Default: stage centre. */
  cx?: number;
  cy?: number;
  /** Pan preset: cx/cy travel from -> to across the shot. */
  panFromX?: number;
  panToX?: number;
  panFromY?: number;
  panToY?: number;
  /** Shake amplitude in px (preset 'shake' defaults to 6, decaying). */
  shakeAmp?: number;
}

/** Rhubarb-style mouth shapes. X = rest/closed. */
export type MouthShape = 'A' | 'B' | 'C' | 'D' | 'E' | 'F' | 'G' | 'H' | 'X';

export interface Actor {
  /** Character sprite basename, resolved as characters/<img>.png. */
  img: string;
  /** Optional expression sprite (full staticFile path); wins over img. */
  expressionImg?: string;
  /** Optional per-emotion expression sprites: {angry: 'characters/arif-angry.png'}. */
  expressionImgs?: Record<string, string>;
  /** Optional phoneme mouth sprites: {A: 'characters/mouths/arif-A.png', ...}. */
  mouthImgs?: Partial<Record<MouthShape, string>>;
  /** Explicit phoneme for this shot (overrides envelope-derived shape). */
  phoneme?: MouthShape;
  x: number; // stage px, feet centre
  y: number; // stage px, ground line
  h: number; // sprite height px
  /** idle|talk|walk:X|run:X|sneak:X|jump:X|hop|shake|kabil|laugh|fall|crouch|wave|fist|facepalm */
  anim?: string;
  flip?: number | boolean;
  emotion?: string;
  speaking?: boolean;
  /** 3-frame walk/run cycle sprites (full staticFile paths); swapped every
   *  3 frames during walk/run/sneak. Falls back to bounce when absent. */
  walkFrames?: string[];
  /** Use mouthless/<pose>.png base (baked mouth erased) + phoneme sprite. */
  mouthless?: boolean;
  /** Pose key into characters/anchors.json, e.g. 'arif-angry'. */
  pose?: string;
  /** Per-pose mouth anchor override (fractions of sprite). */
  mouthAnchor?: {mouthX: number; mouthY: number; scale?: number; rot?: number};
  eyeAnchor?: {eyeX: number[]; eyeY: number};
  /** Pose art already has an open mouth: suppress CSS mouth overlay (double-mouth). */
  noMouthOverlay?: boolean;
  /** Full body-part FK rig (arif/puchu front pose): joint angles by part
   * name; omitted = procedural pose from anim (pure.bodyPoseForAnim). */
  bodyRig?: boolean;
  /** SVG vector rig (arif/puchu/rasel); others fall back to PNG. */
  svg?: boolean;
  bodyPose?: Record<string, number>;
  /** Fixed ground baseline (stage px); defaults to y. Shadow sits here. */
  groundY?: number;
  /** Original acting-beat direction (intent/emotion/body/upper/head/
   *  face/eyes) preserved by tools/compile-acting.py for Synfig/QA
   *  tooling; the renderer itself ignores it. */
  acting?: Record<string, unknown>;
}

export interface Prop {
  img: string; // full staticFile path, e.g. props/prop-kettle.png
  x: number;
  y: number;
  h: number;
  anim?: string; // 'float' bobs gently
  layer?: 'mid' | 'fg'; // fg renders in front of actors (3-layer depth)
  /** Bind prop to an actor's hand anchor instead of floating at x/y. */
  handAnchor?: {actorIndex: number; handX: number; handY: number; offsetX?: number; offsetY?: number; rot?: number};
  /** Grip point (fraction of prop image) pinned to the hand + image aspect
   *  (w/h). Defaults from pure.PROP_GRIPS (bat handle top-right). */
  gripX?: number; gripY?: number; aspect?: number;
}

export interface Dialogue {
  speaker?: string;
  text: string;
  /** Per-line WAV names; envelopes are looked up by these names and
   *  sequenced back-to-back for lip-sync when more than one is given. */
  files: string[];
  dur: number;
  index?: number;
  /** Seconds of this line already spoken in a previous shot (listener
   *  reaction split from the acting compiler). Envelope + karaoke
   *  continue from here instead of restarting. */
  startOffset?: number;
  /** Line continues into the next shot (reaction split). */
  continues?: boolean;
}

export interface VideoClip {
  /** Full staticFile path, e.g. clips/puchu-run.mp4 (AI-animated keyframe). */
  src: string;
  /** Seconds into the clip to start from. Default 0. */
  startFrom?: number;
  /** Play clip audio (default false — episode mix is separate). */
  volume?: number;
  /** Apply the shot camera transform over the clip (acting compiler
   *  sets true). Default false = legacy full-frame behaviour. FX,
   *  hook and subtitles render over the clip either way. */
  applyCamera?: boolean;
}

/** Synfig render composited into the shot: transparent PNG sequence
 *  (preferred — true alpha, frame-exact) or transparent video clip.
 *  Paths are staticFile paths under engine/public/, e.g.
 *  clips/puchu-chase/frame-{frame}.png (see acting/README.md). */
export interface SynfigLayerSpec {
  /** overlay: over actors, under fg props/FX/subtitles, inside camera.
   *  replace-actors: bg + synfig (actors/props mid hidden), fg/FX over.
   *  full-frame: fills the frame inside camera, FX/subtitles over. */
  mode?: 'overlay' | 'replace-actors' | 'full-frame';
  sequence?: {
    /** 'clips/<name>/frame-{frame}.png' or '.../frame-%04d.png'. */
    pattern: string;
    /** Sequence fps; default = render fps. */
    fps?: number;
    /** Number of frames; past the end hold last (or loop). */
    frames?: number;
    /** First file number. Default 1. */
    startFrame?: number;
    loop?: boolean;
  };
  videoClip?: {src: string; volume?: number};
  /** Centre position + size in stage px (overlay/replace-actors).
   *  Default: stage centre at stage size. Ignored by full-frame. */
  x?: number;
  y?: number;
  w?: number;
  h?: number;
  opacity?: number;
  flip?: boolean;
  /** Seconds into the sequence/clip to start (reaction-split offset). */
  startFrom?: number;
}

export interface Shot {
  start: number; // seconds
  dur: number; // seconds
  bg: string; // backgrounds/<bg>.png
  /** Hybrid: AI video clip fills frame instead of stage/actors/props. */
  videoClip?: VideoClip;
  /** Synfig transparent sequence/clip composited with stage/camera/FX. */
  synfig?: SynfigLayerSpec;
  /** Acting-beat id this shot was compiled from (tools/acting.py). */
  beatId?: string;
  /** Original beat intent/emotion/listener, for QA/Synfig tooling. */
  acting?: Record<string, unknown>;
  camera: CameraSpec;
  hook?: string;
  actors: Actor[];
  props: Prop[];
  fx: string[];
  dialogue: Dialogue | null;
  sfx?: {file: string; at: number; vol?: number}[];
}

export interface ShotData {
  fps?: number; // engine default 24
  width?: number; // default 1280
  height?: number; // default 720
  totalDur: number; // seconds
  shots: Shot[];
}

export interface EnvelopeData {
  /** Sample rate of the RMS arrays (yt02 envelopes were made at 30fps).
   *  Lookup is time-based, so any render fps works without resampling. */
  fps: number;
  normalization?: string;
  envelopes: Record<string, number[]>;
}

export interface EpisodeProps {
  shotData: ShotData;
  envelopes: EnvelopeData;
}
