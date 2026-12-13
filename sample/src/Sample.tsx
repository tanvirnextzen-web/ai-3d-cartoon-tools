import React, {useMemo} from 'react';
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import captions from './captions.json';

type Word = {word: string; start: number; end: number};
type Segment = {text: string; start: number; end: number; words: Word[]};
const SEGMENTS = captions as Segment[];

const FONT = "'Noto Sans Bengali', sans-serif";

/* ---------------- Three.js night scene ---------------- */

const CameraRig: React.FC = () => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const camera = useThree((s) => s.camera);
  const t = frame / durationInFrames;
  camera.position.set(
    Math.sin(t * Math.PI * 2) * 0.35,
    2.3 - t * 0.35,
    9.5 - t * 3.2,
  );
  camera.lookAt(0, 1.4, -6);
  return null;
};

const Stars: React.FC = () => {
  const frame = useCurrentFrame();
  const positions = useMemo(() => {
    const arr = new Float32Array(700 * 3);
    let seed = 42;
    const rand = () => {
      seed = (seed * 16807) % 2147483647;
      return seed / 2147483647;
    };
    for (let i = 0; i < 700; i++) {
      arr[i * 3] = (rand() - 0.5) * 90;
      arr[i * 3 + 1] = rand() * 26 + 3;
      arr[i * 3 + 2] = -rand() * 70 - 8;
    }
    return arr;
  }, []);
  const twinkle = 0.75 + Math.sin(frame / 9) * 0.25;
  return (
    <points>
      <bufferGeometry>
        <bufferAttribute
          attach="attributes-position"
          args={[positions, 3]}
        />
      </bufferGeometry>
      <pointsMaterial
        size={0.14}
        color="#cfe4ff"
        transparent
        opacity={twinkle}
        sizeAttenuation
      />
    </points>
  );
};

const Moon: React.FC = () => (
  <group position={[7.5, 9.5, -34]}>
    <mesh>
      <sphereGeometry args={[2.6, 32, 32]} />
      <meshStandardMaterial
        color="#f4f1de"
        emissive="#e8e4c8"
        emissiveIntensity={2.2}
        fog={false}
      />
    </mesh>
    <mesh>
      <sphereGeometry args={[3.6, 32, 32]} />
      <meshBasicMaterial color="#dfe8ff" transparent opacity={0.16} fog={false} />
    </mesh>
    <pointLight intensity={900} distance={90} color="#bcd2ff" />
  </group>
);

const Tracks: React.FC = () => {
  const sleepers = useMemo(() => Array.from({length: 42}, (_, i) => i), []);
  return (
    <group>
      {/* rails */}
      {[-0.75, 0.75].map((x) => (
        <mesh key={x} position={[x, 0.14, -22]}>
          <boxGeometry args={[0.09, 0.16, 52]} />
          <meshStandardMaterial
            color="#9fb4c8"
            metalness={0.95}
            roughness={0.25}
          />
        </mesh>
      ))}
      {/* sleepers */}
      {sleepers.map((i) => (
        <mesh key={i} position={[0, 0.05, 3.5 - i * 1.25]}>
          <boxGeometry args={[2.5, 0.1, 0.42]} />
          <meshStandardMaterial color="#2c2620" roughness={1} />
        </mesh>
      ))}
    </group>
  );
};

