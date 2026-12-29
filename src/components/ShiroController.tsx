import { useEffect, useMemo, useRef, type MutableRefObject } from 'react';
import * as THREE from 'three';
import { useFrame } from '@react-three/fiber';
import { useGLTF } from '@react-three/drei';
import { SHIRO_POS, type VisualStyle } from '../types/world';
import type { ShinchanStateRef } from './ShinchanController';
import { applyVisualStyle, attachCharacterOutlines } from '../utils/toonMaterial';

interface ShiroControllerProps {
  visualStyle: VisualStyle;
  trickStartedAt: number | null;
  shinchanStateRef: MutableRefObject<ShinchanStateRef>;
  onPetShiro: () => void;
}

function showPose(node: THREE.Object3D) {
  node.visible = node.scale.x > 0.01;
}

export function ShiroController({
  visualStyle,
  trickStartedAt,
  shinchanStateRef,
  onPetShiro,
}: ShiroControllerProps) {
  const { scene: loadedScene, animations } = useGLTF('/models/shiro.glb');
  const groupRef = useRef<THREE.Group>(null);

  const scene = useMemo(() => {
    const cloned = loadedScene.clone(true);
    cloned.traverse((obj) => {
      if (obj instanceof THREE.Mesh) {
        obj.castShadow = true;
        obj.receiveShadow = false;
      }
    });
    return cloned;
  }, [loadedScene]);

  const parts = useMemo(() => ({
    body: scene.getObjectByName('Shiro_Body')!,
    ball: scene.getObjectByName('Shiro_CottonCandy')!,
    head: scene.getObjectByName('Shiro_Head')!,
    tail: scene.getObjectByName('Shiro_Tail')!,
    earL: scene.getObjectByName('Shiro_Ear_L')!,
    earR: scene.getObjectByName('Shiro_Ear_R')!,
  }), [scene]);

  const trick = useMemo(() => {
    const clip = THREE.AnimationClip.findByName(animations, 'CottonCandy');
    if (!clip) throw new Error('小白的模型缺少棉花糖动画');
    const mixer = new THREE.AnimationMixer(scene);
    const action = mixer.clipAction(clip);
    action.setLoop(THREE.LoopOnce, 1);
    action.clampWhenFinished = true;
    function sample(time: number) {
      if (action.time === time) return;
      action.time = time;
      mixer.update(0);
    }
    return { sample, action, duration: clip.duration };
  }, [animations, scene]);

  useEffect(() => {
    trick.action.play().paused = true;
    return () => { trick.action.stop(); };
  }, [trick]);

  useEffect(() => {
    applyVisualStyle(scene, visualStyle);
    attachCharacterOutlines(scene, visualStyle === 'toon', 0.0054, '#211725');
  }, [scene, visualStyle]);

  useFrame((state, delta) => {
    const grp = groupRef.current;
    if (!grp) return;
    const t = state.clock.elapsedTime;
    const { body, head, tail, earL, earR, ball } = parts;
    // Sample the Blender clip by wall time so replay, slow frames and tab switches
    // cannot leave either pose halfway through the transition.
    const elapsed = trickStartedAt === null ? 0 : (performance.now() - trickStartedAt) / 1000;
    const time = elapsed >= trick.duration ? 0 : Math.max(0, elapsed);
    trick.sample(time);
    showPose(body);
    showPose(ball);
    const curl = THREE.MathUtils.smoothstep(time, 0.38, 0.75)
      * (1 - THREE.MathUtils.smoothstep(time, 2.92, 3.31));
    const swing = Math.sin(t * 3) * 0.039 + curl * 0.92;
    earL.rotation.set(0, 0, swing);
    earR.rotation.set(0, 0, -swing);
    tail.rotation.set(0, Math.sin(t * 10) * 0.45 * (1 - curl), curl * 1.8);

    const shin = shinchanStateRef.current.position;
    const dx = shin.x - SHIRO_POS[0], dz = shin.z - SHIRO_POS[2];
    const yaw = Math.hypot(dx, dz) < 5.5
      ? THREE.MathUtils.clamp(Math.atan2(dx, dz), -1.1, 1.1) * 0.48 : 0.48;
    grp.rotation.y = THREE.MathUtils.damp(grp.rotation.y, yaw, 6, delta);
    head.rotation.set(
      -0.135 + Math.sin(t * 2.2) * 0.024 + curl * 0.8,
      -0.21 + Math.sin(t * 1.6) * 0.04,
      0.17 + Math.sin(t * 2.4) * 0.035 - curl * 0.8
    );
  });

  return (
    <group
      ref={groupRef}
      position={SHIRO_POS}
      onClick={(e) => {
        e.stopPropagation();
        if (e.delta <= 4) onPetShiro();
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
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.003, 0]}>
        <circleGeometry args={[0.19, 36]} />
        <meshBasicMaterial color="#1D1A16" transparent opacity={0.14} depthWrite={false} />
      </mesh>
    </group>
  );
}

useGLTF.preload('/models/shiro.glb');
