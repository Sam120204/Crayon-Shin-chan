import { useEffect, useRef, type MutableRefObject } from 'react';
import * as THREE from 'three';
import { useFrame, useThree } from '@react-three/fiber';
import { OrbitControls } from '@react-three/drei';
import type { OrbitControls as OrbitControlsImpl } from 'three-stdlib';
import { ROOM_PRESETS, type CameraMode } from '../types/world';
import type { ShinchanStateRef } from './ShinchanController';

interface CameraRigProps {
  cameraMode: CameraMode;
  shinchanStateRef: MutableRefObject<ShinchanStateRef>;
  cameraPreset: { pos: [number, number, number]; target: [number, number, number]; seq: number } | null;
}

export function CameraRig({ cameraMode, shinchanStateRef, cameraPreset }: CameraRigProps) {
  const controlsRef = useRef<OrbitControlsImpl>(null);
  const { camera } = useThree();
  const prevShinPos = useRef(new THREE.Vector3(...ROOM_PRESETS[0].shinchanPos));
  const presetGoalPos = useRef<THREE.Vector3 | null>(null);
  const presetGoalTarget = useRef<THREE.Vector3 | null>(null);

  // Trigger smooth camera glide when user picks a room preset
  useEffect(() => {
    if (!cameraPreset) {
      presetGoalPos.current = null;
      presetGoalTarget.current = null;
      return;
    }
    presetGoalPos.current = new THREE.Vector3(...cameraPreset.pos);
    presetGoalTarget.current = new THREE.Vector3(...cameraPreset.target);
  }, [cameraPreset]);

  // Cancel preset glide immediately if user manually drags/zooms
  useEffect(() => {
    const ctrl = controlsRef.current;
    if (!ctrl) return;
    const onStart = () => {
      presetGoalPos.current = null;
      presetGoalTarget.current = null;
    };
    ctrl.addEventListener('start', onStart);
    return () => {
      ctrl.removeEventListener('start', onStart);
    };
  }, []);

  // Re-sync previous Shin-chan position when switching camera mode
  useEffect(() => {
    prevShinPos.current.copy(shinchanStateRef.current.position);
  }, [cameraMode, shinchanStateRef]);

  const desiredPos = useRef(new THREE.Vector3());
  const desiredLook = useRef(new THREE.Vector3());
  const deltaMove = useRef(new THREE.Vector3());

  useFrame(({ size, camera: lens }, delta) => {
    if (lens instanceof THREE.PerspectiveCamera) {
      const fov = THREE.MathUtils.clamp(34 * size.height / size.width, 43, 78);
      if (lens.fov !== fov) {
        lens.fov = fov;
        lens.updateProjectionMatrix();
      }
    }
    const dt = Math.min(delta, 0.05);
    const ctrl = controlsRef.current;
    const shinPos = shinchanStateRef.current.position;
    const shinYaw = shinchanStateRef.current.rotationY;

    // 1) Shin-chan POV (5-year-old over-the-shoulder exploration!)
    if (cameraMode === 'pov') {
      const backX = -Math.sin(shinYaw) * 1.95;
      const backZ = -Math.cos(shinYaw) * 1.95;
      desiredPos.current.set(shinPos.x + backX, shinPos.y + 1.45, shinPos.z + backZ);
      desiredLook.current.set(
        shinPos.x + Math.sin(shinYaw) * 2.2,
        shinPos.y + 0.78,
        shinPos.z + Math.cos(shinYaw) * 2.2
      );
      camera.position.lerp(desiredPos.current, Math.min(1, 7.5 * dt));
      if (ctrl) {
        ctrl.target.lerp(desiredLook.current, Math.min(1, 9.0 * dt));
        ctrl.update();
      }
      prevShinPos.current.copy(shinPos);
      return;
    }

    // 2) Smooth room preset glide (works in both follow & orbit modes)
    if (presetGoalPos.current && presetGoalTarget.current && ctrl) {
      camera.position.lerp(presetGoalPos.current, Math.min(1, 6.5 * dt));
      ctrl.target.lerp(presetGoalTarget.current, Math.min(1, 6.5 * dt));
      ctrl.update();
      if (
        camera.position.distanceTo(presetGoalPos.current) < 0.08 &&
        ctrl.target.distanceTo(presetGoalTarget.current) < 0.08
      ) {
        camera.position.copy(presetGoalPos.current);
        ctrl.target.copy(presetGoalTarget.current);
        ctrl.update();
        presetGoalPos.current = null;
        presetGoalTarget.current = null;
      }
      prevShinPos.current.copy(shinPos);
      return;
    }

    // 3) Follow Mode: track Shin-chan while preserving full free Orbit drag & zoom!
    if (cameraMode === 'follow' && ctrl) {
      deltaMove.current.subVectors(shinPos, prevShinPos.current);
      if (deltaMove.current.lengthSq() > 0.000001) {
        camera.position.add(deltaMove.current);
        ctrl.target.add(deltaMove.current);
      }
      // Gently pull orbit target toward Shin-chan's torso height
      const [startX, , startZ] = ROOM_PRESETS[0].shinchanPos;
      const pair = Math.max(0, 1 - Math.hypot(shinPos.x - startX, shinPos.z - startZ) / 1.1);
      desiredLook.current.set(shinPos.x - 0.33 * pair, shinPos.y + 0.515, shinPos.z);
      ctrl.target.lerp(desiredLook.current, Math.min(1, 4.5 * dt));
      ctrl.update();
    }

    prevShinPos.current.copy(shinPos);
  });

  return (
    <OrbitControls
      ref={controlsRef}
      makeDefault
      enableDamping
      dampingFactor={0.08}
      enableRotate={cameraMode !== 'pov'}
      enablePan={cameraMode === 'orbit'}
      minDistance={0.85}
      maxDistance={30}
      maxPolarAngle={Math.PI / 2 - 0.04}
      target={ROOM_PRESETS[0].cameraTarget}
    />
  );
}
