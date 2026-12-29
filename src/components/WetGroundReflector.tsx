import { useEffect } from 'react';
import * as THREE from 'three';
import { MeshReflectorMaterial, useTexture } from '@react-three/drei';
import type { TimeOfDay } from '../types/world';

interface WetGroundReflectorProps {
  timeOfDay: TimeOfDay;
}

/**
 * Real-time planar reflections on damp post-rain Kasukabe asphalt street puddles.
 * Driven by a procedural puddle roughness mask + asphalt aggregate normal map so dry asphalt
 * stays matte granular while rainwater puddles mirror the Nohara House, warm lights, and sky.
 */
export function WetGroundReflector({ timeOfDay }: WetGroundReflectorProps) {
  const [puddleRoughness, asphaltNormal] = useTexture([
    '/models/puddle_roughness.png',
    '/models/asphalt_normal.png',
  ]);

  useEffect(() => {
    for (const tex of [puddleRoughness, asphaltNormal]) {
      tex.wrapS = THREE.RepeatWrapping;
      tex.wrapT = THREE.RepeatWrapping;
      tex.repeat.set(4.5, 1.35);
      tex.needsUpdate = true;
    }
  }, [puddleRoughness, asphaltNormal]);

  const baseColor =
    timeOfDay === 'night' ? '#30394A' : timeOfDay === 'sunset' ? '#675E60' : '#6A717D';
  const mirrorStrength = timeOfDay === 'night' ? 0.88 : timeOfDay === 'sunset' ? 0.82 : 0.72;

  return (
    <group>
      {/* Damp post-rain front Kasukabe asphalt street (Z = 6.58..8.80) */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.032, 7.69]} receiveShadow>
        <planeGeometry args={[19.2, 2.22]} />
        <MeshReflectorMaterial
          resolution={256}
          blur={[0, 0]}
          mixBlur={0}
          mixStrength={timeOfDay === 'night' ? 2.8 : 2.15}
          mixContrast={1.06}
          mirror={mirrorStrength}
          depthScale={0.35}
          minDepthThreshold={0.4}
          maxDepthThreshold={1.4}
          color={baseColor}
          metalness={0.18}
          roughness={1.0}
          roughnessMap={puddleRoughness}
          normalMap={asphaltNormal}
          normalScale={new THREE.Vector2(0.5, 0.5)}
        />
      </mesh>

      {/* Crisp weathered white dashed lane lines sitting cleanly above the damp road */}
      {[-8, -5, -2, 1, 4, 7].map((rx) => (
        <mesh key={rx} rotation={[-Math.PI / 2, 0, 0]} position={[rx, 0.037, 7.65]} receiveShadow>
          <planeGeometry args={[1.42, 0.14]} />
          <meshStandardMaterial color="#E2DDD2" roughness={0.86} />
        </mesh>
      ))}
    </group>
  );
}
