import { useRef } from 'react';
import * as THREE from 'three';
import { useFrame } from '@react-three/fiber';
import { Environment, Lightformer, ContactShadows } from '@react-three/drei';
import type { TimeOfDay } from '../types/world';

interface SceneEnvironmentProps {
  timeOfDay: TimeOfDay;
  toon: boolean;
}

/**
 * Physically motivated directional warm-key / cool-fill lighting + procedural IBL.
 * A soft fill keeps facial features legible under the cheek and brow.
 */
const THEME_CONFIG: Record<
  TimeOfDay,
  {
    skyBg: string;
    keyColor: string;
    keyIntensity: number;
    keyPos: [number, number, number];
    coolFillColor: string;
    coolFillIntensity: number;
    coolFillPos: [number, number, number];
    hemiSky: string;
    hemiGround: string;
    hemiIntensity: number;
    envIntensity: number;
    iblTop: string;
    iblSun: string;
    iblGround: string;
    cloudColor: string;
  }
> = {
  morning: {
    skyBg: '#8CC4EB',
    keyColor: '#FFE0AD',
    keyIntensity: 3.15,
    keyPos: [14, 12.5, 11],
    coolFillColor: '#5C92DB',
    coolFillIntensity: 0.58,
    coolFillPos: [-14, 8, -10],
    hemiSky: '#6BA7E8',
    hemiGround: '#3E4B32',
    hemiIntensity: 0.22,
    envIntensity: 0.48,
    iblTop: '#8FC2F0',
    iblSun: '#FFE4B0',
    iblGround: '#4A5B3E',
    cloudColor: '#F4F2EC',
  },
  sunset: {
    skyBg: '#C87858',
    keyColor: '#FF8D42',
    keyIntensity: 3.55,
    keyPos: [-18, 6.8, 10.5],
    coolFillColor: '#4A6FB8',
    coolFillIntensity: 0.68,
    coolFillPos: [15, 9, -11],
    hemiSky: '#5E6EA8',
    hemiGround: '#3A2A22',
    hemiIntensity: 0.16,
    envIntensity: 0.42,
    iblTop: '#566DA8',
    iblSun: '#FF9A52',
    iblGround: '#3F2D24',
    cloudColor: '#F6BE98',
  },
  night: {
    skyBg: '#10182C',
    keyColor: '#7DA4EC',
    keyIntensity: 1.25,
    keyPos: [-11, 14, -9],
    coolFillColor: '#29447A',
    coolFillIntensity: 0.36,
    coolFillPos: [12, 6, 12],
    hemiSky: '#233B6B',
    hemiGround: '#0F1522',
    hemiIntensity: 0.1,
    envIntensity: 0.22,
    iblTop: '#243C6E',
    iblSun: '#9EBDF2',
    iblGround: '#131A29',
    cloudColor: '#2B3B5E',
  },
};

const CLOUDS: { pos: [number, number, number]; scale: number; speed: number }[] = [
  { pos: [-14, 11.5, -15], scale: 1.35, speed: 0.14 },
  { pos: [2, 13.0, -19], scale: 1.65, speed: 0.1 },
  { pos: [15, 10.8, -12], scale: 1.15, speed: 0.17 },
  { pos: [-8, 12.2, -23], scale: 1.5, speed: 0.12 },
];

