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
  /** Fixed ground baseline (stage px); defaults to y. Shadow sits here. */
  groundY?: number;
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
}

export interface Shot {
  start: number; // seconds
  dur: number; // seconds
  bg: string; // backgrounds/<bg>.png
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
