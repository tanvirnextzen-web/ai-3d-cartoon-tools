import React, {useEffect, useRef} from 'react';
import {AbsoluteFill, Img, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {Application, Assets, Mesh, MeshGeometry} from 'pixi.js';

// Real tool: PixiJS 8 Mesh (MeshGeometry) — locked PNG as textured mesh,
// vertices skinned to bones (linear blend), Pixi WebGL renders the warp.
type Bone = {name: string; parent: string | null; j: [number, number]; e: [number, number]; r: number};
const B = (name: string, parent: string | null, j: [number, number], e: [number, number], r = 0.09): Bone => ({name, parent, j, e, r});

export const ARIF_BONES: Bone[] = [
  B('hips', null, [.5, .60], [.5, .48], .16), B('chest', 'hips', [.5, .48], [.5, .36], .16),
  B('head', 'chest', [.5, .34], [.5, .12], .20),
  B('armL', 'chest', [.30, .38], [.20, .54], .075), B('foreL', 'armL', [.20, .54], [.15, .68], .07),
  B('armR', 'chest', [.70, .38], [.80, .54], .075), B('foreR', 'armR', [.80, .54], [.85, .68], .07),
  B('legL', 'hips', [.39, .62], [.37, .80], .09), B('shinL', 'legL', [.37, .80], [.36, .96], .08),
  B('legR', 'hips', [.61, .62], [.63, .80], .09), B('shinR', 'legR', [.63, .80], [.64, .96], .08),
];
export const PUCHU_BONES: Bone[] = [
  B('body', null, [.46, .72], [.46, .48], .20), B('head', 'body', [.46, .46], [.46, .22], .24),
  B('earL', 'head', [.30, .20], [.24, .04], .09), B('earR', 'head', [.62, .20], [.68, .04], .09),
  B('pawL', 'body', [.34, .62], [.32, .92], .085), B('pawR', 'body', [.58, .62], [.60, .92], .085),
  B('tail1', 'body', [.74, .84], [.86, .70], .08), B('tail2', 'tail1', [.86, .70], [.90, .50], .075),
];

const distSeg = (p: number[], a: number[], b: number[]) => {
  const vx = b[0] - a[0], vy = b[1] - a[1];
  const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / (vx * vx + vy * vy || 1)));
  return Math.hypot(p[0] - a[0] - vx * t, p[1] - a[1] - vy * t);
};

const GATE: Record<string, (x: number, y: number) => number> = {
  armL: (x, y) => x < .30 && y < .60 ? 1 : .01, foreL: (x, y) => x < .28 && y < .72 ? 1 : .01,
  armR: (x, y) => x > .70 && y < .60 ? 1 : .01, foreR: (x, y) => x > .72 && y < .72 ? 1 : .01,
  legL: (_x, y) => y > .56 ? 1 : .02, shinL: (_x, y) => y > .62 ? 1 : .02,
  legR: (_x, y) => y > .56 ? 1 : .02, shinR: (_x, y) => y > .62 ? 1 : .02,
  head: (_x, y) => y < .42 ? 1 : .05, earL: (_x, y) => y < .3 ? 1 : .02, earR: (_x, y) => y < .3 ? 1 : .02,
  pawL: (x, y) => y > .55 && x < .5 ? 1 : .03, pawR: (x, y) => y > .55 && x > .42 ? 1 : .03,
  tail1: (x) => x > .68 ? 1 : .02, tail2: (x) => x > .7 ? 1 : .02,
};
export function skinWeights(bones: Bone[], x: number, y: number): [number, number][] {
  const ws = bones.map((b, i) => [i, Math.exp(-((distSeg([x, y], b.j, b.e) / b.r) ** 2)) * (GATE[b.name]?.(x, y) ?? 1)] as [number, number]);
  ws.sort((a, b) => b[1] - a[1]);
  const top = ws.slice(0, 3).map(([i, w]) => [i, w ** 3] as [number, number]), s = top.reduce((a, w) => a + w[1], 0) || 1;
  return top.map(([i, w]) => [i, w / s]);
}

// FK: returns per-bone transform fn mapping rest point -> posed point (normalized)
export function boneTransforms(bones: Bone[], angles: Record<string, number>, aspect = 0.45) {
  const byName = new Map(bones.map((b) => [b.name, b]));
  const cache = new Map<string, {cum: number; jw: [number, number]}>();
  const solve = (b: Bone): {cum: number; jw: [number, number]} => {
    if (cache.has(b.name)) return cache.get(b.name)!;
    const parent = b.parent ? byName.get(b.parent)! : null;
    const cum = (parent ? solve(parent).cum : 0) + (angles[b.name] || 0);
    let jw: [number, number] = b.j;
    if (parent) { const pt = solve(parent); jw = applyT(parent, pt, b.j); }
    const v = {cum, jw}; cache.set(b.name, v); return v;
  };
  const applyT = (b: Bone, t: {cum: number; jw: [number, number]}, p: [number, number]): [number, number] => {
    const a = (t.cum * Math.PI) / 180, c = Math.cos(a), s = Math.sin(a);
    const dx = (p[0] - b.j[0]) * aspect, dy = p[1] - b.j[1];
    return [t.jw[0] + (dx * c - dy * s) / aspect, t.jw[1] + dx * s + dy * c];
  };
  return bones.map((b) => { const t = solve(b); return (p: [number, number]) => applyT(b, t, p); });
}

