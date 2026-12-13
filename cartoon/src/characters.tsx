import React from 'react';

// Articulated SVG cartoon characters. Origin = ground point under feet,
// facing right. All angles in degrees, mouth 0..1 (lip sync envelope).

const SKIN = '#f2b183';
const SKIN_D = '#e09a68';
const HAIR = '#2d2118';
const SHIRT = '#14b8a6';
const SHIRT_D = '#0d9488';
const SHORTS = '#f59e0b';
const SHOES = '#ef4444';

export type RafiPose = {
  walkPhase: number; // radians, advances while walking/running
  walkAmount: number; // 0 idle .. 1 walking
  runAmount: number; // 0..1
  sitAmount: number; // 0..1
  pointAmount: number; // 0..1 right arm pointing
  pointUp: number; // 0 point forward/down, 1 point up at moon
  catchAmount: number; // 0..1 both hands cupped up
  patAmount: number; // 0..1 right arm patting down-left (toward Minu)
  laughAmount: number; // 0..1
  mouth: number; // 0..1
  blink: number; // 0 open .. 1 closed
  lookX: number; // -1..1 pupil offset
  lookY: number;
  happy: number; // 0..1 closed happy eyes + big smile
};

const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

export const Rafi: React.FC<{pose: RafiPose}> = ({pose}) => {
  const p = pose;
  const ph = p.walkPhase;
  const amp = lerp(0, 34, Math.max(p.walkAmount, p.runAmount * 1.25));
  const thighL = Math.sin(ph) * amp;
  const thighR = Math.sin(ph + Math.PI) * amp;
  const kneeL = -Math.max(0, -Math.sin(ph - 0.7)) * amp * 1.15 - 4;
  const kneeR = -Math.max(0, -Math.sin(ph + Math.PI - 0.7)) * amp * 1.15 - 4;
  const bob =
    Math.abs(Math.sin(ph)) * lerp(0, 7, Math.max(p.walkAmount, p.runAmount)) +
    Math.sin(ph * 0.5) * 0; // breathing handled by torso
  const hipY = lerp(-132, -66, p.sitAmount) - bob;
  const lean =
    p.runAmount * 13 + p.walkAmount * 4 + p.laughAmount * -6 +
    Math.sin(ph) * 2 * p.walkAmount;
  const armSwing = Math.sin(ph) * amp * 0.72;
  // right arm (front): swing -> point -> catch -> pat
  let armR = -armSwing - 6;
  let elbowR = -18 - Math.max(0, armSwing) * 0.4;
  armR = lerp(armR, lerp(-78, -148, p.pointUp), p.pointAmount);
  elbowR = lerp(elbowR, -6, p.pointAmount);
  armR = lerp(armR, -118, p.catchAmount);
  elbowR = lerp(elbowR, -52, p.catchAmount);
  armR = lerp(armR, 38, p.patAmount);
  elbowR = lerp(elbowR, -14, p.patAmount);
  // left arm (back)
  let armL = armSwing + 6;
  let elbowL = -18 - Math.max(0, -armSwing) * 0.4;
  armL = lerp(armL, -104, p.catchAmount);
  elbowL = lerp(elbowL, -58, p.catchAmount);
  armL = lerp(armL, 24, p.sitAmount); // hand on ground behind when sitting
  elbowL = lerp(elbowL, -8, p.sitAmount);
  const laughShake = p.laughAmount * Math.sin(ph * 14) * 2.4;
  const headTilt = p.laughAmount * -13 + p.pointUp * p.pointAmount * -10 +
    Math.sin(ph) * 2.2 * p.walkAmount;
  const eyeScaleY = Math.max(0.08, 1 - p.blink - p.happy * 0.92);
  const mouthRy = 2.5 + p.mouth * 12;
  const speaking = p.mouth > 0.04;

  const leg = (thigh: number, knee: number, front: boolean) => {
    const t = lerp(thigh, -88, p.sitAmount); // thigh forward when sitting
    const k = lerp(knee, 86, p.sitAmount); // shin down when sitting
    const skin = front ? SKIN : SKIN_D;
    return (
      <g transform={`translate(${front ? 7 : -7} ${hipY}) rotate(${t})`}>
        {/* thigh (shorts) */}
        <rect x={-15} y={-6} width={30} height={52} rx={14} fill={front ? SHORTS : '#d97706'} />
        <rect x={-12} y={38} width={24} height={30} rx={11} fill={skin} />
        <g transform={`translate(0 66) rotate(${k})`}>
          <rect x={-11} y={-4} width={22} height={62} rx={10} fill={skin} />
          {/* shoe */}
          <path
            d="M -12 52 L 20 52 Q 34 52 34 63 Q 34 70 24 70 L -12 70 Z"
            fill={front ? SHOES : '#dc2626'}
          />
          <rect x={-12} y={64} width={46} height={7} rx={3} fill="#ffffff" />
        </g>
      </g>
    );
  };

  const arm = (shoulder: number, elbow: number, front: boolean) => {
    const skin = front ? SKIN : SKIN_D;
    return (
      <g transform={`translate(${front ? 6 : -6} -104) rotate(${shoulder})`}>
        <rect x={-13} y={-8} width={26} height={44} rx={12} fill={front ? SHIRT : SHIRT_D} />
        <rect x={-10} y={30} width={20} height={30} rx={9} fill={skin} />
        <g transform={`translate(0 56) rotate(${elbow})`}>
          <rect x={-9} y={-4} width={18} height={48} rx={8} fill={skin} />
          <circle cx={0} cy={48} r={11} fill={skin} />
        </g>
      </g>
    );
  };

  return (
    <g>
      {/* shadow */}
      <ellipse cx={4} cy={4} rx={86} ry={15} fill="rgba(0,0,0,0.35)" />
      {leg(thighL, kneeL, false)}
      <g transform={`translate(0 ${hipY + laughShake}) rotate(${lean})`}>
        {arm(armL, elbowL, false)}
        {/* torso */}
        <path
          d="M -34 6 Q -38 -70 -26 -104 Q 0 -118 26 -104 Q 38 -70 34 6 Q 0 16 -34 6 Z"
          fill={SHIRT}
        />
        <path d="M -34 6 Q 0 16 34 6 L 32 -14 Q 0 -4 -32 -14 Z" fill={SHIRT_D} opacity={0.55} />
        <circle cx={0} cy={-58} r={13} fill="#fde68a" />
        <path d="M -8 -58 L 0 -68 L 8 -58 L 0 -48 Z" fill="#f59e0b" />
        {arm(armR, elbowR, true)}
        {/* head */}
        <g transform={`translate(4 -158) rotate(${headTilt})`}>
          <circle cx={-46} cy={6} r={13} fill={SKIN_D} />
          <circle cx={0} cy={0} r={54} fill={SKIN} />
          {/* hair */}
          <path
            d="M -54 -8 Q -56 -58 0 -60 Q 52 -58 54 -14 Q 40 -34 18 -30 Q 26 -44 8 -40 Q -16 -46 -30 -32 Q -46 -30 -54 -8 Z"
            fill={HAIR}
          />
          {/* brows */}
          <path d="M 8 -14 Q 20 -20 32 -14" stroke={HAIR} strokeWidth={5} fill="none" strokeLinecap="round" />
          <path d="M -34 -14 Q -24 -19 -14 -14" stroke={HAIR} strokeWidth={5} fill="none" strokeLinecap="round" />
          {/* eyes */}
          <g transform={`translate(${p.lookX * 4} ${p.lookY * 3})`}>
            <ellipse cx={20} cy={0} rx={8.5} ry={10 * eyeScaleY} fill="#241a12" />
            <ellipse cx={-24} cy={0} rx={8.5} ry={10 * eyeScaleY} fill="#241a12" />
            {eyeScaleY > 0.4 && (
              <>
                <circle cx={23} cy={-3.5} r={2.8} fill="#fff" />
                <circle cx={-21} cy={-3.5} r={2.8} fill="#fff" />
              </>
            )}
          </g>
          {/* nose + cheeks */}
          <path d="M 4 8 Q 9 14 3 18" stroke={SKIN_D} strokeWidth={4} fill="none" strokeLinecap="round" />
          <ellipse cx={34} cy={18} rx={11} ry={7} fill="#fb923c" opacity={0.45} />
          <ellipse cx={-36} cy={18} rx={10} ry={6.5} fill="#fb923c" opacity={0.4} />
          {/* mouth */}
          {speaking || p.laughAmount > 0.3 ? (
            <ellipse cx={2} cy={32} rx={12} ry={Math.max(mouthRy, p.laughAmount * 13)} fill="#7c2d12" />
          ) : (
            <path
              d={`M ${-12 - p.happy * 4} 28 Q 2 ${40 + p.happy * 7} ${16 + p.happy * 4} 28`}
              stroke="#7c2d12"
              strokeWidth={5}
              fill="none"
              strokeLinecap="round"
            />
          )}
        </g>
      </g>
      {leg(thighR, kneeR, true)}
    </g>
  );
};

