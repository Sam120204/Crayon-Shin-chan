import { useEffect, useMemo, useRef, type MutableRefObject } from 'react';
import * as THREE from 'three';
import { useFrame } from '@react-three/fiber';
import { Html, useGLTF } from '@react-three/drei';
import type { VisualStyle } from '../types/world';
import type { ShinchanStateRef } from './ShinchanController';
import { applyVisualStyle } from '../utils/toonMaterial';

interface ShiroControllerProps {
  visualStyle: VisualStyle;
  spinUntil: number;
  shinchanStateRef: MutableRefObject<ShinchanStateRef>;
  onPetShiro: () => void;
}

const SHIRO_POS: [number, number, number] = [-3.35, 0.035, 4.25];

export function ShiroController({
  visualStyle,
  spinUntil,
  shinchanStateRef,
  onPetShiro,
}: ShiroControllerProps) {
  const { scene: loadedScene } = useGLTF('/models/shiro.glb');
  const groupRef = useRef<THREE.Group>(null);

  const scene = useMemo(() => {
    const cloned = loadedScene.clone(true);
    cloned.traverse((obj) => {
      if (obj instanceof THREE.Mesh) {
        obj.castShadow = true;
        obj.receiveShadow = true;
        const mat = obj.material as THREE.MeshStandardMaterial;
        if (mat?.map) {
          mat.map.wrapS = THREE.RepeatWrapping;
          mat.map.wrapT = THREE.ClampToEdgeWrapping;
          mat.map.needsUpdate = true;
        }
      }
    });
    return cloned;
  }, [loadedScene]);

  const partsRef = useRef<{
    body?: THREE.Object3D;
    head?: THREE.Object3D;
    tail?: THREE.Object3D;
    earL?: THREE.Object3D;
    earR?: THREE.Object3D;
  }>({});

  useEffect(() => {
    partsRef.current = {
      body: scene.getObjectByName('Shiro_Body'),
      head: scene.getObjectByName('Shiro_Head'),
      tail: scene.getObjectByName('Shiro_Tail'),
      earL: scene.getObjectByName('Shiro_Ear_L'),
      earR: scene.getObjectByName('Shiro_Ear_R'),
    };
  }, [scene]);

  useEffect(() => {
    applyVisualStyle(scene, visualStyle);
  }, [scene, visualStyle]);

  const isSpinning = performance.now() < spinUntil;

  useFrame((state, delta) => {
    const grp = groupRef.current;
    if (!grp) return;
    const t = state.clock.elapsedTime;
    const dt = Math.min(delta, 0.05);
    const { body, head, tail } = partsRef.current;

    const spinning = performance.now() < spinUntil;

    // Happy wagging curled fluffy comma tail!
    if (tail) {
      tail.rotation.y = Math.sin(t * (spinning ? 26 : 10)) * 0.45;
    }

    if (spinning) {
      // Shiro's legendary "Cotton Candy" (わたあめ / 棉花糖) puff-ball spin!
      grp.rotation.y += dt * 16;
      grp.position.y = SHIRO_POS[1] + Math.abs(Math.sin(t * 14)) * 0.22;
      if (body) {
        body.scale.set(1.2, 1.15, 1.2);
      }
    } else {
      grp.position.y = THREE.MathUtils.lerp(grp.position.y, SHIRO_POS[1], 10 * dt);
      if (body) {
        body.scale.lerp(new THREE.Vector3(1, 1, 1), 10 * dt);
      }

      // Gently turn toward Shin-chan when he's in the yard!
      const shinPos = shinchanStateRef.current.position;
      const dist = Math.hypot(shinPos.x - SHIRO_POS[0], shinPos.z - SHIRO_POS[2]);
      const targetYaw =
        dist < 5.5 ? Math.atan2(shinPos.x - SHIRO_POS[0], shinPos.z - SHIRO_POS[2]) : 0.35;
      let diff = targetYaw - grp.rotation.y;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      grp.rotation.y += diff * Math.min(1, 4.5 * dt);

      // Cute curious head tilt just like the reference image!
      if (head) {
        head.rotation.z = -0.14 + Math.sin(t * 2.4) * 0.07;
      }
    }
  });

  return (
    <group
      ref={groupRef}
      position={SHIRO_POS}
      scale={1.15}
      onClick={(e) => {
        e.stopPropagation();
        onPetShiro();
      }}
      onPointerOver={(e) => {
        e.stopPropagation();
        document.body.style.cursor = 'pointer';
      }}
      onPointerOut={() => {
        document.body.style.cursor = 'auto';
      }}
    >
      <primitive object={scene} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.012, 0]}>
        <circleGeometry args={[0.24, 18]} />
        <meshBasicMaterial color="#1D1A16" transparent opacity={0.22} depthWrite={false} />
      </mesh>
      {isSpinning && (
        <Html position={[0, 0.72, 0]} center distanceFactor={9} zIndexRange={[20, 0]}>
          <div className="shiro-speech-bubble">汪汪！棉花糖~ ☁️</div>
        </Html>
      )}
    </group>
  );
}

useGLTF.preload('/models/shiro.glb');