const COLS = 52, ROWS = 68;
function buildMesh(tex: any, bones: Bone[], w: number, h: number, alpha: Uint8ClampedArray, aw: number, ah: number) {
  const pos: number[] = [], uv: number[] = [], idx: number[] = [], rest: [number, number][] = [], weights: [number, number][][] = [];
  for (let r = 0; r <= ROWS; r++) for (let c = 0; c <= COLS; c++) {
    const x = c / COLS, y = r / ROWS;
    rest.push([x, y]); weights.push(skinWeights(bones, x, y));
    pos.push(x * w, y * h); uv.push(x, y);
  }
  const alphaAt = (x: number, y: number) => alpha[(Math.min(ah - 1, (y * ah) | 0) * aw + Math.min(aw - 1, (x * aw) | 0)) * 4 + 3];
  for (let r = 0; r < ROWS; r++) for (let c = 0; c < COLS; c++) {
    const a = r * (COLS + 1) + c, b = a + 1, d = a + COLS + 1, e = d + 1;
    const tri = (i: number, j: number, k: number) => {
      if ([i, j, k].some((v) => alphaAt(rest[v][0], rest[v][1]) > 24)) idx.push(i, j, k);
    };
    tri(a, b, d); tri(b, e, d);
  }
  const geo = new MeshGeometry({positions: new Float32Array(pos), uvs: new Float32Array(uv), indices: new Uint32Array(idx)});
  const mesh = new Mesh({geometry: geo, texture: tex});
  return {mesh, rest, weights};
}
function pose(m: ReturnType<typeof buildMesh>, bones: Bone[], angles: Record<string, number>, w: number, h: number) {
  const ts = boneTransforms(bones, angles, w / h);
  const pos = m.mesh.geometry.getBuffer('aPosition').data as Float32Array;
  m.rest.forEach((p, i) => {
    let x = 0, y = 0;
    for (const [bi, wt] of m.weights[i]) { const q = ts[bi](p); x += q[0] * wt; y += q[1] * wt; }
    pos[i * 2] = x * w; pos[i * 2 + 1] = y * h;
  });
  m.mesh.geometry.getBuffer('aPosition').update();
}

const seg = (f: number, a: number, b: number) => Math.max(0, Math.min(1, (f - a) / (b - a)));
const ease = (t: number) => t * t * (3 - 2 * t);
function anglesAt(f: number) {
  const t = f / 24;
  const arif: Record<string, number> = {}, puchu: Record<string, number> = {};
  let ax = 330, px = 760, ay = 640, py = 640, asq = 1, psq = 1;
  if (f < 48) { // wave
    const k = ease(seg(f, 0, 12));
    arif.armR = -88 * k; arif.foreR = Math.sin(t * 9) * 28 * k; arif.head = Math.sin(t * 4) * 5;
    puchu.pawR = -34 * k + Math.sin(t * 9) * 16 * k; puchu.tail2 = Math.sin(t * 7) * 24; puchu.head = Math.sin(t * 4) * 6;
  } else if (f < 96) { // run travel
    const k = seg(f, 48, 96); ax = 180 + k * 520; px = 980 - k * 520;
    const s = Math.sin(t * 11);
    arif.legL = s * 27; arif.legR = -s * 27; arif.shinL = Math.max(0, -s) * 45; arif.shinR = Math.max(0, s) * 45;
    arif.armL = -s * 34; arif.armR = s * 34; arif.chest = 8; ay = 640 - Math.abs(Math.cos(t * 11)) * 16;
    puchu.pawL = s * 30; puchu.pawR = -s * 30; puchu.body = -6; puchu.tail1 = Math.sin(t * 9) * 16; puchu.tail2 = Math.sin(t * 9 - 1) * 22;
    py = 640 - Math.abs(Math.sin(t * 11)) * 20;
  } else if (f < 144) { // talk
    arif.head = Math.sin(t * 3.2) * 9; arif.armR = -42 + Math.sin(t * 5) * 14; arif.foreR = -24 + Math.sin(t * 5 + 1) * 18;
    arif.chest = Math.sin(t * 3.2) * 4;
    puchu.head = Math.sin(t * 3.2 + 2) * 10; puchu.earL = Math.sin(t * 6) * 10; puchu.earR = Math.sin(t * 6 + 1) * 10;
    puchu.tail2 = Math.sin(t * 5) * 20; py = 640 - Math.max(0, Math.sin(t * 3.2)) * 6;
  } else { // jump
    const k = seg(f, 144, 192);
    const crouch = k < .18 ? ease(k / .18) : k < .3 ? 1 - ease((k - .18) / .12) : 0;
    const air = k >= .3 && k < .75 ? Math.sin(((k - .3) / .45) * Math.PI) : 0;
    const land = k >= .75 && k < .9 ? Math.sin(((k - .75) / .15) * Math.PI) : 0;
    ay = 640 - air * 190; py = 640 - air * 150;
    asq = 1 - crouch * .16 - land * .14 + air * .10; psq = 1 - crouch * .14 - land * .12 + air * .08;
    arif.armL = air * 58; arif.armR = -air * 58; arif.legL = air * 26; arif.legR = -air * 20;
    arif.shinL = air * 40; arif.head = -air * 8;
    puchu.pawL = air * 45; puchu.pawR = -air * 45; puchu.tail1 = -air * 26; puchu.tail2 = air * 30; puchu.earL = -air * 18; puchu.earR = air * 18;
  }
  return {arif, puchu, ax, px, ay, py, asq, psq};
}