export type MinuPose = {
  walkPhase: number;
  walkAmount: number;
  runAmount: number;
  sitAmount: number;
  jumpAmount: number; // 0..1 airborne stretch
  scaredAmount: number; // ears back, crouch
  braveAmount: number; // chest out, head high
  mouth: number;
  blink: number;
  lookX: number;
  lookY: number;
  happy: number;
  tailWag: number; // phase
};

const FUR = '#fb923c';
const FUR_D = '#ea7c28';
const CREAM = '#fff3e0';
const PINK = '#f9a8d4';

export const Minu: React.FC<{pose: MinuPose}> = ({pose}) => {
  const p = pose;
  const ph = p.walkPhase;
  const amp = lerp(0, 30, Math.max(p.walkAmount, p.runAmount * 1.3));
  const bob = Math.abs(Math.sin(ph)) * lerp(0, 6, Math.max(p.walkAmount, p.runAmount));
  const crouch = p.scaredAmount * 12 - p.braveAmount * 6;
  const bodyY = lerp(-84, -66, p.sitAmount) - bob + crouch;
  const bodyTilt =
    lerp(0, -42, p.sitAmount) + p.runAmount * 7 + p.jumpAmount * -12 +
    Math.sin(ph) * 2.4 * p.walkAmount;
  const headLift = p.braveAmount * -8 + p.scaredAmount * 9;
  const earBack = p.scaredAmount * 34;
  const tailAngle = Math.sin(p.tailWag) * lerp(14, 30, p.happy) + p.scaredAmount * 26;
  const eyeScaleY = Math.max(0.08, 1 - p.blink - p.happy * 0.92);
  const speaking = p.mouth > 0.04;

  const legPair = (x: number, phaseOff: number, front: boolean) => {
    const swing = Math.sin(ph + phaseOff) * amp;
    const sitRot = front ? 6 : -64;
    const rot = lerp(swing, sitRot, p.sitAmount) + p.jumpAmount * (front ? -34 : 30);
    return (
      <g transform={`translate(${x} ${bodyY + 30}) rotate(${rot})`}>
        <rect x={-10} y={-6} width={20} height={56} rx={9} fill={front ? FUR : FUR_D} />
        <ellipse cx={5} cy={52} rx={15} ry={8} fill={CREAM} />
      </g>
    );
  };

  return (
    <g>
      <ellipse cx={2} cy={4} rx={82} ry={13} fill="rgba(0,0,0,0.35)" />
      {legPair(-52, Math.PI, false)}
      {legPair(46, 0, false)}
      <g transform={`translate(0 ${bodyY}) rotate(${bodyTilt})`}>
        {/* tail */}
        <g transform={`translate(-76 6) rotate(${tailAngle})`}>
          <path
            d="M 0 0 Q -52 -8 -62 -52 Q -66 -76 -48 -84"
            stroke={FUR}
            strokeWidth={19}
            fill="none"
            strokeLinecap="round"
          />
          <circle cx={-48} cy={-84} r={12} fill={CREAM} />
        </g>
        {/* body */}
        <ellipse cx={0} cy={0} rx={84} ry={56} fill={FUR} />
        <ellipse cx={16} cy={18} rx={56} ry={36} fill={CREAM} opacity={0.9} />
        {/* stripes */}
        <path d="M -34 -50 Q -28 -30 -36 -12" stroke={FUR_D} strokeWidth={9} fill="none" strokeLinecap="round" />
        <path d="M -6 -55 Q 0 -34 -8 -16" stroke={FUR_D} strokeWidth={9} fill="none" strokeLinecap="round" />
        <path d="M 24 -52 Q 30 -32 22 -15" stroke={FUR_D} strokeWidth={9} fill="none" strokeLinecap="round" />
        {/* head */}
        <g transform={`translate(70 ${-42 + headLift})`}>
          {/* ears */}
          <g transform={`rotate(${-earBack} -26 -34)`}>
            <path d="M -44 -22 L -34 -66 L -4 -40 Z" fill={FUR_D} />
            <path d="M -36 -30 L -31 -54 L -15 -39 Z" fill={PINK} />
          </g>
          <g transform={`rotate(${-earBack * 0.7} 30 -36)`}>
            <path d="M 8 -42 L 34 -70 L 44 -26 Z" fill={FUR} />
            <path d="M 17 -42 L 32 -58 L 37 -34 Z" fill={PINK} />
          </g>
          <circle cx={0} cy={0} r={47} fill={FUR} />
          <ellipse cx={8} cy={20} rx={30} ry={22} fill={CREAM} />
          {/* forehead stripes */}
          <path d="M -12 -44 L -10 -30 M 4 -46 L 4 -31 M 20 -43 L 17 -29" stroke={FUR_D} strokeWidth={6} strokeLinecap="round" />
          {/* eyes */}
          <g transform={`translate(${p.lookX * 4} ${p.lookY * 3})`}>
            <ellipse cx={18} cy={-4} rx={8} ry={11 * eyeScaleY} fill="#241a12" />
            <ellipse cx={-20} cy={-4} rx={8} ry={11 * eyeScaleY} fill="#241a12" />
            {eyeScaleY > 0.4 && (
              <>
                <circle cx={21} cy={-8} r={2.7} fill="#fff" />
                <circle cx={-17} cy={-8} r={2.7} fill="#fff" />
              </>
            )}
          </g>
          {/* nose + mouth */}
          <path d="M 0 12 L 13 12 L 6.5 20 Z" fill="#f472b6" />
          {speaking ? (
            <ellipse cx={6} cy={29} rx={8} ry={2.5 + p.mouth * 8} fill="#7c2d12" />
          ) : (
            <path
              d={`M 6 20 Q 0 29 -8 25 M 6 20 Q 12 29 20 25`}
              stroke="#9a3412"
              strokeWidth={3.6}
              fill="none"
              strokeLinecap="round"
            />
          )}
          {/* whiskers */}
          <path d="M 30 14 L 58 8 M 31 21 L 59 22 M -22 14 L -48 7 M -23 21 L -49 23" stroke="#fff7ed" strokeWidth={2.6} strokeLinecap="round" opacity={0.85} />
          <ellipse cx={30} cy={12} rx={9} ry={5.5} fill="#fb923c" opacity={0.5} />
        </g>
      </g>
      {legPair(-40, 0, true)}
      {legPair(58, Math.PI, true)}
    </g>
  );
};