const Lamp: React.FC = () => {
  const frame = useCurrentFrame();
  // brief flicker around 12s for mystery
  const flicker =
    frame > 355 && frame < 385
      ? frame % 6 < 3
        ? 0.25
        : 1
      : 1;
  return (
    <group position={[-3.1, 0, -5.5]}>
      <mesh position={[0, 2.1, 0]}>
        <cylinderGeometry args={[0.06, 0.09, 4.2, 10]} />
        <meshStandardMaterial color="#1a1d24" roughness={0.7} metalness={0.6} />
      </mesh>
      <mesh position={[0.55, 4.15, 0]} rotation={[0, 0, Math.PI / 2.4]}>
        <cylinderGeometry args={[0.045, 0.045, 1.3, 8]} />
        <meshStandardMaterial color="#1a1d24" roughness={0.7} metalness={0.6} />
      </mesh>
      <mesh position={[1.05, 3.95, 0]}>
        <sphereGeometry args={[0.21, 20, 20]} />
        <meshStandardMaterial
          color="#ffd9a0"
          emissive="#ffb45e"
          emissiveIntensity={2.6 * flicker}
        />
      </mesh>
      <pointLight
        position={[1.05, 3.9, 0]}
        intensity={60 * flicker}
        distance={17}
        color="#ffb45e"
      />
    </group>
  );
};

const Figure: React.FC = () => {
  const frame = useCurrentFrame();
  const bob = Math.sin(frame / 22) * 0.02;
  return (
    <group position={[1.9, bob, -8.5]}>
      {/* body */}
      <mesh position={[0, 0.95, 0]}>
        <capsuleGeometry args={[0.34, 1.05, 6, 14]} />
        <meshStandardMaterial color="#0b0e16" roughness={1} />
      </mesh>
      {/* head */}
      <mesh position={[0, 1.98, 0]}>
        <sphereGeometry args={[0.27, 20, 20]} />
        <meshStandardMaterial color="#0b0e16" roughness={1} />
      </mesh>
    </group>
  );
};

const Dust: React.FC = () => {
  const frame = useCurrentFrame();
  const positions = useMemo(() => {
    const arr = new Float32Array(260 * 3);
    let seed = 7;
    const rand = () => {
      seed = (seed * 48271) % 2147483647;
      return seed / 2147483647;
    };
    for (let i = 0; i < 260; i++) {
      arr[i * 3] = (rand() - 0.5) * 16;
      arr[i * 3 + 1] = rand() * 5;
      arr[i * 3 + 2] = -rand() * 26 + 3;
    }
    return arr;
  }, []);
  return (
    <points position={[Math.sin(frame / 140) * 0.6, Math.sin(frame / 90) * 0.15, 0]}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" args={[positions, 3]} />
      </bufferGeometry>
      <pointsMaterial size={0.05} color="#aebfd8" transparent opacity={0.55} />
    </points>
  );
};

export const Scene: React.FC<{showFigure?: boolean}> = ({showFigure = true}) => {
  const {width, height} = useVideoConfig();
  return (
    <ThreeCanvas
      width={width}
      height={height}
      camera={{fov: 52, position: [0, 2.3, 9.5], near: 0.1, far: 140}}
      gl={{antialias: true}}
    >
      <color attach="background" args={['#070d1f']} />
      <fog attach="fog" args={['#0a1226', 12, 46]} />
      <ambientLight intensity={0.55} color="#5a6f9e" />
      <directionalLight position={[7, 12, -20]} intensity={1.1} color="#bcd2ff" />
      <CameraRig />
      <Stars />
      <Moon />
      <Tracks />
      <Lamp />
      {showFigure && <Figure />}
      <Dust />
      {/* ground */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, -22]}>
        <planeGeometry args={[90, 70]} />
        <meshStandardMaterial color="#0d1322" roughness={1} />
      </mesh>
      {/* platform */}
      <mesh position={[4.4, 0.28, -14]}>
        <boxGeometry args={[5.4, 0.56, 34]} />
        <meshStandardMaterial color="#18203a" roughness={0.95} />
      </mesh>
    </ThreeCanvas>
  );
};

/* ---------------- Overlays ---------------- */