export const MeshRigTest: React.FC = () => {
  const frame = useCurrentFrame();
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const state = useRef<any>(null); const frameRef = useRef(0); frameRef.current = frame;
  const [handle] = React.useState(() => delayRender('pixi-init'));
  useEffect(() => {
    let dead = false;
    (async () => {
      const app = new Application();
      await app.init({canvas: canvasRef.current!, width: 1280, height: 720, backgroundAlpha: 0, antialias: true, preference: 'webgl'});
      const loadAlpha = async (src: string) => {
        const img = new Image(); img.src = src; await img.decode();
        const cv = document.createElement('canvas'); cv.width = img.naturalWidth; cv.height = img.naturalHeight;
        const cx = cv.getContext('2d')!; cx.drawImage(img, 0, 0);
        return {data: cx.getImageData(0, 0, cv.width, cv.height).data, w: cv.width, h: cv.height};
      };
      const [ta, tp, aa, ap] = await Promise.all([Assets.load(staticFile('characters/arif-front.png')), Assets.load(staticFile('characters/puchu-front.png')),
        loadAlpha(staticFile('characters/arif-front.png')), loadAlpha(staticFile('characters/puchu-front.png'))]);
      const arif = buildMesh(ta, ARIF_BONES, 240, 563, aa.data, aa.w, aa.h);
      const puchu = buildMesh(tp, PUCHU_BONES, 300, 482, ap.data, ap.w, ap.h);
      app.stage.addChild(arif.mesh, puchu.mesh);
      state.current = {app, arif, puchu}; draw(frameRef.current);
      if (!dead) continueRender(handle);
    })();
    return () => { dead = true; };
  }, [handle]);
  const draw = (frame: number) => {
    const s = state.current; if (!s) return;
    const a = anglesAt(frame);
    pose(s.arif, ARIF_BONES, a.arif, 240, 563);
    pose(s.puchu, PUCHU_BONES, a.puchu, 300, 482);
    s.arif.mesh.position.set(a.ax - 120, a.ay - 563 * a.asq); s.arif.mesh.scale.set(2 - a.asq > 1.16 ? 1.16 : 1 / Math.sqrt(a.asq), a.asq);
    s.puchu.mesh.position.set(a.px - 150, a.py - 482 * a.psq); s.puchu.mesh.scale.set(1 / Math.sqrt(a.psq), a.psq);
    s.app.render();
  };
  useEffect(() => { draw(frame); }, [frame]);
  const label = frame < 48 ? 'WAVE — haat bend' : frame < 96 ? 'RUN — paa swing' : frame < 144 ? 'TALK — matha/kaan' : 'JUMP — squash-stretch';
  return (
    <AbsoluteFill style={{background: '#87b7d9'}}>
      <Img src={staticFile('backgrounds/bg-uthan-new.png')} style={{width: '100%', height: '100%', objectFit: 'cover'}} />
      <canvas ref={canvasRef} width={1280} height={720} style={{position: 'absolute', inset: 0}} />
      <div style={{position: 'absolute', top: 24, left: 0, right: 0, textAlign: 'center', fontFamily: 'sans-serif', fontWeight: 800, fontSize: 34, color: '#fff', textShadow: '0 2px 8px #0008'}}>{label} · PixiJS Mesh</div>
    </AbsoluteFill>
  );
};
