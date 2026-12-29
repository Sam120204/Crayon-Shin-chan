import { useRef } from 'react';
import * as THREE from 'three';
import { useFrame } from '@react-three/fiber';
import type { TimeOfDay } from '../types/world';

interface SceneEnvironmentProps {
  timeOfDay: TimeOfDay;
}

const THEME_CONFIG: Record<
  TimeOfDay,
  {
    skyBg: string;
    fogColor: string;
    sunColor: string;
    sunIntensity: number;
    sunPos: [number, number, number];
    ambientColor: string;
    ambientIntensity: number;
    hemiSky: string;
    hemiGround: string;
    hemiIntensity: number;
    cloudColor: string;
  }
> = {
  morning: {
    skyBg: '#A6DCFF',
    fogColor: '#CDEAFF',
    sunColor: '#FFF7E2',
    sunIntensity: 2.35,
    sunPos: [12, 18, 13],
    ambientColor: '#FFFFFF',
    ambientIntensity: 0.72,
    hemiSky: '#BBE6FF',
    hemiGround: '#82B366',
    hemiIntensity: 0.65,
    cloudColor: '#FFFFFF',
  },
  sunset: {
    skyBg: '#F4A27E',
    fogColor: '#F7C19A',
    sunColor: '#FFAF6E',
    sunIntensity: 2.15,
    sunPos: [-16, 8.5, 11],
    ambientColor: '#FFE1C4',
    ambientIntensity: 0.58,
    hemiSky: '#FFBA8F',
    hemiGround: '#6B584B',
    hemiIntensity: 0.55,
    cloudColor: '#FFE3C8',
  },
  night: {
    skyBg: '#1B2744',
    fogColor: '#223154',
    sunColor: '#9BBBF0',
    sunIntensity: 0.85,
    sunPos: [-10, 16, -9],
    ambientColor: '#7591C4',
    ambientIntensity: 0.34,
    hemiSky: '#3A5385',
    hemiGround: '#1D273B',
    hemiIntensity: 0.35,
    cloudColor: '#485E8A',
  },
};

const CLOUDS: { pos: [number, number, number]; scale: number; speed: number }[] = [
  { pos: [-14, 11.5, -14], scale: 1.35, speed: 0.14 },
  { pos: [2, 13.0, -18], scale: 1.65, speed: 0.1 },
  { pos: [15, 10.8, -11], scale: 1.15, speed: 0.17 },
  { pos: [-8, 12.2, -22], scale: 1.5, speed: 0.12 },
];

export function SceneEnvironment({ timeOfDay }: SceneEnvironmentProps) {
  const cfg = THEME_CONFIG[timeOfDay];
  const cloudGroupRef = useRef<THREE.Group>(null);

  useFrame((_, delta) => {
    if (!cloudGroupRef.current) return;
    cloudGroupRef.current.children.forEach((cloud, i) => {
      cloud.position.x += CLOUDS[i].speed * delta;
      if (cloud.position.x > 22) cloud.position.x = -22;
    });
  });

  return (
    <>
      <color attach="background" args={[cfg.skyBg]} />
      <fog attach="fog" args={[cfg.fogColor, 26, 62]} />

      <ambientLight color={cfg.ambientColor} intensity={cfg.ambientIntensity} />
      <hemisphereLight args={[cfg.hemiSky, cfg.hemiGround, cfg.hemiIntensity]} />

      <directionalLight
        position={cfg.sunPos}
        intensity={cfg.sunIntensity}
        color={cfg.sunColor}
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-camera-left={-13}
        shadow-camera-right={13}
        shadow-camera-top={13}
        shadow-camera-bottom={-13}
        shadow-camera-near={1}
        shadow-camera-far={45}
        shadow-bias={-0.0002}
        shadow-normalBias={0.045}
      />

      {/* Soft Kasukabe Horizon Ground Plane extending outside the plot */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.36, 0]} receiveShadow>
        <planeGeometry args={[120, 120]} />
        <meshStandardMaterial
          color={timeOfDay === 'night' ? '#253A2E' : timeOfDay === 'sunset' ? '#95A967' : '#96CC78'}
          roughness={0.95}
        />
      </mesh>

      {/* Sun / Moon disc in the anime sky */}
      <mesh position={[cfg.sunPos[0] * 1.4, cfg.sunPos[1] * 1.0, cfg.sunPos[2] * -1.1]}>
        <sphereGeometry args={[timeOfDay === 'night' ? 1.25 : 1.75, 20, 20]} />
        <meshBasicMaterial color={timeOfDay === 'night' ? '#F5F7DC' : '#FFF4B8'} />
      </mesh>

      {/* Stylized Crayon Shin-chan Fluffy Clouds drifting across Kasukabe sky */}
      <group ref={cloudGroupRef}>
        {CLOUDS.map((c, idx) => (
          <group key={idx} position={c.pos} scale={c.scale}>
            <mesh position={[0, 0, 0]}>
              <sphereGeometry args={[1.25, 16, 12]} />
              <meshBasicMaterial color={cfg.cloudColor} />
            </mesh>
            <mesh position={[-1.15, -0.18, 0.1]}>
              <sphereGeometry args={[0.92, 14, 12]} />
              <meshBasicMaterial color={cfg.cloudColor} />
            </mesh>
            <mesh position={[1.18, -0.12, -0.1]}>
              <sphereGeometry args={[1.02, 14, 12]} />
              <meshBasicMaterial color={cfg.cloudColor} />
            </mesh>
          </group>
        ))}
      </group>
    </>
  );
}