export const Title: React.FC<{title?: string}> = ({title = 'শেষ ট্রেনের যাত্রী'}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const enter = spring({frame, fps, config: {damping: 16, stiffness: 90}});
  const fadeOut = interpolate(frame, [68, 92], [1, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  if (frame > 92) return null;
  return (
    <AbsoluteFill
      style={{
        justifyContent: 'flex-start',
        alignItems: 'center',
        paddingTop: 150,
        opacity: fadeOut,
      }}
    >
      <div
        style={{
          fontFamily: FONT,
          fontSize: 76,
          fontWeight: 800,
          color: '#ffffff',
          textAlign: 'center',
          lineHeight: 1.25,
          textShadow: '0 4px 30px rgba(0,0,0,0.85)',
          transform: `translateY(${(1 - enter) * -46}px) scale(${0.92 + enter * 0.08})`,
        }}
      >
        {title}
      </div>
      <div
        style={{
          fontFamily: FONT,
          fontSize: 34,
          fontWeight: 600,
          color: '#ffd166',
          marginTop: 14,
          textShadow: '0 2px 16px rgba(0,0,0,0.9)',
          opacity: enter,
        }}
      >
        কাল্পনিক রহস্যভুবন
      </div>
    </AbsoluteFill>
  );
};

export const Subtitles: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const time = frame / fps;
  const seg = SEGMENTS.find((s) => time >= s.start - 0.08 && time <= s.end + 0.35);
  if (!seg) return null;
  const pop = spring({
    frame: Math.max(0, frame - Math.round(seg.start * fps)),
    fps,
    config: {damping: 18, stiffness: 160},
  });
  return (
    <AbsoluteFill
      style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 210}}
    >
      <div
        style={{
          maxWidth: 640,
          textAlign: 'center',
          backgroundColor: 'rgba(4,8,20,0.55)',
          borderRadius: 22,
          padding: '20px 30px',
          transform: `scale(${0.96 + pop * 0.04})`,
        }}
      >
        {seg.words.map((w, i) => {
          const active = time >= w.start && time <= w.end + 0.05;
          const spoken = time > w.end + 0.05;
          return (
            <span
              key={i}
              style={{
                fontFamily: FONT,
                fontSize: 47,
                fontWeight: 700,
                lineHeight: 1.45,
                color: active ? '#ffd166' : spoken ? '#e8edf7' : 'rgba(232,237,247,0.55)',
                textShadow: '0 2px 14px rgba(0,0,0,0.9)',
              }}
            >
              {w.word.trim()}{' '}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

export const EndCard: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const start = Math.round(20.7 * fps);
  if (frame < start) return null;
  const enter = spring({frame: frame - start, fps, config: {damping: 16}});
  return (
    <AbsoluteFill
      style={{
        justifyContent: 'center',
        alignItems: 'center',
        backgroundColor: `rgba(3,6,16,${enter * 0.55})`,
      }}
    >
      <div
        style={{
          fontFamily: FONT,
          fontSize: 64,
          fontWeight: 800,
          color: '#ffffff',
          textAlign: 'center',
          lineHeight: 1.35,
          textShadow: '0 4px 30px rgba(0,0,0,0.9)',
          transform: `translateY(${(1 - enter) * 40}px)`,
          opacity: enter,
        }}
      >
        কেমন লাগল?
        <br />
        <span style={{color: '#ffd166', fontSize: 46}}>কমেন্টে জানাও</span>
      </div>
      <div
        style={{
          fontFamily: FONT,
          fontSize: 32,
          fontWeight: 600,
          color: '#cfe0ff',
          marginTop: 30,
          opacity: enter,
        }}
      >
        কাল্পনিক রহস্যভুবন
      </div>
    </AbsoluteFill>
  );
};

export const Sample: React.FC = () => {
  return (
    <AbsoluteFill style={{backgroundColor: '#070d1f'}}>
      <Scene />
      {/* vignette */}
      <AbsoluteFill
        style={{
          background:
            'radial-gradient(ellipse at center, transparent 52%, rgba(0,0,0,0.55) 100%)',
        }}
      />
      <Title />
      <Subtitles />
      <EndCard />
    </AbsoluteFill>
  );
};
