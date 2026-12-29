import { useEffect, useMemo, useRef, type MutableRefObject } from 'react';
import * as THREE from 'three';
import { useFrame } from '@react-three/fiber';
import { Html, useGLTF } from '@react-three/drei';
import type { ShinchanEmote, VisualStyle } from '../types/world';
import { applyVisualStyle } from '../utils/toonMaterial';

export interface ShinchanStateRef {
  position: THREE.Vector3;
  rotationY: number;
  speed: number;
}

export interface VirtualPadState {
  up: boolean;
  down: boolean;
  left: boolean;
  right: boolean;
}

interface ShinchanControllerProps {
  visualStyle: VisualStyle;
  emote: ShinchanEmote;
  speechText: string | null;
  teleportTarget: [number, number, number] | null;
  onTeleportComplete: () => void;
  walkTarget: [number, number, number] | null;
  onWalkTargetReached: () => void;
  shinchanStateRef: MutableRefObject<ShinchanStateRef>;
  virtualPadRef: MutableRefObject<VirtualPadState>;
  onTriggerEmote: (emote: ShinchanEmote) => void;
  onTriggerInteract: () => void;
}

/**
 * Computes walkable ground elevation for the Nohara plot (yard, 1F interior, wooden staircase, 2F).
 */
function getFloorElevation(x: number, z: number, currentY: number): number {
  // Already on 2nd floor: stay on 2F unless walking down the stairs
  if (currentY > 1.65) {
    // Staircase descent corridor: X in [1.15, 2.20], Z in [-2.55, 0.25]
    if (x >= 1.12 && x <= 2.22 && z >= -2.55 && z <= 0.28) {
      const t = THREE.MathUtils.clamp((0.2 - z) / 2.6, 0, 1);
      return THREE.MathUtils.lerp(0.25, 2.86, t);
    }
    // 2F interior + front balcony bounds
    if (x >= -3.6 && x <= 3.6 && z >= -4.1 && z <= 1.15) {
      return 2.86;
    }
    // Dropped off 2F -> land cleanly on 1F or yard
  }

  // Climbing up the staircase from 1st floor
  if (x >= 1.18 && x <= 2.15 && z >= -2.45 && z <= 0.22 && currentY >= 0.2) {
    const t = THREE.MathUtils.clamp((0.18 - z) / 2.55, 0, 1);
    return THREE.MathUtils.lerp(0.25, 2.86, t);
  }

  // Inside 1st Floor house footprint
  if (x >= -5.45 && x <= 5.25 && z >= -4.4 && z <= 1.52) {
    // Recessed SE carport cutout (X > 2.25 && Z > 0.65 is carport outside)
    if (x > 2.28 && z > 0.65) return 0.05;
    return 0.25;
  }

  // Wooden Engawa porch along living room front
  if (x >= -5.55 && x <= -0.25 && z > 1.52 && z <= 2.4) {
    return 0.22;
  }

  // Front Yard / Driveway / Sidewalk
  return 0.035;
}