export function SceneEnvironment({ timeOfDay, toon }: SceneEnvironmentProps) {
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
      <fog attach="fog" args={[cfg.skyBg, 26, 62]} />

      {/* Procedural IBL Environment: drives realistic specular/metal/normal reflections with zero external HDR dependencies */}
      <Environment resolution={256} frames={1} environmentIntensity={cfg.envIntensity}>
        {/* Sky zenith dome */}
        <Lightformer
          form="ring"
          intensity={1.5}
          color={cfg.iblTop}
          position={[0, 12, 0]}
          rotation={[Math.PI / 2, 0, 0]}
          scale={22}
        />
        {/* Warm directional sun specular panel */}
        <Lightformer
          form="circle"
          intensity={3.6}
          color={cfg.iblSun}
          position={cfg.keyPos}
          scale={6}
          target={[0, 1, 0]}
        />
        {/* Cool opposite sky bounce panel */}
        <Lightformer
          form="rect"
          intensity={1.2}
          color={cfg.coolFillColor}
          position={cfg.coolFillPos}
          scale={[18, 8, 1]}
          target={[0, 1, 0]}
        />
        {/* Subtle warm-earth ground bounce */}
        <Lightformer
          form="rect"
          intensity={0.55}
          color={cfg.iblGround}
          position={[0, -6, 0]}
          rotation={[-Math.PI / 2, 0, 0]}
          scale={[26, 26, 1]}
        />
      </Environment>

      <ambientLight color={timeOfDay === 'night' ? '#cbd7ff' : '#fffafa'}
        intensity={(toon ? 1 : 0.62) * (timeOfDay === 'morning' ? 1.9 : timeOfDay === 'sunset' ? 1.4 : 1.16)} />
      <hemisphereLight args={[cfg.hemiSky, cfg.hemiGround, cfg.hemiIntensity]} />

      {/* Primary Warm Directional Key Light (raking angle wakes up normal & roughness micro-relief) */}
      <directionalLight
        position={cfg.keyPos}
        intensity={cfg.keyIntensity * (toon ? 0.53 : 0.74)}
        color={toon && timeOfDay === 'morning' ? '#fff6e7' : cfg.keyColor}
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-camera-left={-13}
        shadow-camera-right={13}
        shadow-camera-top={13}
        shadow-camera-bottom={-13}
        shadow-camera-near={1}
        shadow-camera-far={46}
        shadow-bias={-0.00018}
        shadow-normalBias={0.038}
      />

      {/* Secondary Cool Directional Sky Rim / Shadow Fill Light (Warm-Key vs Cool-Shadow contrast) */}
      <directionalLight
        position={cfg.coolFillPos}
        intensity={cfg.coolFillIntensity}
        color={cfg.coolFillColor}
      />

      {/* Baked Contact Ambient Occlusion tightening dark crevices under walls, car, doghouse & fence (zero per-frame cost!) */}
      <ContactShadows
        position={[0, 0.045, 0.3]}
        opacity={timeOfDay === 'night' ? 0.72 : 0.56}
        scale={21}
        blur={1.85}
        far={5.5}
        resolution={512}
        frames={1}
        color="#140E0A"
      />

      {/* Horizon Ground Plane extending smoothly into Kasukabe fog */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.36, 0]} receiveShadow>
        <planeGeometry args={[200, 200]} />
        <meshStandardMaterial
          color={timeOfDay === 'night' ? '#18241E' : timeOfDay === 'sunset' ? '#6D7A4C' : '#73A15B'}
          roughness={0.94}
        />
      </mesh>

      {/* Sun / Moon disc */}
      <mesh position={[cfg.keyPos[0] * 1.35, cfg.keyPos[1] * 1.15, -24]}>
        <sphereGeometry args={[timeOfDay === 'night' ? 1.2 : 1.7, 20, 20]} />
        <meshBasicMaterial
          color={timeOfDay === 'night' ? '#DCE8FF' : timeOfDay === 'sunset' ? '#FFAE66' : '#FFF1BA'}
          toneMapped={false}
        />
      </mesh>

      {/* Soft Kasukabe Clouds */}
      <group ref={cloudGroupRef}>
        {CLOUDS.map((c, idx) => (
          <group key={idx} position={c.pos} scale={c.scale}>
            <mesh position={[0, 0, 0]}>
              <sphereGeometry args={[1.25, 16, 12]} />
              <meshStandardMaterial color={cfg.cloudColor} roughness={0.95} />
            </mesh>
            <mesh position={[-1.15, -0.18, 0.1]}>
              <sphereGeometry args={[0.92, 14, 12]} />
              <meshStandardMaterial color={cfg.cloudColor} roughness={0.95} />
            </mesh>
            <mesh position={[1.18, -0.12, -0.1]}>
              <sphereGeometry args={[1.02, 14, 12]} />
              <meshStandardMaterial color={cfg.cloudColor} roughness={0.95} />
            </mesh>
          </group>
        ))}
      </group>
    </>
  );
}