export function ShinchanController({
  visualStyle,
  emote,
  speechText,
  teleportTarget,
  onTeleportComplete,
  walkTarget,
  onWalkTargetReached,
  shinchanStateRef,
  virtualPadRef,
  onTriggerEmote,
  onTriggerInteract,
}: ShinchanControllerProps) {
  const { scene: loadedScene } = useGLTF('/models/shinchan.glb');
  const rootRef = useRef<THREE.Group>(null);
  const beamGroupRef = useRef<THREE.Group>(null);
  const velocityY = useRef(0);
  const isGrounded = useRef(true);
  const walkCycle = useRef(0);
  const keys = useRef<Record<string, boolean>>({});
  const activeWalkTarget = useRef<THREE.Vector3 | null>(null);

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
    pelvis?: THREE.Object3D;
    torso?: THREE.Object3D;
    head?: THREE.Object3D;
    armL?: THREE.Object3D;
    armR?: THREE.Object3D;
    legL?: THREE.Object3D;
    legR?: THREE.Object3D;
    pelvisRestY: number;
  }>({ pelvisRestY: 0.29 });

  useEffect(() => {
    const pelvis = scene.getObjectByName('Pelvis');
    partsRef.current = {
      pelvis,
      torso: scene.getObjectByName('Torso'),
      head: scene.getObjectByName('Head'),
      armL: scene.getObjectByName('Arm_L'),
      armR: scene.getObjectByName('Arm_R'),
      legL: scene.getObjectByName('Leg_L'),
      legR: scene.getObjectByName('Leg_R'),
      pelvisRestY: pelvis ? pelvis.position.y : 0.29,
    };
  }, [scene]);

  useEffect(() => {
    applyVisualStyle(scene, visualStyle);
  }, [scene, visualStyle]);

  // Apply teleport requests from Room Navigator
  useEffect(() => {
    if (!teleportTarget || !rootRef.current) return;
    rootRef.current.position.set(teleportTarget[0], teleportTarget[1], teleportTarget[2]);
    shinchanStateRef.current.position.set(teleportTarget[0], teleportTarget[1], teleportTarget[2]);
    velocityY.current = 0;
    isGrounded.current = true;
    activeWalkTarget.current = null;
    onTeleportComplete();
  }, [teleportTarget, onTeleportComplete, shinchanStateRef]);

  // Update click-to-walk target
  useEffect(() => {
    if (walkTarget) {
      activeWalkTarget.current = new THREE.Vector3(walkTarget[0], walkTarget[1], walkTarget[2]);
    }
  }, [walkTarget]);

  // Keyboard listeners
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      const code = e.code;
      keys.current[code] = true;

      if (code === 'Space' && isGrounded.current) {
        e.preventDefault();
        velocityY.current = 4.9;
        isGrounded.current = false;
      } else if (code === 'Digit1') {
        onTriggerEmote('beam');
      } else if (code === 'Digit2') {
        onTriggerEmote('butt');
      } else if (code === 'Digit3') {
        onTriggerEmote('chocobi');
      } else if (code === 'Digit4') {
        onTriggerEmote('callShiro');
      } else if (code === 'KeyE') {
        onTriggerInteract();
      }
    };
    const onKeyUp = (e: KeyboardEvent) => {
      keys.current[e.code] = false;
    };
    const onBlur = () => {
      keys.current = {};
    };

    window.addEventListener('keydown', onKeyDown);
    window.addEventListener('keyup', onKeyUp);
    window.addEventListener('blur', onBlur);
    return () => {
      window.removeEventListener('keydown', onKeyDown);
      window.removeEventListener('keyup', onKeyUp);
      window.removeEventListener('blur', onBlur);
    };
  }, [onTriggerEmote, onTriggerInteract]);

  const moveVec = useMemo(() => new THREE.Vector3(), []);
  const camForward = useMemo(() => new THREE.Vector3(), []);
  const camRight = useMemo(() => new THREE.Vector3(), []);

  useFrame((state, delta) => {
    const root = rootRef.current;
    if (!root) return;
    const dt = Math.min(delta, 0.05);
    const t = state.clock.elapsedTime;

    // 1) Read keyboard + virtual D-pad input relative to camera yaw
    const k = keys.current;
    const pad = virtualPadRef.current;
    let inputForward = 0;
    let inputRight = 0;

    if (k.KeyW || k.ArrowUp || pad.up) inputForward += 1;
    if (k.KeyS || k.ArrowDown || pad.down) inputForward -= 1;
    if (k.KeyD || k.ArrowRight || pad.right) inputRight += 1;
    if (k.KeyA || k.ArrowLeft || pad.left) inputRight -= 1;

    moveVec.set(0, 0, 0);

    if (inputForward !== 0 || inputRight !== 0) {
      // Manual input cancels click-to-walk
      activeWalkTarget.current = null;
      state.camera.getWorldDirection(camForward);
      camForward.y = 0;
      if (camForward.lengthSq() < 0.001) camForward.set(0, 0, -1);
      camForward.normalize();
      camRight.crossVectors(camForward, THREE.Object3D.DEFAULT_UP).normalize();

      moveVec.addScaledVector(camForward, inputForward).addScaledVector(camRight, inputRight);
      if (moveVec.lengthSq() > 0.001) moveVec.normalize();
    } else if (activeWalkTarget.current) {
      const dx = activeWalkTarget.current.x - root.position.x;
      const dz = activeWalkTarget.current.z - root.position.z;
      const dist = Math.hypot(dx, dz);
      if (dist < 0.22) {
        activeWalkTarget.current = null;
        onWalkTargetReached();
      } else {
        moveVec.set(dx / dist, 0, dz / dist);
      }
    }

    const isSprinting = Boolean(k.ShiftLeft || k.ShiftRight);
    const moveSpeed = isSprinting ? 4.4 : 2.9;
    const isMoving = moveVec.lengthSq() > 0.01;

    if (isMoving) {
      const nextX = THREE.MathUtils.clamp(root.position.x + moveVec.x * moveSpeed * dt, -6.7, 6.7);
      const nextZ = THREE.MathUtils.clamp(root.position.z + moveVec.z * moveSpeed * dt, -4.65, 5.5);
      root.position.x = nextX;
      root.position.z = nextZ;

      const targetYaw = Math.atan2(moveVec.x, moveVec.z);
      // Shortest angular interpolation
      let diff = targetYaw - root.rotation.y;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      root.rotation.y += diff * Math.min(1, 12 * dt);
    }

    // 2) Floor elevation + cartoon gravity
    const groundY = getFloorElevation(root.position.x, root.position.z, root.position.y);
    if (!isGrounded.current || root.position.y > groundY + 0.02) {
      velocityY.current -= 14.5 * dt;
      root.position.y += velocityY.current * dt;
      if (root.position.y <= groundY) {
        root.position.y = groundY;
        velocityY.current = 0;
        isGrounded.current = true;
      }
    } else {
      root.position.y = THREE.MathUtils.lerp(root.position.y, groundY, Math.min(1, 14 * dt));
    }

    // Sync shared ref for CameraRig & Shiro
    shinchanStateRef.current.position.copy(root.position);
    shinchanStateRef.current.rotationY = root.rotation.y;
    shinchanStateRef.current.speed = isMoving ? moveSpeed : 0;

    // 3) Procedural Articulated Character Animation
    const { pelvis, torso, head, armL, armR, legL, legR, pelvisRestY } = partsRef.current;

    if (isMoving) {
      walkCycle.current += dt * (isSprinting ? 14 : 10);
    }

    // Default neutral targets
    let pelvisY = pelvisRestY;
    let pelvisRotY = 0;
    let pelvisRotZ = 0;
    let torsoRotX = 0;
    let torsoRotZ = 0;
    let headRotY = 0;
    let headRotZ = 0;
    let armLRotX = 0;
    let armRRotX = 0;
    let armLRotZ = 0;
    let armRRotZ = 0;
    let legLRotX = 0;
    let legRRotX = 0;

    if (emote === 'beam') {
      // ⚡ Action Beam! (动感光波!) — arms thrust forward & pulsing
      torsoRotX = -0.14;
      armLRotX = -1.42 + Math.sin(t * 18) * 0.08;
      armRRotX = -1.42 - Math.sin(t * 18) * 0.08;
      armLRotZ = -0.25;
      armRRotZ = 0.25;
      headRotZ = Math.sin(t * 12) * 0.08;
    } else if (emote === 'butt') {
      // 🍑 Iconic Butt Dance (屁屁舞 / ケツだけ星人!)
      pelvisRotY = Math.PI + Math.sin(t * 16) * 0.48;
      pelvisRotZ = Math.sin(t * 16) * 0.24;
      pelvisY = pelvisRestY + Math.abs(Math.sin(t * 16)) * 0.05;
      torsoRotX = 0.32;
      armLRotZ = -1.15 + Math.sin(t * 14) * 0.35;
      armRRotZ = 1.15 - Math.sin(t * 14) * 0.35;
      headRotY = Math.sin(t * 8) * 0.4;
      legLRotX = Math.sin(t * 16) * 0.22;
      legRRotX = -Math.sin(t * 16) * 0.22;
    } else if (emote === 'chocobi') {
      // ⭐ Chocobi Happy Dance!
      pelvisY = pelvisRestY + Math.abs(Math.sin(t * 11)) * 0.12;
      armLRotZ = -1.8 + Math.sin(t * 14) * 0.35;
      armRRotZ = 1.8 - Math.sin(t * 14) * 0.35;
      headRotZ = Math.sin(t * 11) * 0.16;
    } else if (emote === 'callShiro') {
      // 🐶 Waving both hands to call Shiro!
      armLRotZ = -2.35 + Math.sin(t * 16) * 0.35;
      armRRotZ = 2.35 - Math.sin(t * 16) * 0.35;
      headRotZ = Math.sin(t * 8) * 0.1;
    } else if (!isGrounded.current) {
      // Mid-air cartoon jump pose!
      armLRotZ = -1.35;
      armRRotZ = 1.35;
      legLRotX = -0.55;
      legRRotX = 0.45;
    } else if (isMoving) {
      // Bouncy energetic 5-year-old cartoon trot!
      const s = Math.sin(walkCycle.current);
      const c = Math.abs(Math.cos(walkCycle.current));
      pelvisY = pelvisRestY + c * 0.048;
      torsoRotZ = s * 0.08;
      torsoRotX = isSprinting ? 0.16 : 0.08;
      headRotZ = -s * 0.06;
      legLRotX = s * 0.78;
      legRRotX = -s * 0.78;
      armLRotX = -s * 0.72;
      armRRotX = s * 0.72;
    } else {
      // Playful idle breathing & cheeky head tilt
      pelvisY = pelvisRestY + Math.sin(t * 3.0) * 0.012;
      headRotZ = Math.sin(t * 1.8) * 0.06;
      armLRotZ = -0.08 - Math.sin(t * 3.0) * 0.04;
      armRRotZ = 0.08 + Math.sin(t * 3.0) * 0.04;
    }

    const kLerp = Math.min(1, 14 * dt);
    if (pelvis) {
      pelvis.position.y = THREE.MathUtils.lerp(pelvis.position.y, pelvisY, kLerp);
      pelvis.rotation.y = THREE.MathUtils.lerp(pelvis.rotation.y, pelvisRotY, kLerp);
      pelvis.rotation.z = THREE.MathUtils.lerp(pelvis.rotation.z, pelvisRotZ, kLerp);
    }
    if (torso) {
      torso.rotation.x = THREE.MathUtils.lerp(torso.rotation.x, torsoRotX, kLerp);
      torso.rotation.z = THREE.MathUtils.lerp(torso.rotation.z, torsoRotZ, kLerp);
    }
    if (head) {
      head.rotation.y = THREE.MathUtils.lerp(head.rotation.y, headRotY, kLerp);
      head.rotation.z = THREE.MathUtils.lerp(head.rotation.z, headRotZ, kLerp);
    }
    if (armL) {
      armL.rotation.x = THREE.MathUtils.lerp(armL.rotation.x, armLRotX, kLerp);
      armL.rotation.z = THREE.MathUtils.lerp(armL.rotation.z, armLRotZ, kLerp);
    }
    if (armR) {
      armR.rotation.x = THREE.MathUtils.lerp(armR.rotation.x, armRRotX, kLerp);
      armR.rotation.z = THREE.MathUtils.lerp(armR.rotation.z, armRRotZ, kLerp);
    }
    if (legL) legL.rotation.x = THREE.MathUtils.lerp(legL.rotation.x, legLRotX, kLerp);
    if (legR) legR.rotation.x = THREE.MathUtils.lerp(legR.rotation.x, legRRotX, kLerp);

    // Animate golden Action Beam rings when beaming!
    if (beamGroupRef.current && emote === 'beam') {
      beamGroupRef.current.children.forEach((ring, idx) => {
        const phase = (t * 2.6 + idx * 0.33) % 1;
        ring.position.z = 0.35 + phase * 2.4;
        const s = 0.45 + phase * 1.45;
        ring.scale.set(s, s, 1);
      });
    }
  });

  return (
    <group ref={rootRef} position={[-1.4, 0.035, 4.1]}>
      <primitive object={scene} />

      {/* Crisp soft ground contact shadow disc */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.015, 0]}>
        <circleGeometry args={[0.26, 20]} />
        <meshBasicMaterial color="#1D1A16" transparent opacity={0.26} depthWrite={false} />
      </mesh>

      {/* Glowing Golden Action Beam Rings (动感光波!) */}
      {emote === 'beam' && (
        <group ref={beamGroupRef} position={[0, 0.56, 0]}>
          {[0, 1, 2].map((idx) => (
            <mesh key={idx} position={[0, 0, 0.5 + idx * 0.6]}>
              <torusGeometry args={[0.18, 0.032, 10, 24]} />
              <meshBasicMaterial color="#FFE14D" transparent opacity={0.9} />
            </mesh>
          ))}
          <pointLight position={[0, 0, 0.8]} intensity={3.5} distance={4.5} color="#FFE14D" />
        </group>
      )}

      {/* Manga Comic Speech Bubble above Shin-chan */}
      {speechText && (
        <Html position={[0, 1.32, 0]} center distanceFactor={9} zIndexRange={[20, 0]}>
          <div className="shin-speech-bubble">{speechText}</div>
        </Html>
      )}
    </group>
  );
}

useGLTF.preload('/models/shinchan.glb');
